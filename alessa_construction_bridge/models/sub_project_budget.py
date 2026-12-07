from odoo import models


class SubProjectBudget(models.Model):
    """Make the progress bar read the cost the job actually carries.

    The app works out utilization by summing the lines of its own
    completed work orders - material, plant, labour, overhead. This
    company does not record cost that way: it buys on purchase orders
    carrying an analytic distribution, and the job's analytic account is
    where every dinar lands. So the bar sat at 0% on a villa that had
    spent 397,605.000, and the only way to move it would have been to
    enter the same spend a second time as work-order lines.

    Reading the analytic account instead costs nothing and duplicates
    nothing. The figure it shows is spend against the value contracted,
    because these jobs carry no cost budget of their own - so the bar
    fills as the margin is consumed, and reaching 100% means the job has
    spent what it sold for.

    A sub project whose job records no analytic cost keeps the app's own
    calculation untouched: the legacy sub project beside these reads 8.4%
    from its work orders, and replacing that with a zero because its
    analytic account happens to be empty would be losing a real figure to
    gain nothing.
    """
    _inherit = 'sub.project.budget'

    def compute_used_budget(self):
        result = super().compute_used_budget()
        Line = self.env['account.analytic.line'].sudo()
        for budget in self:
            project = budget.sub_project_id.project_id
            account = project.account_id if project else False
            if not account:
                continue
            costs = Line.search([
                ('account_id', '=', account.id),
                ('amount', '<', 0),
            ])
            if not costs:
                continue
            spent = -sum(costs.mapped('amount'))
            total = budget.total_budget_amount
            budget.utilization_amount = spent
            budget.progress = round(spent * 100.0 / total, 1) if total else 0.0
        return result
