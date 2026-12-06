from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    subcontract_cost_account_id = fields.Many2one(
        'account.account', string="Subcontracting Cost",
        domain="[('account_type', 'in', ('expense', 'expense_direct_cost'))]",
        help="Work certified to subcontractors is charged here.")
    subcontract_retention_account_id = fields.Many2one(
        'account.account', string="Retention Payable - Subcontractors",
        domain="[('account_type', '=', 'liability_current')]",
        help="Retention withheld from subcontractors. A liability: it is still "
             "owed to them.")
    subcontract_advance_account_id = fields.Many2one(
        'account.account', string="Advances to Subcontractors",
        domain="[('account_type', 'in', ('asset_current', 'asset_prepayments'))]",
        help="Advances paid out. Recovering one on a certificate credits this "
             "account, so the advance is actually extinguished.")
    subcontract_materials_account_id = fields.Many2one(
        'account.account', string="Materials on Site",
        domain="[('account_type', '=', 'asset_current')]",
        help="Materials delivered but not yet built in. An asset until consumed.")
