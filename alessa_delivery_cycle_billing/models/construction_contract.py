from odoo import fields, models


class ConstructionContract(models.Model):
    _inherit = 'construction.contract'

    sale_order_id = fields.Many2one(
        'sale.order', readonly=True, copy=False,
        help="The order whose confirmation wrote this contract and its plan.")
