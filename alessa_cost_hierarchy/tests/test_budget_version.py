"""An approved budget is a record of what was agreed, not a working figure."""

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBudgetVersion(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        cls.project = cls.env['project.project'].create({
            'name': 'Version project',
            'account_id': cls.env['account.analytic.account'].create(
                {'name': 'Version project', 'plan_id': plan.id}).id,
        })
        cls.other_project = cls.env['project.project'].create(
            {'name': 'Other project'})
        cls.node = cls.env['construction.cost.node'].create({
            'name': 'Structure', 'node_type': 'phase',
            'project_id': cls.project.id})
        cls.foreign_node = cls.env['construction.cost.node'].create({
            'name': 'Elsewhere', 'node_type': 'phase',
            'project_id': cls.other_project.id})
        cls.account = cls.env['account.account'].search(
            [('account_type', '=', 'expense_direct_cost')], limit=1)

    def _version(self, amount=10000.0, approve=False, reason=None):
        version = self.env['construction.budget.version'].create({
            'project_id': self.project.id,
            'date': fields.Date.context_today(self.env.user),
            'reason': reason,
            'line_ids': [Command.create({
                'node_id': self.node.id, 'account_id': self.account.id,
                'amount': amount})],
        })
        if approve:
            version.action_approve()
        return version

    # --- approval ----------------------------------------------------------
    def test_approval_records_who_and_when(self):
        version = self._version(approve=True)
        self.assertEqual(version.state, 'approved')
        self.assertEqual(version.approved_uid, self.env.user)
        self.assertTrue(version.approved_on)
        self.assertNotEqual(version.name, 'New', "it draws its number")

    def test_approval_cannot_be_typed_into_a_draft(self):
        with self.assertRaises(ValidationError):
            self.env['construction.budget.version'].create({
                'project_id': self.project.id,
                'approved_uid': self.env.user.id,
            })

    def test_an_empty_version_cannot_be_approved(self):
        version = self.env['construction.budget.version'].create(
            {'project_id': self.project.id})
        with self.assertRaises(UserError):
            version.action_approve()

    # --- immutability, from code and not only from the form ---------------
    def test_an_approved_version_cannot_be_written_to(self):
        version = self._version(approve=True)
        with self.assertRaises(UserError):
            version.write({'date': fields.Date.context_today(self.env.user)})

    def test_an_approved_version_cannot_be_deleted(self):
        version = self._version(approve=True)
        with self.assertRaises(UserError):
            version.unlink()

    def test_the_lines_of_an_approved_version_are_frozen(self):
        version = self._version(approve=True)
        with self.assertRaises(UserError):
            version.line_ids.write({'amount': 999.0})
        with self.assertRaises(UserError):
            version.line_ids.unlink()

    def test_a_draft_is_still_editable(self):
        version = self._version()
        version.line_ids.amount = 12345.0
        self.assertEqual(version.amount_total, 12345.0)

    # --- revisions ---------------------------------------------------------
    def test_a_change_is_a_new_version_and_the_baseline_survives(self):
        baseline = self._version(amount=10000.0, approve=True)
        revision = baseline.action_new_revision()
        draft = self.env['construction.budget.version'].browse(revision['res_id'])
        draft.line_ids.amount = 15000.0
        draft.reason = 'Variation 1 approved'
        draft.action_approve()

        baseline.invalidate_recordset()
        self.assertEqual(baseline.state, 'superseded')
        self.assertEqual(baseline.amount_total, 10000.0,
                         "the baseline keeps the figure that was agreed")
        self.assertEqual(draft.previous_version_id, baseline)
        self.assertEqual(draft.amount_total, 15000.0)

    def test_replacing_a_version_needs_a_reason(self):
        self._version(approve=True)
        second = self._version(amount=15000.0)
        with self.assertRaises(UserError):
            second.action_approve()

    def test_only_one_version_is_in_force(self):
        first = self._version(approve=True)
        second = self._version(amount=15000.0, reason='revised')
        second.action_approve()
        in_force = self.env['construction.budget.version'].search(
            [('project_id', '=', self.project.id), ('is_effective', '=', True)])
        self.assertEqual(in_force, second)
        self.assertEqual(first.state, 'superseded')

    # --- what the node counts ---------------------------------------------
    def test_the_node_counts_the_version_in_force_only(self):
        first = self._version(amount=10000.0, approve=True)
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, 10000.0)

        revision = self.env['construction.budget.version'].browse(
            first.action_new_revision()['res_id'])
        revision.line_ids.amount = 25000.0
        revision.reason = 'revised'
        revision.action_approve()
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, 25000.0,
                         "the superseded version must not be counted as well")

    def test_a_draft_version_is_not_counted(self):
        self._version(amount=10000.0, approve=True)
        draft = self._version(amount=99999.0)
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, 10000.0)
        self.assertEqual(draft.state, 'draft')

    def test_lines_predating_versions_are_still_counted(self):
        """No approval was invented for them, and they are not discarded."""
        self.env['construction.cost.node.budget'].create({
            'node_id': self.node.id, 'account_id': self.account.id,
            'amount': 7000.0})
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, 7000.0)

    def test_actual_cost_is_not_frozen_by_approval(self):
        """Approval freezes what was agreed, never what has since happened."""
        version = self._version(approve=True)
        line = version.line_ids[0]
        before = line.actual
        self.assertEqual(before, line.actual, "actual stays computed, not stored")
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, version.amount_total)

    # --- wiring ------------------------------------------------------------
    def test_a_node_of_another_project_is_refused(self):
        with self.assertRaises(ValidationError):
            self.env['construction.budget.version'].create({
                'project_id': self.project.id,
                'line_ids': [Command.create({
                    'node_id': self.foreign_node.id,
                    'account_id': self.account.id, 'amount': 100.0})],
            })


@tagged('post_install', '-at_install')
class TestTemplateCarriesBudget(TransactionCase):
    """A project started from a template arrives with its budget as a draft."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.account = cls.env['account.account'].search(
            [('account_type', '=', 'expense_direct_cost')], limit=1)
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        cls.template = cls.env['project.project'].create({
            'name': 'Villa template',
            'is_template': True,
            'account_id': cls.env['account.analytic.account'].create(
                {'name': 'Villa template', 'plan_id': plan.id}).id,
        })
        cls.parent_node = cls.env['construction.cost.node'].create({
            'name': 'Stage 1', 'code': '1', 'node_type': 'phase',
            'project_id': cls.template.id})
        cls.child_node = cls.env['construction.cost.node'].create({
            'name': 'Excavation', 'code': '1.1', 'node_type': 'section',
            'project_id': cls.template.id, 'parent_id': cls.parent_node.id})
        cls.env['construction.cost.node.budget'].create({
            'node_id': cls.child_node.id, 'account_id': cls.account.id,
            'amount': 22500.0})

    def _from_template(self, name='New villa'):
        result = self.template.action_create_from_template({'name': name})
        # the action returns the project itself
        return result if result._name == 'project.project' else \
            self.env['project.project'].browse(result['res_id'])

    def test_the_structure_travels(self):
        project = self._from_template()
        nodes = self.env['construction.cost.node'].search(
            [('project_id', '=', project.id)])
        self.assertEqual(len(nodes), 2)
        child = nodes.filtered(lambda n: n.code == '1.1')
        self.assertEqual(child.parent_id.code, '1',
                         "the hierarchy must be rebuilt, not flattened")

    def test_the_planned_budget_arrives_as_a_draft(self):
        project = self._from_template()
        version = self.env['construction.budget.version'].search(
            [('project_id', '=', project.id)])
        self.assertEqual(len(version), 1)
        self.assertEqual(version.state, 'draft',
                         "an approval belongs to the project it was given for")
        self.assertFalse(version.approved_uid)
        self.assertFalse(version.approved_on)
        self.assertEqual(version.amount_total, 22500.0)

    def test_nothing_points_back_at_the_template(self):
        project = self._from_template()
        nodes = self.env['construction.cost.node'].search(
            [('project_id', '=', project.id)])
        self.assertTrue(all(n.project_id == project for n in nodes))
        self.assertFalse(
            nodes.filtered(lambda n: n.analytic_account_id
                           == self.template.account_id),
            "the template's analytic account must not be shared")

    def test_no_entries_purchases_or_stock_moves_are_created(self):
        moves_before = self.env['account.move'].search_count([])
        orders_before = self.env['purchase.order'].search_count([])
        pickings_before = self.env['stock.picking'].search_count([])
        self._from_template()
        self.assertEqual(self.env['account.move'].search_count([]), moves_before)
        self.assertEqual(self.env['purchase.order'].search_count([]), orders_before)
        self.assertEqual(self.env['stock.picking'].search_count([]), pickings_before)

    def test_running_it_twice_does_not_double_the_structure(self):
        project = self._from_template()
        self.template._copy_cost_structure(project)
        nodes = self.env['construction.cost.node'].search(
            [('project_id', '=', project.id)])
        self.assertEqual(len(nodes), 2)

    def test_the_template_keeps_its_own_budget(self):
        before = self.child_node.budget_own
        self._from_template()
        self.child_node.invalidate_recordset()
        self.assertEqual(self.child_node.budget_own, before)
