"""The building axis must roll up, stay inside its project, and ride along with
the project on the same analytic distribution rather than replacing it.
"""
from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestCostHierarchy(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        A = cls.env['account.account']

        def account(code, name, atype):
            found = A.search([('code', '=', code)], limit=1)
            return found or A.create(
                {'code': code, 'name': name, 'account_type': atype})

        cls.acc_materials = account('510201', 'Project materials',
                                    'expense_direct_cost')
        cls.acc_labour = account('510202', 'Project labour', 'expense_direct_cost')
        cls.acc_payable = account('210101', 'Suppliers', 'liability_payable')
        cls.journal = cls.env['account.journal'].search(
            [('type', '=', 'general')], limit=1)

        project_plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        cls.project_analytic = cls.env['account.analytic.account'].create(
            {'name': 'Compound - test', 'plan_id': project_plan.id})
        cls.project = cls.env['project.project'].create(
            {'name': 'Compound - test', 'account_id': cls.project_analytic.id})
        cls.other_project = cls.env['project.project'].create(
            {'name': 'Other - test'})

        Node = cls.env['construction.cost.node']
        cls.b1 = Node.create({'name': 'Building 1', 'code': 'B1',
                              'node_type': 'building',
                              'project_id': cls.project.id})
        cls.b1_g = Node.create({'name': 'Ground floor', 'code': 'B1-G',
                                'node_type': 'floor', 'project_id': cls.project.id,
                                'parent_id': cls.b1.id})
        cls.b1_1 = Node.create({'name': 'First floor', 'code': 'B1-1',
                                'node_type': 'floor', 'project_id': cls.project.id,
                                'parent_id': cls.b1.id})
        cls.b2 = Node.create({'name': 'Building 2', 'code': 'B2',
                              'node_type': 'building',
                              'project_id': cls.project.id})

    def _book(self, node, account, amount, with_project=True):
        """Post a cost carrying the project and the node together."""
        distribution = {str(node.analytic_account_id.id): 100.0}
        if with_project:
            distribution[str(self.project_analytic.id)] = 100.0
        move = self.env['account.move'].create({
            'move_type': 'entry', 'journal_id': self.journal.id,
            'date': '2026-05-15', 'ref': f'cost {node.code}',
            'line_ids': [
                (0, 0, {'name': 'cost', 'account_id': account.id,
                        'debit': amount, 'credit': 0.0,
                        'analytic_distribution': distribution}),
                (0, 0, {'name': 'cost', 'account_id': self.acc_payable.id,
                        'debit': 0.0, 'credit': amount}),
            ]})
        move.action_post()
        return move

    # ------------------------------------------------------------------
    def test_each_node_gets_its_own_analytic_account(self):
        self.assertTrue(self.b1.analytic_account_id)
        self.assertNotEqual(self.b1.analytic_account_id,
                            self.b1_g.analytic_account_id)
        plan = self.env.ref('alessa_cost_hierarchy.plan_buildings')
        self.assertEqual(self.b1.analytic_account_id.plan_id, plan)
        # and it is a different plan from the project's, which is the point
        self.assertNotEqual(self.b1.analytic_account_id.plan_id.root_id,
                            self.project_analytic.plan_id.root_id)

    def test_complete_name_shows_the_path(self):
        self.assertEqual(self.b1_g.complete_name,
                         "[B1] Building 1 / [B1-G] Ground floor")

    def test_cost_counts_for_the_node_and_its_ancestors(self):
        self._book(self.b1_g, self.acc_materials, 12000.0)
        self._book(self.b1_1, self.acc_materials, 8000.0)
        self._book(self.b2, self.acc_labour, 5000.0)
        for node in (self.b1, self.b1_g, self.b1_1, self.b2):
            node.invalidate_recordset()

        self.assertAlmostEqual(self.b1_g.actual_own, 12000.0, places=2)
        self.assertAlmostEqual(self.b1.actual_own, 0.0, places=2,
                               msg="Nothing was booked on the building itself.")
        self.assertAlmostEqual(self.b1.actual_total, 20000.0, places=2,
                               msg="A building must carry its floors' cost.")
        self.assertAlmostEqual(self.b2.actual_total, 5000.0, places=2)

    def test_the_project_still_gets_the_cost_too(self):
        """The building axis sits beside the project, it does not replace it."""
        self._book(self.b1_g, self.acc_materials, 7000.0)
        lines = self.env['account.analytic.line'].search(
            [('account_id', '=', self.project_analytic.id)])
        self.assertAlmostEqual(-sum(lines.mapped('amount')), 7000.0, places=2)
        # the building plan has its own column on the analytic line
        column = self.env['construction.cost.node']._analytic_column()
        node_lines = self.env['account.analytic.line'].search(
            [(column, '=', self.b1_g.analytic_account_id.id)])
        self.assertAlmostEqual(-sum(node_lines.mapped('amount')), 7000.0, places=2)

    def test_budget_rolls_up_and_variance_turns_negative_on_overrun(self):
        self.env['construction.cost.node.budget'].create([
            {'node_id': self.b1_g.id, 'account_id': self.acc_materials.id,
             'amount': 10000.0},
            {'node_id': self.b1_1.id, 'account_id': self.acc_materials.id,
             'amount': 9000.0},
        ])
        self._book(self.b1_g, self.acc_materials, 12000.0)
        for node in (self.b1, self.b1_g, self.b1_1):
            node.invalidate_recordset()

        self.assertAlmostEqual(self.b1.budget_total, 19000.0, places=2)
        self.assertAlmostEqual(self.b1_g.variance, -2000.0, places=2,
                               msg="An overspent floor must show a negative variance.")
        self.assertAlmostEqual(self.b1.actual_total, 12000.0, places=2)
        self.assertAlmostEqual(self.b1.variance, 7000.0, places=2)
        self.assertAlmostEqual(self.b1_g.consumed_percent, 120.0, places=2)

    def test_budget_line_actual_is_per_account(self):
        budget = self.env['construction.cost.node.budget'].create(
            {'node_id': self.b1_g.id, 'account_id': self.acc_materials.id,
             'amount': 10000.0})
        self._book(self.b1_g, self.acc_materials, 4000.0)
        self._book(self.b1_g, self.acc_labour, 3000.0)   # a different account
        budget.invalidate_recordset()
        self.assertAlmostEqual(budget.actual, 4000.0, places=2,
                               msg="Labour must not count against a materials budget.")
        self.assertAlmostEqual(budget.variance, 6000.0, places=2)

    # ------------------------------------------------------------------
    def test_hierarchy_cannot_span_projects(self):
        with self.assertRaises(ValidationError):
            self.env['construction.cost.node'].create({
                'name': 'Stray', 'code': 'X1', 'node_type': 'building',
                'project_id': self.other_project.id, 'parent_id': self.b1.id})

    def test_a_node_cannot_be_its_own_ancestor(self):
        # Odoo's own parent-store guard fires first and raises UserError;
        # our constraint is the backstop if that ever changes
        with self.assertRaises((ValidationError, UserError)):
            self.b1.parent_id = self.b1_g

    def test_code_is_unique_within_a_project(self):
        with self.assertRaises(Exception):
            with self.env.cr.savepoint():
                self.env['construction.cost.node'].create({
                    'name': 'Duplicate', 'code': 'B1', 'node_type': 'building',
                    'project_id': self.project.id})

    def test_a_node_carrying_cost_cannot_be_deleted(self):
        self._book(self.b2, self.acc_labour, 1000.0)
        self.b2.invalidate_recordset()
        with self.assertRaises(UserError):
            self.b2.unlink()

    def test_an_empty_node_can_be_deleted_with_its_analytic_account(self):
        node = self.env['construction.cost.node'].create({
            'name': 'Temporary', 'code': 'TMP', 'node_type': 'zone',
            'project_id': self.project.id})
        analytic = node.analytic_account_id
        node.unlink()
        self.assertFalse(analytic.exists())

    # ------------------------------------------------------------------
    def test_setting_a_cost_node_on_a_line_writes_the_distribution(self):
        move = self.env['account.move'].create({
            'move_type': 'entry', 'journal_id': self.journal.id,
            'date': '2026-05-20',
            'line_ids': [
                (0, 0, {'name': 'cost', 'account_id': self.acc_materials.id,
                        'debit': 500.0, 'credit': 0.0,
                        'cost_node_id': self.b1_g.id}),
                (0, 0, {'name': 'cost', 'account_id': self.acc_payable.id,
                        'debit': 0.0, 'credit': 500.0}),
            ]})
        line = move.line_ids.filtered(lambda l: l.cost_node_id)
        self.assertIn(str(self.b1_g.analytic_account_id.id),
                      line.analytic_distribution or {})

    def test_changing_the_node_replaces_the_old_one(self):
        move = self.env['account.move'].create({
            'move_type': 'entry', 'journal_id': self.journal.id,
            'date': '2026-05-21',
            'line_ids': [
                (0, 0, {'name': 'cost', 'account_id': self.acc_materials.id,
                        'debit': 500.0, 'credit': 0.0,
                        'cost_node_id': self.b1_g.id}),
                (0, 0, {'name': 'cost', 'account_id': self.acc_payable.id,
                        'debit': 0.0, 'credit': 500.0}),
            ]})
        line = move.line_ids.filtered(lambda l: l.cost_node_id)
        line.cost_node_id = self.b1_1
        distribution = line.analytic_distribution or {}
        self.assertIn(str(self.b1_1.analytic_account_id.id), distribution)
        self.assertNotIn(str(self.b1_g.analytic_account_id.id), distribution,
                         "The previous node must be replaced, not accumulated.")

    def test_the_actuals_report_sees_node_costs(self):
        self._book(self.b1_g, self.acc_materials, 2500.0)
        rows = self.env['construction.cost.node.report'].search(
            [('node_id', '=', self.b1_g.id)])
        self.assertAlmostEqual(sum(rows.mapped('amount')), 2500.0, places=2)
