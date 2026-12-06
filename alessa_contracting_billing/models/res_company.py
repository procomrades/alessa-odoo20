from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    # The accounts the contracting cycle posts to. Defaults are resolved from
    # the Kuwaiti contracting chart by code in alessa_kw_base; they are plain
    # configuration so any chart can be used.
    contract_retention_receivable_account_id = fields.Many2one(
        'account.account', string="Retention Receivable",
        domain="[('account_type', 'in', ('asset_receivable', 'asset_current'))]",
        help="Amounts withheld by the customer. An asset: the customer still "
             "owes them. Never a deduction from revenue.")
    contract_advance_liability_account_id = fields.Many2one(
        'account.account', string="Customer Advances",
        domain="[('account_type', '=', 'liability_current')]",
        help="Advances received from customers. Recovering an advance on a "
             "payment certificate debits this account, closing the liability.")
    contract_asset_account_id = fields.Many2one(
        'account.account', string="Contract Asset (Unbilled Revenue)",
        domain="[('account_type', 'in', ('asset_current', 'asset_receivable'))]",
        help="Revenue recognised but not yet certified to the customer.")
    contract_liability_account_id = fields.Many2one(
        'account.account', string="Contract Liability (Billings)",
        domain="[('account_type', '=', 'liability_current')]",
        help="Everything certified to the customer is credited here. Billing "
             "never touches revenue, which is what prevents revenue being "
             "recognised twice.")
    contract_revenue_account_id = fields.Many2one(
        'account.account', string="Contract Revenue",
        domain="[('account_type', '=', 'income')]",
        help="Credited only by the percentage-of-completion entry.")
