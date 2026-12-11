from odoo import api, fields, models


class ConstructionCostNode(models.Model):
    """Labour, read beside materials instead of inside one total.

    The node's actual cost needed no hook: _compute_figures already sums
    every analytic line on the node's account, so a timesheet reaches it the
    moment it carries the node. Adding a second rollup for labour would have
    double counted the thing it was meant to show.

    What was missing is the division. A node that reads 41,300 consumed
    answers "how much" and not "on what", and the first question anyone asks
    of an overrun is whether it was labour or material. So the same lines are
    read once more, split by whether an employee is on them.
    """
    _inherit = 'construction.cost.node'

    actual_labour = fields.Monetary(
        compute='_compute_labour_figures', string="فعلي العمالة",
        help="ما صُرف على هذه العقدة من ساعات عمل، من نفس السطور التحليلية "
             "التي يقرأها الفعلي الكلي.")
    actual_labour_hours = fields.Float(
        compute='_compute_labour_figures', string="ساعات العمل",
        digits='Product Unit')
    labour_percent = fields.Float(
        compute='_compute_labour_figures', string="نسبة العمالة من الفعلي %")

    @api.depends('analytic_account_id', 'actual_own')
    def _compute_labour_figures(self):
        """Read out of the node's single classification, not re-derived.

        This used to search the node's lines again for an employee_id. It
        gave the same answer, and it was a second place the division was
        made - so when equipment arrived there were two domains that had to
        be kept from overlapping, and nothing checked that they did. Now
        _actuals_by_element() classifies each line once and every figure
        reads its own key, so the parts cannot exceed the whole.
        """
        AL = self.env['account.analytic.line'].sudo()
        column = AL._node_column()
        for node in self:
            node.actual_labour = 0.0
            node.actual_labour_hours = 0.0
            node.labour_percent = 0.0
            if not node.analytic_account_id:
                continue
            node.actual_labour = node._actuals_by_element().get('labour', 0.0)
            # Hours are not money and are not in the element totals: they
            # are counted off the timesheets themselves.
            node.actual_labour_hours = sum(AL.search([
                (column, '=', node.analytic_account_id.id),
                ('employee_id', '!=', False),
            ]).mapped('unit_amount'))
            if node.actual_own:
                node.labour_percent = node.actual_labour / node.actual_own * 100.0
