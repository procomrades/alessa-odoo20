from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_is_zero


class FsmMaterialLine(models.Model):
    """Material used on site, costed to the project it was used on."""
    _name = 'fsm.material.line'
    _description = "Field Service Material"
    _order = 'task_id, id'

    task_id = fields.Many2one('project.task', required=True, ondelete='cascade')
    project_id = fields.Many2one(related='task_id.project_id', store=True)
    company_id = fields.Many2one(related='task_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    product_id = fields.Many2one('product.product', string="Material", required=True)
    name = fields.Char(string="Description")
    quantity = fields.Float(default=1.0, digits='Product Unit')
    uom_id = fields.Many2one('uom.uom', string="Unit")
    unit_cost = fields.Monetary()
    subtotal = fields.Monetary(compute='_compute_subtotal', store=True)
    analytic_line_id = fields.Many2one('account.analytic.line', readonly=True,
                                       copy=False)

    @api.depends('quantity', 'unit_cost')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_cost

    @api.onchange('product_id')
    def _onchange_product(self):
        for line in self:
            if line.product_id:
                line.name = line.name or line.product_id.display_name
                line.uom_id = line.product_id.uom_id
                if not line.unit_cost:
                    line.unit_cost = line.product_id.standard_price

    @api.constrains('quantity')
    def _check_quantity(self):
        for line in self:
            if float_compare(line.quantity, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_("A material quantity must be positive."))

    def _post_cost(self):
        """Book what was used onto the project's analytic account.

        Only once: a completed visit keeps the cost it recorded.
        """
        for line in self:
            if line.analytic_line_id or float_is_zero(line.subtotal,
                                                      precision_digits=3):
                continue
            analytic = line.task_id.project_id.account_id
            if not analytic:
                continue
            line.analytic_line_id = self.env['account.analytic.line'].sudo().create({
                'name': _("%(task)s - %(material)s", task=line.task_id.name,
                          material=line.name or line.product_id.display_name),
                'account_id': analytic.id,
                'amount': -line.subtotal,
                'unit_amount': line.quantity,
                'product_id': line.product_id.id,
                'date': fields.Date.context_today(line),
                'company_id': line.company_id.id,
            })
