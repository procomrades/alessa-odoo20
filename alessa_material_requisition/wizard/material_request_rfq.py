from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_is_zero


class MaterialRequestRfq(models.TransientModel):
    """Turn an approved request into one RFQ per vendor, in a single step.

    A vendor may be set per line, so one request can be split across several
    suppliers without re-keying any of it.
    """
    _name = 'material.request.rfq'
    _description = "Create RFQ from Material Request"

    request_id = fields.Many2one('material.request', required=True, readonly=True)
    company_id = fields.Many2one(related='request_id.company_id')
    currency_id = fields.Many2one(related='company_id.currency_id')
    partner_id = fields.Many2one(
        'res.partner', string="Default Vendor",
        domain="[('supplier_rank', '>', 0)]",
        help="Used for any line with no vendor of its own.")
    line_ids = fields.One2many('material.request.rfq.line', 'wizard_id')

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        request = self.env['material.request'].browse(
            self.env.context.get('default_request_id'))
        if request:
            values['line_ids'] = [
                (0, 0, {
                    'request_line_id': line.id,
                    'product_qty': line.qty_outstanding,
                    'partner_id': line.product_id.seller_ids[:1].partner_id.id or False,
                })
                for line in request._lines_to_order()
            ]
        return values

    def action_create(self):
        self.ensure_one()
        request = self.request_id
        to_order = self.line_ids.filtered(
            lambda l: not float_is_zero(l.product_qty, precision_digits=3))
        if not to_order:
            raise UserError(_("Nothing left to order on %s.", request.name))
        missing = to_order.filtered(lambda l: not (l.partner_id or self.partner_id))
        if missing:
            raise UserError(_(
                "No vendor for: %s. Set a vendor on the line or a default above.",
                ", ".join(missing.mapped('request_line_id.product_id.display_name'))))

        orders = self.env['purchase.order']
        by_vendor = {}
        for line in to_order:
            vendor = line.partner_id or self.partner_id
            by_vendor.setdefault(vendor, self.env['material.request.rfq.line'])
            by_vendor[vendor] |= line

        for vendor, lines in by_vendor.items():
            order = self.env['purchase.order'].create({
                'partner_id': vendor.id,
                'origin': request.name,
                'material_request_id': request.id,
                'company_id': request.company_id.id,
            })
            for line in lines:
                req_line = line.request_line_id
                self.env['purchase.order.line'].create({
                    'order_id': order.id,
                    'product_id': req_line.product_id.id,
                    'name': req_line.name or req_line.product_id.display_name,
                    'product_qty': line.product_qty,
                    'price_unit': line.price_unit,
                    'date_planned': fields.Datetime.now(),
                    'material_request_line_id': req_line.id,
                    'analytic_distribution': (
                        {str(request.analytic_account_id.id): 100.0}
                        if request.analytic_account_id else False),
                })
            orders |= order

        request.message_post(body=_(
            "Request for quotation raised: %s",
            ", ".join(orders.mapped('name'))))
        return {
            'type': 'ir.actions.act_window',
            'name': _("Requests for Quotation"),
            'res_model': 'purchase.order',
            'view_mode': 'list,form' if len(orders) > 1 else 'form',
            'res_id': orders.id if len(orders) == 1 else False,
            'domain': [('id', 'in', orders.ids)],
        }


class MaterialRequestRfqLine(models.TransientModel):
    _name = 'material.request.rfq.line'
    _description = "RFQ Wizard Line"

    wizard_id = fields.Many2one('material.request.rfq', required=True, ondelete='cascade')
    request_line_id = fields.Many2one('material.request.line', required=True,
                                      readonly=True)
    product_id = fields.Many2one(related='request_line_id.product_id')
    uom_id = fields.Many2one(related='request_line_id.uom_id')
    qty_requested = fields.Float(related='request_line_id.product_qty')
    qty_ordered = fields.Float(related='request_line_id.qty_ordered')
    product_qty = fields.Float(string="Order Now", digits='Product Unit')
    partner_id = fields.Many2one('res.partner', string="Vendor",
                                 domain="[('supplier_rank', '>', 0)]")
    price_unit = fields.Float(string="Unit Price", digits='Product Price')
