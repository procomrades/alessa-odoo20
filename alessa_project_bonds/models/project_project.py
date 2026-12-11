"""The same position, read from the project rather than the contract.

A project may carry more than one contract, so these are sums over its
contracts rather than a second calculation: the contract is where a
guarantee hangs, and a project total computed any other way would be a
second answer to one question.
"""
from odoo import _, api, fields, models


class ProjectProject(models.Model):
    _inherit = 'project.project'

    guarantee_ids = fields.One2many(
        'construction.bank.guarantee', 'project_id', string="الكفالات")
    insurance_ids = fields.One2many(
        'construction.project.insurance', 'project_id', string="التأمين")

    total_issued_lg = fields.Monetary(
        compute='_compute_bond_position', currency_field='currency_id',
        string="الكفالات الصادرة السارية")
    total_cash_margin = fields.Monetary(
        compute='_compute_bond_position', currency_field='currency_id',
        string="الهامش النقدي المحجوز")
    guarantee_count = fields.Integer(compute='_compute_bond_position',
                                     string="عدد الكفالات")
    active_insurance_count = fields.Integer(
        compute='_compute_bond_position', string="وثائق التأمين السارية")

    @api.depends('guarantee_ids.state', 'guarantee_ids.amount',
                 'guarantee_ids.cash_margin_amount',
                 'guarantee_ids.direction', 'insurance_ids.state')
    def _compute_bond_position(self):
        for project in self:
            live = project.guarantee_ids.filtered(
                lambda b: b.state in ('active', 'extended')
                and b.direction == 'issued')
            project.total_issued_lg = sum(live.mapped('amount'))
            project.total_cash_margin = sum(
                live.mapped('cash_margin_amount'))
            project.guarantee_count = len(project.guarantee_ids)
            project.active_insurance_count = len(
                project.insurance_ids.filtered(
                    lambda p: p.state == 'active'))

    def action_view_guarantees(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("كفالات %s", self.display_name),
            'res_model': 'construction.bank.guarantee',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id)],
        }
