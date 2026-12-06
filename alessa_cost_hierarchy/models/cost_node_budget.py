from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare


class ConstructionCostNodeBudget(models.Model):
    """Budget for one node, by cost account."""
    _name = 'construction.cost.node.budget'
    _description = "Cost Node Budget Line"
    _order = 'node_id, account_id'

    node_id = fields.Many2one('construction.cost.node', required=True,
                              ondelete='cascade')
    project_id = fields.Many2one(related='node_id.project_id', store=True)
    company_id = fields.Many2one(related='node_id.company_id', store=True)
    currency_id = fields.Many2one(related='node_id.currency_id')
    account_id = fields.Many2one(
        'account.account', string="Cost Account", required=True,
        domain="[('account_type', 'in', ('expense', 'expense_direct_cost', "
               "'expense_depreciation'))]")
    name = fields.Char(string="Note")
    amount = fields.Monetary(required=True)
    actual = fields.Monetary(compute='_compute_actual',
                             help="Booked against this node and this account.")
    variance = fields.Monetary(compute='_compute_actual')

    _unique_account = models.Constraint(
        'unique(node_id, account_id)',
        "That account already has a budget line on this node.")

    @api.depends('node_id.analytic_account_id', 'account_id', 'amount')
    def _compute_actual(self):
        AL = self.env['account.analytic.line'].sudo()
        column = self.env['construction.cost.node']._analytic_column()
        for line in self:
            if line.node_id.analytic_account_id and line.account_id:
                amounts = AL.search([
                    (column, '=', line.node_id.analytic_account_id.id),
                    ('general_account_id', '=', line.account_id.id),
                ]).mapped('amount')
                line.actual = -sum(a for a in amounts if a < 0)
            else:
                line.actual = 0.0
            line.variance = line.amount - line.actual

    @api.constrains('amount')
    def _check_amount(self):
        for line in self:
            if float_compare(line.amount, 0.0, precision_digits=3) < 0:
                raise ValidationError(_("A budget cannot be negative."))
