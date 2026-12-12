"""Field service built on Project and Maintenance.

The visit lifecycle must be real: a visit cannot be completed with checks
outstanding or without the customer's signature, and what was used on site must
reach the project's costs.
"""
from odoo import Command, fields
from odoo.tools import BinaryBytes
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged

# Odoo 20 binary fields take a BinaryValue built from raw bytes
SIGNATURE = BinaryBytes(b'\x89PNG\r\n\x1a\n test signature')


@tagged('post_install', '-at_install')
class TestFieldService(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        cls.analytic = cls.env['account.analytic.account'].create(
            {'name': 'FSM project - test', 'plan_id': plan.id})
        cls.template = cls.env.ref('pc_construction_field_service.worksheet_installation')
        cls.project = cls.env['project.project'].create({
            'name': 'Field Service - test',
            'is_fsm': True,
            'account_id': cls.analytic.id,
            'fsm_worksheet_template_id': cls.template.id,
        })
        cls.customer = cls.env['res.partner'].create({
            'name': 'FSM customer', 'street': 'Block 5, Street 366',
            'city': 'Hawalli'})
        cls.technician = cls.env['res.users'].create({
            'name': 'Technician', 'login': 'fsm.tech.test',
            'group_ids': [Command.set([cls.env.ref('base.group_user').id])]})
        cls.product = cls.env['product.product'].create({
            'name': 'Sealant cartridge', 'type': 'consu',
            'standard_price': 3.5})
        cls.equipment = cls.env['maintenance.equipment'].create(
            {'name': 'Curtain wall unit A'})

    def _visit(self, **kw):
        values = {
            'name': 'Install curtain wall',
            'project_id': self.project.id,
            'partner_id': self.customer.id,
            'fsm_site_partner_id': self.customer.id,
            'fsm_type': 'installation',
            'fsm_scheduled_start': fields.Datetime.now(),
            'user_ids': [Command.set(self.technician.ids)],
        }
        values.update(kw)
        return self.env['project.task'].create(values)

    def _answer_all(self, task):
        for line in task.fsm_worksheet_line_ids:
            if line.answer_type == 'check':
                line.answer_check = 'pass'
            elif line.answer_type == 'text':
                line.answer_text = 'done'
            else:
                line.answer_measure = 1.0

    def _sign(self, task):
        task.write({'fsm_signature': SIGNATURE, 'fsm_signed_by': 'Customer rep'})
        task.action_sign()

    def _walk_to_done(self, task, material=None):
        task.action_schedule()
        task.action_dispatch()
        task.action_start()
        if material is not None:
            task.fsm_material_ids = [Command.create(material)]
        self._answer_all(task)
        self._sign(task)
        task.action_complete()
        return task

    # ------------------------------------------------------------------
    def test_a_completed_visit_is_not_cancelled(self):
        """Measured on the aluminium database before this was fixed.

        A completed, signed visit whose material cost was charged to the
        project was cancelled by one call. The charge stayed on the
        project, the customer's signature stayed on the visit, and nothing
        was written to the chatter. The form already hid the button, so the
        rule was on the screen and nowhere else - and everything that is
        not the screen went through it.
        """
        task = self._walk_to_done(self._visit(), material={
            'product_id': self.product.id, 'quantity': 2.0,
            'unit_cost': 4.0})
        posted = task.fsm_material_ids.filtered('analytic_line_id')
        self.assertTrue(posted, "completion charged the project")
        charged = sum(posted.mapped('analytic_line_id.amount'))

        blockers = task._fsm_cancel_blockers()
        self.assertTrue(blockers)
        with self.assertRaises(UserError):
            task.action_cancel()
        self.assertEqual(task.fsm_state, 'done')
        self.assertEqual(sum(posted.mapped('analytic_line_id.amount')),
                         charged, "and the charge is untouched")

    def test_a_visit_in_progress_is_cancelled_and_recorded(self):
        task = self._visit()
        task.action_schedule()
        task.action_dispatch()
        task.action_start()
        self.assertFalse(task._fsm_cancel_blockers())
        task.action_cancel()
        self.assertEqual(task.fsm_state, 'cancel')
        self.assertTrue(
            any('أُلغيت' in (m.body or '') for m in task.message_ids),
            "the cancellation is on the record")

    # ------------------------------------------------------------------
    def test_a_task_in_a_field_service_project_is_a_visit(self):
        task = self._visit()
        self.assertTrue(task.is_fsm)
        self.assertEqual(task.fsm_state, 'draft')

    def test_scheduling_copies_the_worksheet_from_the_project(self):
        task = self._visit()
        self.assertFalse(task.fsm_worksheet_line_ids)
        task.action_schedule()
        self.assertEqual(task.fsm_state, 'scheduled')
        self.assertEqual(len(task.fsm_worksheet_line_ids),
                         len(self.template.line_ids))
        self.assertFalse(task.fsm_worksheet_done)

    def test_a_visit_without_a_scheduled_start_cannot_be_scheduled(self):
        task = self._visit(fsm_scheduled_start=False)
        with self.assertRaises(UserError):
            task.action_schedule()

    def test_dispatch_needs_a_technician_and_is_stamped(self):
        unassigned = self._visit(user_ids=[Command.clear()])
        unassigned.action_schedule()
        with self.assertRaises(UserError):
            unassigned.action_dispatch()

        task = self._visit()
        task.action_schedule()
        task.action_dispatch()
        self.assertEqual(task.fsm_state, 'dispatched')
        self.assertEqual(task.fsm_dispatched_uid, self.env.user)
        self.assertTrue(task.fsm_dispatched_on)

    def test_the_lifecycle_runs_in_order(self):
        task = self._visit()
        with self.assertRaises(UserError):
            task.action_start()          # not dispatched yet
        task.action_schedule()
        task.action_dispatch()
        task.action_start()
        self.assertEqual(task.fsm_state, 'progress')
        self.assertTrue(task.fsm_started_on)

    # ------------------------------------------------------------------
    def test_a_visit_cannot_be_completed_with_checks_outstanding(self):
        task = self._visit()
        task.action_schedule()
        task.action_dispatch()
        task.action_start()
        self._sign(task)
        with self.assertRaises(UserError):
            task.action_complete()

    def test_a_visit_cannot_be_completed_unsigned(self):
        task = self._visit()
        task.action_schedule()
        task.action_dispatch()
        task.action_start()
        self._answer_all(task)
        self.assertTrue(task.fsm_worksheet_done)
        with self.assertRaises(UserError):
            task.action_complete()

    def test_a_complete_signed_visit_closes_and_records_time(self):
        task = self._visit()
        task.action_schedule()
        task.action_dispatch()
        task.action_start()
        self._answer_all(task)
        self._sign(task)
        task.action_complete()
        self.assertEqual(task.fsm_state, 'done')
        self.assertTrue(task.fsm_ended_on)
        self.assertGreaterEqual(task.fsm_time_on_site, 0.0)
        self.assertTrue(task.fsm_signed_on)

    def test_signature_needs_a_name(self):
        task = self._visit()
        task.fsm_signature = SIGNATURE
        with self.assertRaises(UserError):
            task.action_sign()

    # ------------------------------------------------------------------
    def test_materials_used_reach_the_project_cost(self):
        task = self._visit()
        task.action_schedule()
        task.action_dispatch()
        task.action_start()
        task.fsm_material_ids = [Command.create({
            'product_id': self.product.id, 'quantity': 6.0, 'unit_cost': 3.5})]
        self.assertAlmostEqual(task.fsm_material_cost, 21.0, places=2)
        self._answer_all(task)
        self._sign(task)
        task.action_complete()

        line = task.fsm_material_ids.analytic_line_id
        self.assertTrue(line, "Material used on site must reach the project.")
        self.assertAlmostEqual(-line.amount, 21.0, places=2)
        self.assertEqual(line.account_id, self.analytic)

    def test_material_cost_is_posted_once(self):
        task = self._visit()
        task.action_schedule()
        task.action_dispatch()
        task.action_start()
        task.fsm_material_ids = [Command.create({
            'product_id': self.product.id, 'quantity': 2.0, 'unit_cost': 3.5})]
        self._answer_all(task)
        self._sign(task)
        task.action_complete()
        first = task.fsm_material_ids.analytic_line_id
        task.fsm_material_ids._post_cost()          # run again
        self.assertEqual(task.fsm_material_ids.analytic_line_id, first,
                         "A completed visit must not re-post its materials.")
        self.assertEqual(self.env['account.analytic.line'].search_count(
            [('account_id', '=', self.analytic.id)]), 1)

    def test_material_quantity_must_be_positive(self):
        task = self._visit()
        with self.assertRaises(ValidationError):
            task.fsm_material_ids = [Command.create({
                'product_id': self.product.id, 'quantity': 0.0})]

    # ------------------------------------------------------------------
    def test_a_visit_can_raise_a_maintenance_request(self):
        task = self._visit(fsm_equipment_id=self.equipment.id,
                           description='Seal failed along the north edge.')
        action = task.action_raise_maintenance_request()
        request = self.env['maintenance.request'].browse(action['res_id'])
        self.assertEqual(request.equipment_id, self.equipment)
        self.assertEqual(request.maintenance_type, 'corrective')

    def test_maintenance_request_needs_equipment(self):
        task = self._visit()
        with self.assertRaises(UserError):
            task.action_raise_maintenance_request()

    def test_route_link_is_built_from_the_site_address(self):
        task = self._visit()
        self.assertIn('google.com/maps', task.fsm_map_url)
        self.assertIn('Hawalli', task.fsm_map_url)

    def test_route_link_absent_without_an_address(self):
        blank = self.env['res.partner'].create({'name': 'No address'})
        task = self._visit(fsm_site_partner_id=blank.id, partner_id=blank.id)
        self.assertFalse(task.fsm_map_url)
        with self.assertRaises(UserError):
            task.action_open_route()

    # ------------------------------------------------------------------
    def test_a_confirmed_order_can_raise_a_visit(self):
        product = self.env['product.product'].create(
            {'name': 'Curtain wall supply and install', 'type': 'service',
             'list_price': 5000.0})
        order = self.env['sale.order'].create({
            'partner_id': self.customer.id,
            'order_line': [Command.create({'product_id': product.id,
                                           'product_uom_qty': 1})]})
        with self.assertRaises(UserError):
            order.action_create_service_visit()      # not confirmed yet
        order.action_confirm()
        action = order.action_create_service_visit()
        task = self.env['project.task'].browse(action['res_id'])
        self.assertTrue(task.is_fsm)
        self.assertEqual(task.partner_id, self.customer)
        order.invalidate_recordset()
        self.assertEqual(order.fsm_task_count, 1)

    def test_the_form_says_what_complete_will_refuse(self):
        """The banner and the refusal read one list, so they agree.

        The filter for outstanding checks existed twice - in the compute and
        inside the error - and two copies of a rule are two answers. The
        test walks the visit and asserts the screen's list empties exactly
        as the refusal lifts.
        """
        task = self._visit()
        task.action_schedule()
        task.action_dispatch()
        task.action_start()

        blockers = task._fsm_completion_blockers()
        self.assertEqual(len(blockers), 2,
                         "the form does not name both things that refuse it")
        self.assertTrue(task.fsm_completion_blockers,
                        "the banner is empty while the visit cannot close")
        self.assertGreater(task.fsm_outstanding_count, 0)
        with self.assertRaises(UserError):
            task.action_complete()

        self._answer_all(task)
        task.invalidate_recordset()
        self.assertEqual(task.fsm_outstanding_count, 0)
        self.assertEqual(len(task._fsm_completion_blockers()), 1,
                         "only the signature should be left")
        with self.assertRaises(UserError):
            task.action_complete()

        self._sign(task)
        task.invalidate_recordset()
        self.assertFalse(task._fsm_completion_blockers())
        self.assertFalse(task.fsm_completion_blockers,
                         "the banner still shows on a visit that can close")
        task.action_complete()
        self.assertEqual(task.fsm_state, 'done')
