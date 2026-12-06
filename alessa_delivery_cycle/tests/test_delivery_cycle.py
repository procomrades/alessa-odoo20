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
        cls.cycle = cls.env['construction.cycle'].create({
            'name': 'Test villa cycle',
            'stage_ids': [
                Command.create({'sequence': 10, 'name': 'Design',
                                'checklist': 'Approve drawings\nObtain permit'}),
                Command.create({'sequence': 20, 'name': 'Foundations',
                                'checklist': 'Excavate\nPour footings',
                                'is_payment_stage': True, 'payment_percent': 20.0}),
                Command.create({'sequence': 30, 'name': 'Structure',
                                'checklist': 'Columns\nSlabs',
                                'is_payment_stage': True, 'payment_percent': 30.0}),
                Command.create({'sequence': 40, 'name': 'Blockwork',
                                'checklist': 'Blocks\nPlaster',
                                'is_payment_stage': True, 'payment_percent': 20.0}),
                Command.create({'sequence': 50, 'name': 'Services',
                                'checklist': 'Electrical\nPlumbing',
                                'is_payment_stage': True, 'payment_percent': 15.0}),
                Command.create({'sequence': 60, 'name': 'Finishes',
                                'checklist': 'Paint\nHandover',
                                'is_payment_stage': True, 'payment_percent': 15.0}),
            ],
        })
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
        self.assertTrue(order.delivery_plan_written,
                        "the flag is what closes the gate")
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

    def test_a_cycle_totals_one_hundred(self):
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
        # certificate_id belongs to the billing bridge, which a company that
        # only plans this way does not install; asserting it here would fail
        # on exactly the database the split exists to serve

    def test_a_stage_cannot_be_marked_twice(self):
        order = self._order()
        task = self._tasks(order).filtered('is_payment_stage')[0]
        task.with_user(self.manager).action_stage_reached()
        with self.assertRaises(UserError):
            task.with_user(self.manager).action_stage_reached()


    # --- the chain starts at the opportunity ------------------------------
    def _lead(self, cycle=None):
        return self.env['crm.lead'].create({
            'name': 'Villa opportunity', 'type': 'opportunity',
            'partner_id': self.partner.id,
            'cycle_id': (cycle or self.cycle).id,
        })

    def test_the_opportunity_hands_its_cycle_to_the_quotation(self):
        """The button on the opportunity carries the cycle in its context."""
        lead = self._lead()
        context = lead.action_new_quotation()['context']
        self.assertEqual(context.get('default_cycle_id'), self.cycle.id)

    def test_a_quotation_made_from_the_opportunity_inherits_the_cycle(self):
        lead = self._lead()
        context = lead.action_new_quotation()['context']
        order = self.env['sale.order'].with_context(**context).create({
            'order_line': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 1,
                'price_unit': 90000.0})]})
        self.assertEqual(order.cycle_id, self.cycle)
        self.assertEqual(order.opportunity_id, lead)

    def test_a_quotation_linked_to_an_opportunity_any_other_way_inherits_it(self):
        """Not every quotation is made with the button."""
        lead = self._lead()
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'opportunity_id': lead.id,
            'order_line': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 1,
                'price_unit': 90000.0})]})
        self.assertEqual(order.cycle_id, self.cycle,
                         "the cycle must come down from the opportunity")

    def test_a_cycle_set_on_the_quotation_is_not_overwritten(self):
        other = self.env['construction.cycle'].create({
            'name': 'Other cycle', 'stage_ids': [Command.create({'name': 'One'})]})
        lead = self._lead()
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'opportunity_id': lead.id,
            'cycle_id': other.id,
            'order_line': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 1,
                'price_unit': 90000.0})]})
        self.assertEqual(order.cycle_id, other)

    def test_the_whole_chain_from_opportunity_to_plan(self):
        lead = self._lead()
        context = lead.action_new_quotation()['context']
        order = self.env['sale.order'].with_context(**context).create({
            'order_line': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 1,
                'price_unit': 150000.0})]})
        order.action_confirm()
        tasks = self._tasks(order)
        self.assertEqual(len(tasks), len(self.cycle.stage_ids))
        self.assertEqual(len(order.project_id.type_ids), len(self.cycle.stage_ids))
        self.assertEqual(order.opportunity_id, lead)

    # --- quotation revisions ------------------------------------------------
    def _priced(self, qty=400.0, rate=50.0, code='A1'):
        return self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [Command.create({
                'product_id': self.product.id, 'boq_code': code,
                'name': 'Excavation', 'product_uom_qty': qty,
                'price_unit': rate})],
        })

    def test_a_revision_leaves_the_previous_one_as_it_was_quoted(self):
        first = self._priced()
        quoted = first.amount_untaxed
        second = self.env['sale.order'].browse(
            first.action_new_revision()['res_id'])
        second.order_line.product_uom_qty = 450.0
        self.assertEqual(first.amount_untaxed, quoted,
                         "the figures the customer was shown must not move")
        self.assertEqual(second.previous_revision_id, first)
        self.assertEqual(second.revision_number, 1)

    def test_the_replaced_revision_cannot_also_be_accepted(self):
        first = self._priced()
        self.env['sale.order'].browse(first.action_new_revision()['res_id'])
        self.assertEqual(first.state, 'cancel')

    def test_a_revision_after_acceptance_is_refused(self):
        order = self._priced()
        order.action_confirm()
        with self.assertRaises(UserError):
            order.action_new_revision()

    def test_internal_approval_is_not_customer_acceptance(self):
        order = self._priced()
        order.action_internal_approval()
        self.assertEqual(order.internal_approval_uid, self.env.user)
        self.assertNotEqual(order.state, 'sale',
                            "the company approving a price is not the "
                            "customer accepting it")

    def test_the_whole_chain_is_reachable_from_any_revision(self):
        first = self._priced()
        second = self.env['sale.order'].browse(
            first.action_new_revision()['res_id'])
        third = self.env['sale.order'].browse(
            second.action_new_revision()['res_id'])
        for order in (first, second, third):
            self.assertEqual(len(order._revision_chain()), 3)

    # --- the rate is agreed, not re-read -----------------------------------
    def test_changing_a_measured_quantity_keeps_the_agreed_rate(self):
        """Re-pricing a bill of quantities item on a quantity change is a
        money defect: 400 at 50 became 450 at the product's list price."""
        order = self._priced(qty=400.0, rate=50.0)
        self.assertEqual(order.amount_untaxed, 20000.0)
        order.order_line.product_uom_qty = 450.0
        self.assertEqual(order.amount_untaxed, 22500.0)

    def test_an_ordinary_line_still_behaves_as_odoo_does(self):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_uom_qty': 1.0, 'price_unit': 50.0})],
        })
        order.order_line.product_uom_qty = 2.0
        self.assertNotEqual(order.amount_untaxed, 100.0,
                            "a line with no item reference is Odoo's to price")
