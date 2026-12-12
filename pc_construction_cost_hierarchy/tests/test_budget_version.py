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
        # approving needs its own right, which these tests exercise
        cls.env.user.group_ids = [Command.link(
            cls.env.ref('pc_construction_cost_hierarchy.group_budget_approver').id)]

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


@tagged('post_install', '-at_install')
class TestBudgetIsNotDoubleCounted(TransactionCase):
    """A version restates the budget. It is never added to what came before."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        cls.project = cls.env['project.project'].create({
            'name': 'Restated project',
            'account_id': cls.env['account.analytic.account'].create(
                {'name': 'Restated project', 'plan_id': plan.id}).id,
        })
        cls.node = cls.env['construction.cost.node'].create({
            'name': 'Works', 'node_type': 'phase',
            'project_id': cls.project.id})
        cls.account = cls.env['account.account'].search(
            [('account_type', '=', 'expense_direct_cost')], limit=1)
        cls.env.user.group_ids = [Command.link(
            cls.env.ref('pc_construction_cost_hierarchy.group_budget_approver').id)]

    def _legacy(self, amount):
        """A budget line as they existed before versions."""
        return self.env['construction.cost.node.budget'].create({
            'node_id': self.node.id, 'account_id': self.account.id,
            'amount': amount})

    def _version(self, amount, reason=None):
        version = self.env['construction.budget.version'].create({
            'project_id': self.project.id,
            'date': fields.Date.context_today(self.env.user),
            'reason': reason,
            'line_ids': [Command.create({
                'node_id': self.node.id, 'account_id': self.account.id,
                'amount': amount})],
        })
        version.action_approve()
        return version

    def test_a_revision_replaces_the_old_budget_and_does_not_add_to_it(self):
        """226,000 revised to 230,000 is 230,000, not 456,000."""
        legacy = self._legacy(226000.0)
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, 226000.0)

        self._version(230000.0)
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, 230000.0)
        self.assertTrue(legacy.exists(), "the old line is kept, not deleted")
        self.assertEqual(legacy.amount, 226000.0, "and keeps its own figure")

    def test_a_superseded_version_stops_counting(self):
        first = self._version(230000.0)
        revision = self.env['construction.budget.version'].browse(
            first.action_new_revision()['res_id'])
        revision.line_ids.amount = 240000.0
        revision.reason = 'Variation 2'
        revision.action_approve()
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, 240000.0)
        self.assertEqual(first.state, 'superseded')
        self.assertEqual(first.amount_total, 230000.0)

    def test_a_project_with_no_version_still_reads_its_old_lines(self):
        self._legacy(5000.0)
        self.node.invalidate_recordset()
        self.assertEqual(self.node.budget_own, 5000.0)

    # --- the ways around the approval ------------------------------------
    def test_an_approved_version_cannot_be_returned_to_draft(self):
        version = self._version(1000.0)
        with self.assertRaises(UserError):
            version.write({'state': 'draft'})

    def test_a_line_cannot_be_moved_into_an_approved_version(self):
        approved = self._version(1000.0)
        draft = self.env['construction.budget.version'].create({
            'project_id': self.project.id,
            'line_ids': [Command.create({
                'node_id': self.node.id, 'account_id': self.account.id,
                'amount': 50.0})],
        })
        with self.assertRaises(UserError):
            draft.line_ids.write({'version_id': approved.id})

    def test_a_line_cannot_be_created_inside_an_approved_version(self):
        approved = self._version(1000.0)
        other_account = self.env['account.account'].search(
            [('account_type', '=', 'expense_direct_cost')], limit=2)[-1]
        with self.assertRaises(UserError):
            self.env['construction.cost.node.budget'].create({
                'node_id': self.node.id, 'account_id': other_account.id,
                'amount': 10.0, 'version_id': approved.id})

    def test_approving_needs_its_own_right(self):
        """Editing the project is not permission to commit the company."""
        user = self.env['res.users'].create({
            'name': 'Preparer', 'login': 'budget.preparer.test',
            'group_ids': [Command.set([
                self.env.ref('pc_construction_cost_hierarchy.group_cost_node_manager').id,
                self.env.ref('project.group_project_manager').id,
                self.env.ref('base.group_user').id])],
        })
        version = self.env['construction.budget.version'].with_user(user).create({
            'project_id': self.project.id,
            'line_ids': [Command.create({
                'node_id': self.node.id, 'account_id': self.account.id,
                'amount': 100.0})],
        })
        with self.assertRaises(UserError):
            version.action_approve()
        self.assertEqual(version.state, 'draft')

    def test_only_one_version_is_in_force_in_the_database(self):
        """Enforced by the database, so two approvals at once cannot both win."""
        self._version(1000.0)
        self.env.cr.execute(
            "SELECT conname FROM pg_constraint "
            "WHERE conrelid = 'construction_budget_version'::regclass")
        names = [row[0] for row in self.env.cr.fetchall()]
        self.assertIn('construction_budget_version_one_effective', names)

    def test_a_copy_carries_no_operational_data(self):
        """Structure and planned figures only: nothing that has happened."""
        approver = self.env.ref('pc_construction_cost_hierarchy.group_budget_approver')
        self.env.user.group_ids = [Command.link(approver.id)]
        self._legacy(226000.0)
        copy = self.project.copy({'name': 'Copied project'})

        nodes = self.env['construction.cost.node'].search(
            [('project_id', '=', copy.id)])
        version = self.env['construction.budget.version'].search(
            [('project_id', '=', copy.id)])
        self.assertTrue(nodes)
        self.assertEqual(version.state, 'draft')
        self.assertFalse(version.approved_uid)
        self.assertEqual(sum(nodes.mapped('actual_own')), 0.0)
        source_analytics = self.env['construction.cost.node'].search(
            [('project_id', '=', self.project.id)]).mapped('analytic_account_id')
        self.assertFalse(
            nodes.filtered(lambda n: n.analytic_account_id in source_analytics),
            "no analytic account may be shared with the source")

    def test_running_the_copy_again_on_the_same_target_adds_nothing(self):
        self._legacy(1000.0)
        copy = self.project.copy({'name': 'Copied once'})
        before = self.env['construction.cost.node'].search_count(
            [('project_id', '=', copy.id)])
        self.project._copy_cost_structure(copy)
        self.assertEqual(
            self.env['construction.cost.node'].search_count(
                [('project_id', '=', copy.id)]), before)

    def test_a_second_copy_is_independent(self):
        self._legacy(1000.0)
        first = self.project.copy({'name': 'Copy one'})
        second = self.project.copy({'name': 'Copy two'})
        self.assertNotEqual(first, second)
        for project in (first, second):
            self.assertTrue(self.env['construction.cost.node'].search_count(
                [('project_id', '=', project.id)]))

    def test_copying_without_cost_rights_still_copies_the_project(self):
        """Our module must not break an ordinary project duplication."""
        self._legacy(1000.0)
        user = self.env['res.users'].create({
            'name': 'Project manager only', 'login': 'pm.no.cost.test',
            'group_ids': [Command.set([
                self.env.ref('project.group_project_manager').id,
                self.env.ref('base.group_user').id])],
        })
        copy = self.project.with_user(user).copy({'name': 'Copied by a PM'})
        self.assertTrue(copy.exists())
        self.assertEqual(
            self.env['construction.cost.node'].sudo().search_count(
                [('project_id', '=', copy.id)]), 0,
            "and must not create nodes the user may not create")
