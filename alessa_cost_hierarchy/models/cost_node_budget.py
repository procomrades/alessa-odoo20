from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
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
    version_id = fields.Many2one(
        'construction.budget.version', string="Budget Version", index=True,
        ondelete='cascade',
        help="The approved version this line belongs to. Lines carrying no "
             "version are the budget as it stood before versions existed; "
             "they are counted, and no approval has been invented for them.")
    version_state = fields.Selection(related='version_id.state', store=True)
    name = fields.Char(string="Note")
    amount = fields.Monetary(required=True)
    actual = fields.Monetary(compute='_compute_actual',
                             help="Booked against this node and this account.")
    variance = fields.Monetary(compute='_compute_actual')

    _unique_account = models.Constraint(
        'unique(node_id, account_id, version_id)',
        "That account already has a budget line on this node in this version.")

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


    def _frozen(self):
        """Lines of an approved version are part of the record."""
        return self.filtered(
            lambda l: l.version_id and l.version_id.state in ('approved', 'superseded'))

    def write(self, vals):
        if self._frozen():
            raise UserError(_(
                "These budget lines belong to an approved version and cannot "
                "be changed. Approve a new version instead."))
        return super().write(vals)

    def unlink(self):
        if self._frozen():
            raise UserError(_(
                "These budget lines belong to an approved version and cannot "
                "be deleted."))
        return super().unlink()

    @api.constrains('version_id', 'node_id')
    def _check_version_project(self):
        for line in self:
            version, node = line.version_id, line.node_id
            if version and node and version.project_id != node.project_id:
                raise ValidationError(_(
                    "%(line)s puts a budget on %(node)s, which belongs to "
                    "%(other)s, into a version of %(own)s.",
                    line=line.display_name, node=node.display_name,
                    other=node.project_id.display_name,
                    own=version.project_id.display_name))
