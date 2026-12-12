"""Equipment, read beside material, labour and subcontract.

The node's actual cost needed no hook: _compute_figures already sums every
analytic line on the node's account, so a deployment line reaches it the
moment it carries the node. Adding a second rollup for plant would double
count the thing it was meant to show.

What was missing is the division. A node that reads 41,300 consumed
answers "how much" and not "on what", and the first question anyone asks
of an overrun is which of the four it was. So the same lines are read once
more, split by the mark the deployment sheet left on them.
"""
from odoo import api, fields, models


class ConstructionCostNode(models.Model):
    _inherit = 'construction.cost.node'

    actual_equipment = fields.Monetary(
        compute='_compute_equipment_figures', string="فعلي المعدات",
        help="ما صُرف على هذه العقدة من تشغيل المعدات، من نفس السطور "
             "التحليلية التي يقرأها الفعلي الكلي.")
    actual_equipment_hours = fields.Float(
        compute='_compute_equipment_figures', string="ساعات المعدات",
        digits='Product Unit',
        help="مجموع ساعات المعدات المحسوبة بالساعة. المحسوبة باليوم لا "
             "تُجمع معها، فالساعة واليوم وحدتان لا تُضافان.")
    actual_equipment_days = fields.Float(
        compute='_compute_equipment_figures', string="أيام المعدات",
        digits='Product Unit')
    equipment_percent = fields.Float(
        compute='_compute_equipment_figures',
        string="نسبة المعدات من الفعلي %")
    owned_equipment_cost = fields.Monetary(
        compute='_compute_equipment_figures', string="فعلي المعدات المملوكة")
    rented_equipment_cost = fields.Monetary(
        compute='_compute_equipment_figures', string="فعلي المعدات المستأجرة",
        help="ما يُطابَق بفواتير المورّدين. وهو الرقم الذي يُقارن بها، "
             "لا الإجمالي.")

    @api.depends('analytic_account_id', 'actual_own')
    def _compute_equipment_figures(self):
        """Read out of the node's single classification, not re-derived.

        See the same method in pc_construction_labour: one classification,
        every figure reading its own key, so the parts of the breakdown
        cannot add up to more than the total beside them.
        """
        AL = self.env['account.analytic.line'].sudo()
        column = AL._node_column()
        for node in self:
            node.actual_equipment = 0.0
            node.actual_equipment_hours = 0.0
            node.actual_equipment_days = 0.0
            node.equipment_percent = 0.0
            node.owned_equipment_cost = 0.0
            node.rented_equipment_cost = 0.0
            if not node.analytic_account_id:
                continue
            node.actual_equipment = node._actuals_by_element().get(
                'equipment', 0.0)

            # Owned against hired, and the hours and days, come off the
            # plant lines themselves: the element total says how much, and
            # these say what of. The hired figure is the one a supplier's
            # invoice is checked against.
            lines = AL.search([
                (column, '=', node.analytic_account_id.id),
                ('equipment_log_line_id', '!=', False),
            ])

            def spent(records):
                return -sum(a for a in records.mapped('amount') if a < 0)

            node.owned_equipment_cost = spent(lines.filtered(
                lambda l: l.equipment_id.ownership == 'owned'))
            node.rented_equipment_cost = spent(lines.filtered(
                lambda l: l.equipment_id.ownership == 'rented'))
            # Hours and days are not added together: one hour of a breaker
            # and one day of a crane are two units, and a total of "2" over
            # them would be a number with no meaning.
            node.actual_equipment_hours = sum(lines.filtered(
                lambda l: l.equipment_id.billing_basis == 'hourly')
                .mapped('unit_amount'))
            node.actual_equipment_days = sum(lines.filtered(
                lambda l: l.equipment_id.billing_basis == 'daily')
                .mapped('unit_amount'))
            if node.actual_own:
                node.equipment_percent = (
                    node.actual_equipment / node.actual_own * 100.0)
