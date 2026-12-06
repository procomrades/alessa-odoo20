from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    subcontract_cost_account_id = fields.Many2one(
        related='company_id.subcontract_cost_account_id', readonly=False)
    subcontract_retention_account_id = fields.Many2one(
        related='company_id.subcontract_retention_account_id', readonly=False)
    subcontract_advance_account_id = fields.Many2one(
        related='company_id.subcontract_advance_account_id', readonly=False)
    subcontract_materials_account_id = fields.Many2one(
        related='company_id.subcontract_materials_account_id', readonly=False)
