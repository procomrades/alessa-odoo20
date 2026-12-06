from odoo import fields, models
from odoo.tools import SQL


class ProjectCostRollup(models.Model):
    """Direct and allocated-overhead cost per project, side by side.

    A SQL view over the analytic ledger: nothing is stored twice, so the
    roll-up cannot drift from the accounts it reads.
    """
    _name = 'construction.project.cost.rollup'
    _description = "Project Cost Roll-up"
    _auto = False
    _order = 'project_id, date'

    project_id = fields.Many2one('project.project', readonly=True)
    analytic_account_id = fields.Many2one('account.analytic.account', readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    currency_id = fields.Many2one('res.currency', readonly=True)
    date = fields.Date(readonly=True)
    general_account_id = fields.Many2one('account.account', string="Account",
                                         readonly=True)
    cost_type = fields.Selection([
        ('direct', "Direct"),
        ('indirect', "Allocated Overhead"),
    ], readonly=True)
    amount = fields.Monetary(string="Cost", readonly=True,
                             help="Positive figures are costs borne by the project.")

    @property
    def _table_sql(self):
        return SQL("""(
            SELECT
                aal.id                                        AS id,
                pp.id                                         AS project_id,
                aal.account_id                                AS analytic_account_id,
                aal.company_id                                AS company_id,
                rc.currency_id                                AS currency_id,
                aal.date                                      AS date,
                aal.general_account_id                        AS general_account_id,
                CASE WHEN aal.general_account_id IN (
                        SELECT debit_account_id
                        FROM construction_overhead_pool
                     ) THEN 'indirect' ELSE 'direct' END      AS cost_type,
                (-aal.amount)                                 AS amount
            FROM account_analytic_line aal
            JOIN project_project pp       ON pp.account_id = aal.account_id
            JOIN res_company rc           ON rc.id = aal.company_id
            JOIN account_account aa       ON aa.id = aal.general_account_id
            WHERE aal.amount < 0
              AND aa.account_type IN ('expense', 'expense_direct_cost',
                                      'expense_depreciation')
        )""")
