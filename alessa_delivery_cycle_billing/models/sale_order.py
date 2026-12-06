from odoo import _, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    construction_contract_id = fields.Many2one(
        'construction.contract', readonly=True, copy=False)

    def _write_delivery_contract(self, project):
        """Open the contract the plan will be certified against."""
        self.ensure_one()
        contract = self.env['construction.contract'].create({
            'name': _("New"),
            'project_id': project.id,
            'partner_id': self.partner_id.id,
            'contract_value': self.amount_untaxed,
            'sale_order_id': self.id,
        })
        contract.action_open()
        self.construction_contract_id = contract.id
        return contract
