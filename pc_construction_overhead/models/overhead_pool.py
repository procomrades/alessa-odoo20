from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

DRIVERS = [
    ('direct_cost', "Share of direct cost"),
    ('revenue', "Share of revenue"),
    ('equal', "Equal split"),
    ('headcount', "Headcount (from timesheets)"),
    ('manual', "Manual weights"),
]


class ConstructionOverheadPool(models.Model):
    """A pool of indirect cost that no single project pays for directly."""
    _name = 'construction.overhead.pool'
    _description = "Overhead Cost Pool"
    _order = 'sequence, name'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')

    account_ids = fields.Many2many(
        'account.account', relation='overhead_pool_account_rel',
        column1='pool_id', column2='account_id', string="Pool Accounts",
        required=True,
        domain="[('account_type', 'in', ('expense', 'expense_depreciation')), "
               "('company_ids', 'in', company_id)]",
        help="The expense accounts whose balance in the period makes up this pool.")
    debit_account_id = fields.Many2one(
        'account.account', string="Charge Projects To", required=True,
        domain="[('account_type', 'in', ('expense_direct_cost', 'expense'))]",
        help="Each project's share is debited here, carrying the project's "
             "analytic account.")
    driver = fields.Selection(DRIVERS, required=True, default='direct_cost',
                              help="How the pool is spread across projects.")
    allocation_percent = fields.Float(
        string="Allocate %", default=100.0,
        help="Share of the pool to spread. Below 100 leaves the rest at head "
             "office, which is normal when part of the cost is genuinely "
             "corporate.")
    note = fields.Text()

    _unique_code = models.Constraint('unique(code, company_id)',
                                     "A pool code must be unique per company.")

    @api.constrains('allocation_percent')
    def _check_percent(self):
        for pool in self:
            if not 0.0 < pool.allocation_percent <= 100.0:
                raise ValidationError(_(
                    "Allocate %% must be above 0 and at most 100 (got %s).",
                    pool.allocation_percent))

    def _pool_balances(self, date_from, date_to):
        """Return {account: balance} for the period, and the total."""
        self.ensure_one()
        # read with sudo: preparing a run does not require ledger access,
        # and without this the balance would silently come back empty
        lines = self.env['account.move.line'].sudo().search([
            ('account_id', 'in', self.account_ids.ids),
            ('parent_state', '=', 'posted'),
            ('date', '>=', date_from),
            ('date', '<=', date_to),
            ('company_id', '=', self.company_id.id),
        ])
        balances = {}
        for line in lines:
            balances.setdefault(line.account_id, 0.0)
            balances[line.account_id] += line.debit - line.credit
        total = sum(balances.values())
        return balances, total
