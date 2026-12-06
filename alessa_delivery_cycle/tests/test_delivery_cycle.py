"""Confirming the order writes the plan, and payment stages gate the billing.

The concept is borrowed from a production MEP delivery cycle: the plan is
written by the system, not by hand, so two jobs of the same kind cannot be
planned differently; and reaching a payment stage is what bills the customer,
so marking one is a project manager's to mark.
"""

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDeliveryCycle(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cycle = cls.env.ref('alessa_delivery_cycle.cycle_villa')
        cls.partner = cls.env['res.partner'].create({'name': 'Cycle customer'})
        cls.product = cls.env['product.product'].create({
            'name': 'Villa works', 'type': 'service',
            'service_tracking': 'project_only', 'list_price': 100000.0,
        })
        cls.manager = cls.env['res.users'].create({
            'name': 'PM', 'login': 'cycle.pm.test',
            'group_ids': [Command.set([
                cls.env.ref('project.group_project_manager').id,
                cls.env.ref('base.group_user').id])],
        })
        cls.worker = cls.env['res.users'].create({
            'name': 'Site engineer', 'login': 'cycle.site.test',
            'group_ids': [Command.set([
                cls.env.ref('project.group_project_user').id,
                cls.env.ref('base.group_user').id])],
        })

    def _order(self, price=100000.0, cycle=None):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'cycle_id': (cycle or self.cycle).id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_uom_qty': 1, 'price_unit': price})],
        })
        order.action_confirm()
        return order

    def _tasks(self, order):
        return self.env['project.task'].search(
            [('project_id', '=', order.project_id.id)], order='id')

    # --- the plan writes itself -------------------------------------------
    def test_confirming_writes_the_whole_plan(self):
        order = self._order()
        tasks = self._tasks(order)
        self.assertEqual(len(tasks), len(self.cycle.stage_ids))
        self.assertEqual(len(order.project_id.type_ids), len(self.cycle.stage_ids),
                         "the cycle owns the board")
        for task, stage in zip(tasks, self.cycle.stage_ids):
            self.assertEqual(task.name, stage.name)
            self.assertEqual(task.cycle_stage_id, stage)

    def test_each_task_carries_its_checklist(self):
        """The site reads the works where the work is recorded."""
        order = self._order()
        for task in self._tasks(order):
            if task.cycle_stage_id.checklist:
                for line in task.cycle_stage_id.checklist.splitlines():
                    self.assertIn(line, task.description or '')

    def test_the_contract_is_written_and_opened(self):
        order = self._order(price=250000.0)
        contract = order.construction_contract_id
        self.assertTrue(contract)
        self.assertEqual(contract.state, 'open')
        self.assertEqual(contract.contract_value, 250000.0)
        self.assertEqual(contract.sale_order_id, order)
        self.assertEqual(contract.project_id, order.project_id)

    def test_a_cycle_with_no_stages_is_refused(self):
        empty = self.env['construction.cycle'].create({'name': 'Empty'})
        with self.assertRaises(UserError):
            self._order(cycle=empty)

    def test_the_plan_is_written_once(self):
        """Odoo refuses a second confirmation, and the contract closes the gate.

        Re-planning would double every task and raise a second contract
        against the same project, so the guard is what stops it if anything
        ever calls confirm again.
        """
        order = self._order()
        before = len(self._tasks(order))
        self.assertTrue(order.construction_contract_id,
                        "the contract is what closes the gate")
        with self.assertRaises(UserError):
            order.action_confirm()
        self.assertEqual(len(self._tasks(order)), before)

    # --- the cycle's own arithmetic ---------------------------------------
    def test_payment_stages_must_total_one_hundred(self):
        with self.assertRaises(ValidationError):
            self.env['construction.cycle'].create({
                'name': 'Short', 'stage_ids': [
                    Command.create({'name': 'A', 'is_payment_stage': True,
                                    'payment_percent': 40.0}),
                    Command.create({'name': 'B', 'is_payment_stage': True,
                                    'payment_percent': 40.0})]})

    def test_a_payment_stage_needs_a_percentage(self):
        with self.assertRaises(ValidationError):
            self.env['construction.cycle'].create({
                'name': 'No pct', 'stage_ids': [Command.create(
                    {'name': 'A', 'is_payment_stage': True})]})

    def test_the_seeded_villa_cycle_totals_one_hundred(self):
        self.assertEqual(self.cycle.payment_percent_total, 100.0)

    # --- payment stages gate the billing -----------------------------------
    def test_only_a_manager_may_mark_a_payment_stage(self):
        order = self._order()
        payment_task = self._tasks(order).filtered('is_payment_stage')[0]
        with self.assertRaises(UserError):
            payment_task.with_user(self.worker).action_stage_reached()
        self.assertFalse(payment_task.stage_reached)

    def test_a_stage_that_bills_nothing_is_anyones_to_mark(self):
        order = self._order()
        plain = self._tasks(order).filtered(lambda t: not t.is_payment_stage)[0]
        plain.with_user(self.worker).action_stage_reached()
        self.assertTrue(plain.stage_reached)
        self.assertFalse(plain.certificate_id)

    def test_reaching_a_payment_stage_raises_a_draft_certificate(self):
        order = self._order(price=120000.0)
        task = self._tasks(order).filtered('is_payment_stage')[0]
        task.with_user(self.manager).action_stage_reached()
        cert = task.certificate_id
        self.assertTrue(cert)
        self.assertEqual(cert.state, 'draft', "the surveyor still measures it")
        self.assertAlmostEqual(
            cert.cumulative_amount, 120000.0 * task.payment_percent / 100.0, 2)

    def test_certificates_are_cumulative_across_stages(self):
        order = self._order(price=120000.0)
        stages = self._tasks(order).filtered('is_payment_stage')
        first, second = stages[0], stages[1]
        first.with_user(self.manager).action_stage_reached()
        second.with_user(self.manager).action_stage_reached()
        expected = 120000.0 * (first.payment_percent + second.payment_percent) / 100.0
        self.assertAlmostEqual(second.certificate_id.cumulative_amount, expected, 2)

    def test_a_stage_cannot_be_marked_twice(self):
        order = self._order()
        task = self._tasks(order).filtered('is_payment_stage')[0]
        task.with_user(self.manager).action_stage_reached()
        with self.assertRaises(UserError):
            task.with_user(self.manager).action_stage_reached()

    def test_marking_every_payment_stage_certifies_the_whole_contract(self):
        order = self._order(price=120000.0)
        stages = self._tasks(order).filtered('is_payment_stage')
        for task in stages:
            task.with_user(self.manager).action_stage_reached()
        self.assertAlmostEqual(stages[-1].certificate_id.cumulative_amount,
                               120000.0, 2)
