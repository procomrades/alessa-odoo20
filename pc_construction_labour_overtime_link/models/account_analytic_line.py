"""The overtime premium, through Odoo's own timesheet costing."""
from odoo import api, models


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    def _overtime_multiplier(self):
        """Article 64's rate for the kind of day this line is dated.

        Odoo computes a timesheet's analytic amount as
        -unit_amount * _hourly_cost(), and pc_construction_labour multiplies
        that rate by this hook on an overtime line. So the premium reaches
        the cost node, the project and every report built on them without
        any of them being told that overtime exists - which is the whole
        reason the rate goes in here rather than into a figure of our own.
        """
        self.ensure_one()
        if not (self.employee_id and self.date):
            return super()._overtime_multiplier()
        return self.employee_id.kw_overtime_multiplier(self.date)

    # The inherited compute reads the multiplier, which is a fact about the
    # date, so the date has to be in the trigger list. Redeclared with the
    # full list rather than added to, because a field's dependencies come
    # from the decorator on the override that wins - there is no way to
    # extend them from a subclass.
    @api.depends('unit_amount', 'employee_id.site_hourly_rate',
                 'employee_id.hourly_cost', 'is_site_overtime', 'date')
    def _compute_labour_cost_kwd(self):
        return super()._compute_labour_cost_kwd()
