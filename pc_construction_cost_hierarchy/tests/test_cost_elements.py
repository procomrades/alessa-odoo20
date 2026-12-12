"""The node's cost breakdown: every line in exactly one bucket.

The thing being protected is an invariant, not a number. A breakdown whose
parts add up to less than the total it sits beside hides a cost; one whose
parts add up to more counts something twice; and both look like ordinary
figures on a screen. So the classification returns one element per line and
the buckets are read out of that single pass, and the test that matters is
that the parts equal the whole.

Amounts are chosen so the arithmetic is checkable and the third decimal is
never zero: 46,500.125 of material and 18,250.375 of subcontract against a
total of 64,750.500.
"""
from psycopg2 import IntegrityError

from odoo import fields
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

from odoo.addons.pc_construction_cost_hierarchy.models.cost_element import (
    COST_ELEMENTS, UNCLASSIFIED)


@tagged('post_install', '-at_install')
class TestCostElements(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        Account = cls.env['account.account']

        def account(code, name):
            found = Account.with_company(cls.company).search(
                [('code', '=', code)], limit=1)
            return found or Account.create({
                'code': code, 'name': name,
                'account_type': 'expense_direct_cost'})

        cls.acc_material = account('510201', 'Project Materials')
        cls.acc_subcontract = account('510207', 'Subcontracting')
        cls.acc_stray = account('519999', 'Something nobody mapped')

        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = cls.env['account.analytic.account'].create(
            {'name': 'Elements project', 'plan_id': plan.id})
        cls.project = cls.env['project.project'].create(
            {'name': 'فيلا العناصر', 'account_id': analytic.id})
        cls.node = cls.env['construction.cost.node'].create({
            'code': 'EL-N', 'name': "الدور الأرضي", 'node_type': 'zone',
            'project_id': cls.project.id})
        cls.column = cls.env['account.analytic.line']._node_column()

        Element = cls.env['construction.cost.element']
        for element, account in (('material', cls.acc_material),
                                 ('subcontract', cls.acc_subcontract)):
            existing = Element.search([('company_id', '=', cls.company.id),
                                       ('element', '=', element)])
            if existing:
                existing.account_id = account
            else:
                Element.create({'company_id': cls.company.id,
                                'element': element,
                                'account_id': account.id})

    def _line(self, amount, account=None, name='cost'):
        """An analytic line on the node, costed negative like the ledger."""
        return self.env['account.analytic.line'].create({
            'name': name,
            'date': fields.Date.context_today(self.env.user),
            'amount': -amount,
            'company_id': self.company.id,
            'general_account_id': account.id if account else False,
            self.column: self.node.analytic_account_id.id,
        })

    def _read(self):
        self.node.invalidate_recordset()
        return self.node

    # --- the mapping ----------------------------------------------------
    def test_an_unmapped_chart_loses_nothing(self):
        """With no mapping at all the breakdown reads zero and every cost
        lands under unclassified. That is the honest failure: the total is
        still right and the detail is still visible, so a company that has
        not configured the mapping sees "unclassified 64,750.500" rather
        than a breakdown that quietly disagrees with its own total."""
        self.env['construction.cost.element'].search(
            [('company_id', '=', self.company.id)]).unlink()
        self._line(46500.125, self.acc_material)
        self._line(18250.375, self.acc_subcontract)
        node = self._read()
        self.assertEqual(node.actual_material, 0.0)
        self.assertAlmostEqual(node.actual_other, 64750.500, 3)
        self.assertAlmostEqual(node.actual_own, 64750.500, 3)

    def test_the_nine_elements_match_the_estimates(self):
        """The keys are a contract between two modules that cannot import
        each other: this one does not depend on estimating, and must not.
        If estimating renames an element, this is where it is caught rather
        than in a report that silently reads zero - and where estimating is
        absent the check has nothing to say, so it stands down.
        """
        try:
            from odoo.addons.pc_construction_estimating.models.estimate import (
                COST_ELEMENTS as ESTIMATE_ELEMENTS)
        except ImportError:
            self.skipTest("pc_construction_estimating is not installed here")
        self.assertEqual([key for key, _ in COST_ELEMENTS],
                         [key for key, _ in ESTIMATE_ELEMENTS])

    def test_one_account_maps_to_one_element(self):
        """Two elements on one account would count its cost twice."""
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            with self.cr.savepoint():
                self.env['construction.cost.element'].create({
                    'company_id': self.company.id, 'element': 'tools',
                    'account_id': self.acc_material.id})

    # --- the breakdown ---------------------------------------------------
    def test_material_and_subcontract_are_read_apart(self):
        self._line(46500.125, self.acc_material)
        self._line(18250.375, self.acc_subcontract)
        node = self._read()
        self.assertAlmostEqual(node.actual_material, 46500.125, 3)
        self.assertAlmostEqual(node.actual_subcontract, 18250.375, 3)
        self.assertAlmostEqual(node.actual_own, 64750.500, 3)

    def test_an_unmapped_account_is_shown_not_dropped(self):
        """A cost that reaches a node with an account nobody mapped is
        still a cost. Shown under unclassified, because a breakdown that
        does not add up to its own total is one nobody believes."""
        self._line(46500.125, self.acc_material)
        self._line(1234.567, self.acc_stray)
        node = self._read()
        self.assertAlmostEqual(node.actual_material, 46500.125, 3)
        self.assertAlmostEqual(node.actual_other, 1234.567, 3)

    def test_a_line_with_no_account_is_unclassified(self):
        self._line(500.0, None)
        self.assertAlmostEqual(self._read().actual_other, 500.0, 3)

    def test_the_parts_equal_the_whole(self):
        """The invariant. Every bucket the node can report, summed, is the
        total it sits beside - so nothing is counted twice and nothing is
        lost."""
        self._line(46500.125, self.acc_material)
        self._line(18250.375, self.acc_subcontract)
        self._line(1234.567, self.acc_stray)
        node = self._read()
        parts = (node.actual_material + node.actual_subcontract
                 + node.actual_other)
        self.assertAlmostEqual(parts, node.actual_own, 3)

    def test_income_on_the_node_is_not_netted_off_its_cost(self):
        """A node reports what it consumed. A credit is not negative cost."""
        self._line(46500.125, self.acc_material)
        self._line(-5000.0, self.acc_material)      # a positive amount
        node = self._read()
        self.assertAlmostEqual(node.actual_material, 46500.125, 3)
        self.assertAlmostEqual(node.actual_own, 46500.125, 3)

    def test_a_node_with_no_analytic_account_reads_zero(self):
        bare = self.env['construction.cost.node'].create({
            'code': 'EL-X', 'name': "بلا حساب", 'node_type': 'section',
            'project_id': self.project.id})
        bare.analytic_account_id = False
        self.assertEqual(bare._actuals_by_element(), {})
        self.assertEqual(bare.actual_material, 0.0)

    def test_the_classifier_returns_exactly_one_element(self):
        line = self._line(100.0, self.acc_subcontract)
        self.assertEqual(line._cost_element(), 'subcontract')
        stray = self._line(100.0, self.acc_stray)
        self.assertEqual(stray._cost_element(), UNCLASSIFIED)
