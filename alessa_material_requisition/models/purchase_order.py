from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    material_request_id = fields.Many2one(
        'material.request', string="Material Request", copy=False, index='btree_not_null',
        help="The site request this order answers.")

    def _get_destination_location(self):
        """Receive the goods where the request asked for them.

        Defined by purchase_stock; when a request names a destination location,
        the receipt goes to that site rather than the default warehouse dock.
        """
        self.ensure_one()
        location = self.material_request_id.location_dest_id
        if location and self.picking_type_id.code != 'dropship':
            return location.id
        return super()._get_destination_location()


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    material_request_line_id = fields.Many2one(
        'material.request.line', string="Material Request Line", copy=False,
        index='btree_not_null', ondelete='set null',
        help="Links what was ordered back to what the site asked for, so "
             "requested, ordered and received quantities stay comparable.")
    material_request_id = fields.Many2one(
        related='material_request_line_id.request_id', store=True, string="Material Request")
