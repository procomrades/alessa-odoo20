"""Totals must never be summed across analytic plans.

One journal item produces one analytic line per plan, and each line carries
the whole amount. Measured on the demo: a single item produced two lines of
-1,800 each. So summing every analytic line double counts, and any figure
built that way is meaningless.

No third plan was added for cost codes. The chart already answers "what kind
of cost" by account - 510201 materials, 510202 labour, 510203 equipment,
510207 subcontracting, 510209 indirect - and a plan repeating that would be
the duplication these tests exist to prevent. The two plans answer the two
questions the account cannot: which project, and which part of the works.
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

    def test_no_plan_repeats_the_account_dimension(self):
        """Cost type belongs to the chart, not to a plan.

        A plan named for materials, labour, equipment or subcontracting would
        be saying what account 510201 to 510209 already says, and the two
        would drift.
        """
        forbidden = ('material', 'labour', 'equipment', 'subcontract',
                     'overhead', 'cost code', 'cost type')
        for plan in self.plans:
            name = (plan.name or '').lower()
            for word in forbidden:
                self.assertNotIn(
                    word, name,
                    f"plan '{plan.name}' repeats what the account already says")
