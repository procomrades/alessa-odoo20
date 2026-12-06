"""Totals must never be summed across analytic plans.

One journal item produces one analytic line per plan, and each line carries
the whole amount. Measured on the demo: a single item produced two lines of
-1,800 each. So summing every analytic line double counts, and any figure
built that way is meaningless.

No third plan was added for cost codes. In the chart as it stands, "what kind
of cost" is already answered by the account - 510201 materials, 510202
labour, 510203 equipment, 510207 subcontracting, 510209 indirect - so a plan
repeating it would duplicate. That reading is of this chart, not a rule about
contracting companies in general: another chart might not separate cost types
by account, and would need the dimension elsewhere.

What these tests protect is the arithmetic, not the vocabulary: that a figure
comes from the right column, that nothing is summed across plans, and that
renaming a plan changes no number.
"""

from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestAnalyticPlans(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.plans = cls.env['account.analytic.plan'].search([])

    def test_each_plan_has_its_own_column(self):
        columns = [p._column_name() for p in self.plans]
        self.assertEqual(len(columns), len(set(columns)),
                         "two plans sharing a column could not be told apart")

    def test_a_line_belongs_to_one_plan(self):
        """A line sits in one plan's column; it is not shared between them."""
        lines = self.env['account.analytic.line'].search([], limit=200)
        for line in lines:
            filled = [p.name for p in self.plans if line[p._column_name()]]
            self.assertLessEqual(
                len(filled), 1,
                f"analytic line {line.id} appears in several plans: {filled}")

    def test_the_contract_reads_one_plan_only(self):
        """actual_cost must come from the project plan, not from every line."""
        contract = self.env['construction.contract'].search(
            [('analytic_account_id', '!=', False)], limit=1)
        if not contract:
            self.skipTest("no contract with an analytic account on this database")
        Line = self.env['account.analytic.line']
        from_plan = Line.search(
            [('account_id', '=', contract.analytic_account_id.id)])
        expected = -sum(a for a in from_plan.mapped('amount') if a < 0)
        self.assertAlmostEqual(contract.actual_cost, expected, 3)

        everything = Line.search([])
        if len(everything) > len(from_plan):
            global_total = -sum(a for a in everything.mapped('amount') if a < 0)
            self.assertNotEqual(
                contract.actual_cost, global_total,
                "actual cost must not be the sum of every analytic line")

    def test_report_figures_survive_renaming_a_plan(self):
        """Correctness must rest on the column, not on what a plan is called.

        An earlier version of this test forbade a plan from being named for
        materials or labour. That policed names rather than numbers: a plan
        may be called anything, and the reports still have to be right.
        """
        contract = self.env['construction.contract'].search(
            [('analytic_account_id', '!=', False)], limit=1)
        if not contract:
            self.skipTest("no contract with an analytic account on this database")
        before = contract.actual_cost

        plan = contract.analytic_account_id.plan_id
        original = plan.name
        try:
            plan.name = 'Materials and labour'
            contract.invalidate_recordset(['actual_cost'])
            self.assertAlmostEqual(contract.actual_cost, before, 3,
                                   "renaming a plan must not move a figure")
        finally:
            plan.name = original
