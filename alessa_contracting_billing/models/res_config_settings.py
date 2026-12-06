from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    contract_retention_receivable_account_id = fields.Many2one(
        related='company_id.contract_retention_receivable_account_id', readonly=False)
    contract_advance_liability_account_id = fields.Many2one(
        related='company_id.contract_advance_liability_account_id', readonly=False)
    contract_asset_account_id = fields.Many2one(
        related='company_id.contract_asset_account_id', readonly=False)
    contract_liability_account_id = fields.Many2one(
        related='company_id.contract_liability_account_id', readonly=False)
    contract_revenue_account_id = fields.Many2one(
        related='company_id.contract_revenue_account_id', readonly=False)
