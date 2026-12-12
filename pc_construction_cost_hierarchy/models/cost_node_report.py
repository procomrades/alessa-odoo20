from odoo import fields, models
from odoo.tools import SQL


class CostNodeReport(models.Model):
    """Actual cost by node and account, read straight from the analytic ledger."""
    _name = 'construction.cost.node.report'
    _description = "Cost Node Actuals"
    _auto = False
    _order = 'node_id, date'

    node_id = fields.Many2one('construction.cost.node', readonly=True)
    project_id = fields.Many2one('project.project', readonly=True)
    node_type = fields.Selection([
        ('building', "Building"), ('zone', "Zone / Area"), ('floor', "Floor"),
        ('section', "Section"), ('phase', "Phase"),
    ], readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    currency_id = fields.Many2one('res.currency', readonly=True)
    date = fields.Date(readonly=True)
    general_account_id = fields.Many2one('account.account', string="Account",
                                         readonly=True)
    amount = fields.Monetary(string="Actual Cost", readonly=True)

    @property
    def _table_sql(self):
        # the Buildings plan has its own column on account_analytic_line; its
        # name depends on the plan's id, so it is resolved here
        plan = self.env.ref('pc_construction_cost_hierarchy.plan_buildings',
                            raise_if_not_found=False)
        if not plan:
            return SQL("(SELECT NULL::int AS id WHERE FALSE)")
        column = SQL.identifier(plan.root_id._column_name())
        return SQL("""(
            SELECT
                aal.id                        AS id,
                ccn.id                        AS node_id,
                ccn.project_id                AS project_id,
                ccn.node_type                 AS node_type,
                aal.company_id                AS company_id,
                rc.currency_id                AS currency_id,
                aal.date                      AS date,
                aal.general_account_id        AS general_account_id,
                (-aal.amount)                 AS amount
            FROM account_analytic_line aal
            JOIN construction_cost_node ccn
                 ON ccn.analytic_account_id = aal.%(column)s
            JOIN res_company rc ON rc.id = aal.company_id
            WHERE aal.amount < 0
        )""", column=column)
