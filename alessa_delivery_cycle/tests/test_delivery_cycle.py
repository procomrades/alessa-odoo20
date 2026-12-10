"""Confirming the order writes the plan, and payment stages gate the billing.

The concept is borrowed from a production MEP delivery cycle: the plan is
written by the system, not by hand, so two jobs of the same kind cannot be
planned differently; and reaching a payment stage is what bills the customer,
so marking one is a project manager's to mark.
"""

import base64

from odoo import Command
from odoo.tools import BinaryBytes
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


ONE_PIXEL_PNG = (
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGP6zwAAAgUBAK'
    '4nQswAAAAASUVORK5CYII='
)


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
        cls.plain_product = cls.env['product.product'].create({
            'name': 'Plain works', 'type': 'service', 'list_price': 100.0})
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
        self._accept(order)
        order.action_confirm()
        return order

    def _accept(self, order, reference='LOA/TEST'):
        """Record the customer's acceptance.

        A contract is opened only against evidence the customer accepted, so
        a test that wants the plan written records that evidence the way the
        salesperson does.
        """
        order.write({'acceptance_mode': 'document',
                     'acceptance_reference': reference})
        order.action_record_acceptance()
        return order

    def _tasks(self, order):
        """The tasks the delivery plan wrote, not every task on the project.

        The Construction app adds tasks of its own to a project it links,
        and counting those read twelve where the cycle has six stages.
        """
        tasks = self.env['project.task'].search(
            [('project_id', '=', order.project_id.id),
             ('cycle_stage_id', '!=', False)], order='id')
        # the Construction bridge gives each work order a task of its own
        # and makes it the phase's parent. That is the phase, not a piece
        # of work the plan wrote, so it is not counted here.
        if 'job.order' in self.env:
            phases = self.env['job.order'].sudo().search(
                [('task_id', 'in', tasks.ids)]).mapped('task_id')
            tasks -= phases
        return tasks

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
        context = lead.with_context(
            skip_cycle_chooser=True).action_new_quotation()['context']
        self.assertEqual(context.get('default_cycle_id'), self.cycle.id)

    def test_a_quotation_made_from_the_opportunity_inherits_the_cycle(self):
        lead = self._lead()
        context = lead.with_context(
            skip_cycle_chooser=True).action_new_quotation()['context']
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
        context = lead.with_context(
            skip_cycle_chooser=True).action_new_quotation()['context']
        order = self.env['sale.order'].with_context(**context).create({
            'order_line': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 1,
                'price_unit': 150000.0})]})
        self._accept(order)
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
        self._accept(order, 'LOA/REV')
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

    def test_changing_the_product_re_prices_the_item(self):
        """The hold is against a quantity change, and only that.

        Holding the rate against everything left a stale 50.00 on a line
        whose product had been changed to one listed at 1.00.
        """
        order = self._priced(qty=1.0, rate=50.0)
        other = self.env['product.product'].create({
            'name': 'Blockwork', 'type': 'service', 'list_price': 1.0})
        order.order_line.product_id = other
        self.assertEqual(order.order_line.price_unit, 1.0,
                         "a different product is a different rate")

    def test_an_item_reference_cannot_be_added_to_dodge_re_pricing(self):
        """Adding boq_code in the same write as the product still re-prices."""
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_uom_qty': 1.0, 'price_unit': 50.0})],
        })
        other = self.env['product.product'].create({
            'name': 'Steel fixing', 'type': 'service', 'list_price': 2.0})
        order.order_line.write({'product_id': other.id, 'boq_code': 'A9'})
        self.assertEqual(order.order_line.price_unit, 2.0)

    # --- the customer accepting, and the company confirming -----------------
    def test_confirming_is_not_the_customer_accepting(self):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_uom_qty': 1, 'price_unit': 1000.0})],
        })
        order.action_confirm()
        self.assertEqual(order.state, 'sale')
        self.assertFalse(order.is_customer_accepted,
                         "a colleague pressing Confirm is not evidence the "
                         "customer accepted")

    def test_recorded_acceptance_needs_how_and_a_reference(self):
        order = self._priced()
        with self.assertRaises(UserError):
            order.action_record_acceptance()
        order.acceptance_mode = 'document'
        with self.assertRaises(UserError):
            order.action_record_acceptance()
        order.acceptance_reference = 'LOA 2026/114'
        order.action_record_acceptance()
        self.assertTrue(order.is_customer_accepted)
        self.assertEqual(order.acceptance_uid, self.env.user)
        self.assertTrue(order.acceptance_date)

    def test_a_signature_is_acceptance_on_its_own(self):
        order = self._priced()
        # the signature is an image field, so it takes an image
        order.signature = BinaryBytes(base64.b64decode(ONE_PIXEL_PNG))
        self.assertTrue(order.is_customer_accepted)

    def test_typed_evidence_is_not_acceptance_until_recorded(self):
        order = self._priced()
        order.acceptance_mode = 'document'
        order.acceptance_reference = 'LOA 2026/115'
        self.assertFalse(order.is_customer_accepted,
                         "filling the boxes is not the same as a named person "
                         "standing behind them")

    def test_recorded_acceptance_is_not_edited_afterwards(self):
        order = self._priced()
        order.write({'acceptance_mode': 'document',
                     'acceptance_reference': 'LOA 2026/116'})
        order.action_record_acceptance()
        with self.assertRaises(UserError):
            order.acceptance_reference = 'LOA 2026/999'

    def test_only_one_revision_of_a_chain_is_accepted(self):
        first = self._priced()
        second = self.env['sale.order'].browse(
            first.action_new_revision()['res_id'])
        second.write({'acceptance_mode': 'document',
                      'acceptance_reference': 'LOA 2026/117'})
        second.action_record_acceptance()
        first.write({'acceptance_mode': 'document',
                     'acceptance_reference': 'LOA 2026/118'})
        with self.assertRaises(UserError):
            first.action_record_acceptance()

    # --- a revision does not cancel work already under way -----------------
    def test_an_accepted_quotation_is_not_replaced_by_a_revision(self):
        order = self._priced()
        order.write({'acceptance_mode': 'document',
                     'acceptance_reference': 'LOA 2026/119'})
        order.action_record_acceptance()
        with self.assertRaises(UserError):
            order.action_new_revision()
        self.assertNotEqual(order.state, 'cancel',
                            "revising must not cancel what the customer "
                            "already accepted")


    # --- the board carries the work, not the column headings -------------
    def test_the_board_carries_the_items_not_the_stage_names(self):
        """Six columns each holding one card named after the column tells a
        site engineer nothing it did not already say in the heading."""
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [
                Command.create({'display_type': 'line_section',
                                'name': 'Design phase'}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'A1', 'name': 'Drawings',
                                'product_uom_qty': 2.0, 'price_unit': 100.0}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'A2', 'name': 'Permit',
                                'product_uom_qty': 1.0, 'price_unit': 50.0}),
                Command.create({'display_type': 'line_section',
                                'name': 'Foundations phase'}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'B1', 'name': 'Excavation',
                                'product_uom_qty': 30.0, 'price_unit': 10.0}),
            ],
        })
        self._accept(order, 'LOA/BOARD')
        order.action_confirm()
        tasks = self._tasks(order)
        names = tasks.mapped('name')
        self.assertIn('A1 — Drawings', names)
        self.assertIn('B1 — Excavation', names)
        self.assertNotIn('Design', ' '.join(
            t.name for t in tasks if t.name.startswith('A')),
            "a task is the work, not the heading above it")
        design = tasks.filtered(lambda t: t.name.startswith(('A1', 'A2')))
        self.assertEqual(len(design), 2)
        self.assertEqual(len(set(design.mapped('stage_id'))), 1,
                         "both items sit in the column their section opened")
        self.assertEqual(design[0].stage_id.name, self.cycle.stage_ids[0].name)

    def test_an_item_task_carries_its_quantity(self):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [
                Command.create({'display_type': 'line_section',
                                'name': 'Design phase'}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'A1', 'name': 'Blockwork',
                                'product_uom_qty': 1250.0,
                                'price_unit': 4.0})],
        })
        self._accept(order, 'LOA/QTY')
        order.action_confirm()
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        self.assertIn('1,250.00', task.description)
        self.assertEqual(task.sale_line_id.boq_code, 'A1',
                         "the card points back at the line it was priced on")

    def test_a_flat_order_plans_by_stage_as_it_always_did(self):
        """A kitchen fit-out is one line and six stages. Spreading that one
        line across six columns would say less, not more."""
        order = self._order()
        tasks = self._tasks(order)
        self.assertEqual(len(tasks), len(self.cycle.stage_ids))
        self.assertEqual(sorted(tasks.mapped('name')),
                         sorted(self.cycle.stage_ids.mapped('name')))

    def test_extra_sections_fall_into_the_last_stage(self):
        """More sections than stages must not lose work off the end."""
        lines = []
        for i in range(len(self.cycle.stage_ids) + 2):
            lines.append(Command.create({'display_type': 'line_section',
                                         'name': f'Phase {i}'}))
            lines.append(Command.create({
                'product_id': self.product.id, 'boq_code': f'X{i}',
                'name': f'Work {i}', 'product_uom_qty': 1.0,
                'price_unit': 10.0}))
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': lines})
        self._accept(order, 'LOA/EXTRA')
        order.action_confirm()
        tasks = self._tasks(order)
        self.assertEqual(len(tasks), len(self.cycle.stage_ids) + 2,
                         "every item became a task, none was dropped")
        last = self.cycle.stage_ids[-1].name
        tail = tasks.filtered(lambda t: t.stage_id.name == last)
        self.assertEqual(len(tail), 3, "the overflow lands in the last column")


    # --- the checks, borrowed from the production MEP cycle ---------------
    def _sectioned(self, reference='LOA/CHK'):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [
                Command.create({'display_type': 'line_section',
                                'name': 'Design phase'}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'A1', 'name': 'Drawings',
                                'product_uom_qty': 400.0,
                                'price_unit': 10.0})],
        })
        self._accept(order, reference)
        order.action_confirm()
        return order

    def test_the_checklist_becomes_lines_somebody_ticks(self):
        """Text in a description is a note, not a record: nobody can tell
        which of five checks were made, by whom, or on what evidence."""
        order = self._sectioned()
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        stage = self.cycle.stage_ids[0]
        expected = [c.strip() for c in stage.checklist.splitlines() if c.strip()]
        self.assertEqual(task.check_ids.mapped('name'), expected)
        self.assertEqual(task.check_open, len(expected))
        self.assertEqual(task.check_done, 0)

    def test_ticking_records_who_and_when(self):
        order = self._sectioned('LOA/TICK')
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        check = task.check_ids[0]
        check.action_tick()
        self.assertTrue(check.is_done)
        self.assertEqual(check.done_uid, self.env.user)
        self.assertTrue(check.done_on)
        check.is_done = False
        self.assertFalse(check.done_uid, "unticking clears the claim too")

    def _site(self):
        """A real user: the gate is deliberately skipped for the superuser,
        which is who a TransactionCase runs as, so testing as self.env.user
        would have tested nothing."""
        existing = self.env['res.users'].search(
            [('login', '=', 'cycle.site')], limit=1)
        return existing or self.env['res.users'].create({
            'name': 'Site Engineer', 'login': 'cycle.site',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref('project.group_project_manager').id])]})

    def test_a_task_will_not_close_with_blank_checks(self):
        order = self._sectioned('LOA/GATE')
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        site = self._site()
        with self.assertRaises(UserError):
            task.with_user(site).state = '1_done'
        task.check_ids.action_tick()
        task.with_user(site).state = '1_done'
        task.invalidate_recordset()
        self.assertEqual(task.state, '1_done')

    def test_the_superuser_is_deliberately_not_gated(self):
        """A migration or a seed script is not a supervisor claiming the
        work was inspected, and blocking it would block the fix."""
        order = self._sectioned('LOA/SU')
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        task.sudo().state = '1_done'
        self.assertEqual(task.state, '1_done')

    def test_the_gate_sees_a_form_save_too(self):
        """A form save sends state and column in ONE write, so reading the
        column alone let a task close with its checks unticked."""
        order = self._sectioned('LOA/FORM')
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        done_stage = self.env['project.task.type'].create({
            'name': 'Closed', 'fold': True,
            'project_ids': [Command.link(task.project_id.id)]})
        with self.assertRaises(UserError):
            task.with_user(self._site()).write({
                'state': '1_done', 'stage_id': done_stage.id})

    def test_cancelling_is_not_claiming_it_was_inspected(self):
        order = self._sectioned('LOA/CANCEL')
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        task.with_user(self._site()).state = '1_canceled'
        task.invalidate_recordset()
        self.assertEqual(task.state, '1_canceled')

    # --- the quantity built, recorded once ---------------------------------
    def test_the_task_carries_the_agreed_quantity(self):
        order = self._sectioned('LOA/QTY2')
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        self.assertEqual(task.qty_agreed, 400.0)
        self.assertEqual(task.qty_executed, 0.0)
        task.qty_executed = 150.0
        self.assertEqual(task.qty_remaining, 250.0)
        self.assertEqual(task.progress_percent, 37.5)

    def test_more_built_than_agreed_is_a_variation(self):
        order = self._sectioned('LOA/OVER')
        task = self._tasks(order).filtered(lambda t: t.name.startswith('A1'))
        with self.assertRaises(UserError):
            task.qty_executed = 401.0


    # --- the cycle a new job starts with ----------------------------------
    def test_a_new_opportunity_starts_with_the_default_cycle(self):
        """Picking it by hand on every job is a step that only ever gets
        forgotten, and a forgotten cycle means a confirmed order that plans
        nothing."""
        self.cycle.action_make_default()
        lead = self.env['crm.lead'].new({'name': 'probe',
                                         'type': 'opportunity'})
        self.assertEqual(lead.cycle_id, self.cycle)
        # and the quotation raised from it inherits that one
        context = lead.with_user(self.env.user)._prepare_opportunity_quotation_context() \
            if hasattr(lead, '_prepare_opportunity_quotation_context') else {}
        self.assertEqual(context.get('default_cycle_id'), self.cycle.id)

    def test_an_ordinary_quotation_plans_nothing_by_itself(self):
        """Defaulting the cycle on every quotation planned a delivery cycle
        for an ordinary sale, and a contract with it."""
        self.cycle.action_make_default()
        order = self.env['sale.order'].new({'partner_id': self.partner.id})
        self.assertFalse(order.cycle_id)

    def test_only_one_cycle_is_the_default(self):
        self.cycle.action_make_default()
        other = self.env['construction.cycle'].create({
            'name': 'Second cycle',
            'stage_ids': [Command.create({
                'name': 'Only stage', 'is_payment_stage': True,
                'payment_percent': 100.0})]})
        other.action_make_default()
        self.cycle.invalidate_recordset()
        self.assertTrue(other.is_default)
        self.assertFalse(self.cycle.is_default,
                         "making one default stands the other one down")

    def test_no_default_leaves_the_field_empty(self):
        self.env['construction.cycle'].search(
            [('is_default', '=', True)]).is_default = False
        lead = self.env['crm.lead'].new({'name': 'probe',
                                         'type': 'opportunity'})
        self.assertFalse(lead.cycle_id,
                         "nothing is invented when nobody has chosen one")


    def test_a_quotation_from_an_opportunity_opens_with_its_schedule(self):
        """A quotation that opens empty is a quotation somebody retypes,
        and the whole point of the template is that nobody does."""
        template = self.env['sale.order.template'].create({
            'name': 'Villa schedule',
            'sale_order_template_line_ids': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 3.0})],
        })
        self.cycle.sale_order_template_id = template.id
        lead = self._lead()
        context = lead._prepare_opportunity_quotation_context()
        self.assertEqual(context.get('default_cycle_id'), self.cycle.id)
        self.assertEqual(context.get('default_sale_order_template_id'),
                         template.id)
        order = self.env['sale.order'].with_context(**context).create(
            {'partner_id': self.partner.id})
        order._onchange_sale_order_template_id()
        self.assertEqual(len(order.order_line), 1)
        self.assertEqual(order.order_line.product_uom_qty, 3.0)

    def test_choosing_a_cycle_by_hand_loads_its_schedule(self):
        template = self.env['sale.order.template'].create({
            'name': 'Villa schedule',
            'sale_order_template_line_ids': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 2.0})]})
        self.cycle.sale_order_template_id = template.id
        order = self.env['sale.order'].new({'partner_id': self.partner.id})
        order.cycle_id = self.cycle
        order._onchange_cycle_loads_its_template()
        self.assertEqual(order.sale_order_template_id, template)

    def test_a_priced_quotation_is_not_overwritten_by_a_cycle(self):
        """Loading a template over work somebody already priced would
        throw it away."""
        template = self.env['sale.order.template'].create({
            'name': 'Villa schedule',
            'sale_order_template_line_ids': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 9.0})]})
        self.cycle.sale_order_template_id = template.id
        order = self.env['sale.order'].new({
            'partner_id': self.partner.id,
            'order_line': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 1.0,
                'price_unit': 5.0})]})
        order.cycle_id = self.cycle
        order._onchange_cycle_loads_its_template()
        self.assertEqual(len(order.order_line), 1)
        self.assertEqual(order.order_line.price_unit, 5.0)


    # --- the cycle is asked for, not assumed --------------------------------
    def test_new_quotation_asks_which_kind_of_job(self):
        """The cycle sets the schedule to price, the board to build and the
        points the customer is billed on. A villa with a basement is not the
        same job as one without, so it is asked before the quotation exists
        rather than changed on a document somebody has started."""
        lead = self._lead()
        action = lead.action_new_quotation()
        self.assertEqual(action['res_model'], 'construction.cycle.chooser')

    def test_the_chooser_arrives_with_the_usual_answer_filled_in(self):
        self.cycle.action_make_default()
        lead = self._lead()
        action = lead.action_new_quotation()
        wizard = self.env['construction.cycle.chooser'].with_context(
            **action['context']).create({})
        self.assertEqual(wizard.cycle_id, self.cycle)
        self.assertEqual(wizard.stage_count, len(self.cycle.stage_ids))

    def test_choosing_carries_the_cycle_onto_the_quotation(self):
        template = self.env['sale.order.template'].create({
            'name': 'Villa schedule',
            'sale_order_template_line_ids': [Command.create({
                'product_id': self.product.id, 'product_uom_qty': 4.0})]})
        self.cycle.sale_order_template_id = template.id
        lead = self._lead()
        wizard = self.env['construction.cycle.chooser'].with_context(
            **lead.action_new_quotation()['context']).create({})
        self.assertEqual(wizard.item_count, 1)
        action = wizard.action_create_quotation()
        self.assertEqual(action['res_model'], 'sale.order')
        self.assertEqual(action['context']['default_cycle_id'], self.cycle.id)
        self.assertEqual(
            action['context']['default_sale_order_template_id'], template.id)
        self.assertEqual(lead.cycle_id, self.cycle,
                         "the choice belongs to the job, not to one "
                         "quotation of it")

    def test_a_cycle_with_no_stages_is_refused_by_the_chooser(self):
        empty = self.env['construction.cycle'].create({'name': 'Empty cycle'})
        lead = self._lead()
        wizard = self.env['construction.cycle.chooser'].with_context(
            **lead.action_new_quotation()['context']).create(
            {'cycle_id': empty.id})
        with self.assertRaises(UserError):
            wizard.action_create_quotation()


    def test_a_job_with_no_project_gets_one(self):
        """Refusing to confirm until somebody adds a line whose product
        happens to create a project put that burden on the estimator for no
        reason: the system knows the customer, the job and the cycle."""
        lead = self._lead()
        order = self.env['sale.order'].with_context(
            skip_cycle_chooser=True).with_context(
            **lead.with_context(
                skip_cycle_chooser=True).action_new_quotation()['context']
        ).create({
            'order_line': [Command.create({
                'name': 'Blockwork', 'boq_code': 'A1',
                'product_id': self.plain_product.id,
                'product_uom_qty': 10.0, 'price_unit': 100.0})]})
        self.assertFalse(order.project_id)
        self._accept(order, 'LOA/NOPROJ')
        order.action_confirm()
        order.invalidate_recordset()
        self.assertTrue(order.project_id, "a job needs a project to plan onto")
        self.assertEqual(order.project_id.name, lead.name,
                         "named after the job, not the order number")
        self.assertTrue(order.project_id.account_id,
                        "and it carries the account the cost lands on")
        self.assertEqual(
            len(self._tasks(order)), len(self.cycle.stage_ids))


    # --- the schedule points at the work, it does not replace it ----------
    def _boq_quotation(self):
        return self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [
                Command.create({'display_type': 'line_section',
                                'name': 'Design phase'}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'A1', 'name': 'Drawings',
                                'product_uom_qty': 2.0, 'price_unit': 500.0}),
                Command.create({'display_type': 'line_section',
                                'name': 'Foundations phase'}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'B1', 'name': 'Excavation',
                                'product_uom_qty': 30.0, 'price_unit': 100.0}),
            ]})

    def test_a_bill_of_quantities_is_not_replaced_by_percentages(self):
        """Replacing the items with six percentage lines threw the
        customer's schedule of works away, and every line came back
        carrying the first item's description."""
        order = self._boq_quotation()
        before = order.amount_untaxed
        codes = order.order_line.mapped('boq_code')
        order.action_build_payment_schedule()
        order.invalidate_recordset()
        self.assertEqual(order.order_line.mapped('boq_code'), codes,
                         "every priced item is still there, unchanged")
        self.assertEqual(order.amount_untaxed, before)

    def test_each_item_says_which_stage_pays_for_it(self):
        order = self._boq_quotation()
        order.action_build_payment_schedule()
        drawings = order.order_line.filtered(lambda l: l.boq_code == 'A1')
        excavation = order.order_line.filtered(lambda l: l.boq_code == 'B1')
        self.assertTrue(drawings.cycle_stage_id)
        self.assertTrue(excavation.cycle_stage_id)
        self.assertNotEqual(drawings.cycle_stage_id,
                            excavation.cycle_stage_id,
                            "a section is a stage, so the two differ")

    def test_the_stages_total_the_contract_exactly(self):
        order = self._boq_quotation()
        order.action_build_payment_schedule()
        order.invalidate_recordset()
        on_stages = sum(order.order_line.filtered('cycle_stage_id').mapped(
            'price_subtotal'))
        self.assertAlmostEqual(on_stages, order.amount_untaxed, places=3,
                               msg="measured work, not a percentage of a "
                                   "total, so the two cannot disagree")

    def test_a_flat_order_is_still_divided_into_stages(self):
        """The old behaviour is right where there is no schedule of works:
        one priced line becomes one line per paying stage."""
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_uom_qty': 1.0, 'price_unit': 100000.0})]})
        order.action_build_payment_schedule()
        order.invalidate_recordset()
        paying = self.cycle.stage_ids.filtered('is_payment_stage')
        self.assertEqual(len(order.order_line), len(paying))
        self.assertAlmostEqual(order.amount_untaxed, 100000.0, places=2,
                               msg="it divides, it does not add")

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

    # ------------------------------------------------------------------
    # the obvious gesture does the real thing
    # ------------------------------------------------------------------
    def _paying_order(self, price=100000.0):
        """An order whose payment schedule was built, so stages exist.

        _order() confirms a flat order, and a flat order carries no stage on
        any line - so the plan writes no milestones and there is nothing to
        reach. action_build_payment_schedule is the step that divides the
        price between the paying stages, and it is what a salesperson does
        before sending the quotation.
        """
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_uom_qty': 1.0, 'price_unit': price})]})
        order.action_build_payment_schedule()
        order.invalidate_recordset()
        self._accept(order)
        order.action_confirm()
        return order

    def _milestones(self, order):
        return self.env['project.milestone'].search(
            [('project_id', '=', order.project_id.id),
             ('cycle_stage_id', '!=', False)],
            order='id')

    def test_ticking_a_stage_reached_bills_it_like_the_button(self):
        """Odoo's milestone list reaches a stage with one checkmark.

        That click went straight to the field and skipped everything the
        reach means. What the reach means here is the hold and the delivered
        quantity; billing is the billing module's business, and _cycle_bill
        does nothing in an invoice cycle on purpose - reaching the milestone
        delivers the line, and the order becomes invoiceable in the ordinary
        way. The certificate cycle's version of this is tested where that
        override lives.
        """
        order = self._paying_order()
        stages = self._milestones(order)
        self.assertTrue(stages, "the plan wrote payment stages")
        first = stages[0]
        line = first.sale_line_id

        first.write({'is_reached': True})      # the checkmark, not the button
        self.assertTrue(first.is_reached)
        if line:
            self.assertTrue(line.qty_delivered,
                            "reaching it delivered the line it is paid on")

    def test_the_hold_applies_to_the_checkmark_too(self):
        """Work does not run ahead of the money, whichever way it is marked.

        The hold reads an earlier stage as unpaid when it is unbilled too,
        which is the furthest ahead of the money work can be.
        """
        order = self._paying_order()
        stages = self._milestones(order)
        self.assertGreater(len(stages), 1, "at least two paying stages")
        first, second = stages[0], stages[1]
        first.action_cycle_reach()
        self.assertTrue(first.is_reached)
        self.assertFalse(first._cycle_is_paid(), "not settled by the customer")

        with self.assertRaises(UserError):
            second.write({'is_reached': True})
        self.assertFalse(second.is_reached)
        with self.assertRaises(UserError):
            second.action_cycle_reach()

    def test_a_plain_milestone_is_untouched_by_any_of_this(self):
        order = self._paying_order()
        plain = self.env['project.milestone'].create({
            'name': 'Something of the project manager\'s own',
            'project_id': order.project_id.id})
        self.assertFalse(plain.cycle_stage_id)
        plain.write({'is_reached': True})
        self.assertTrue(plain.is_reached, "Odoo's own milestone still works")

    def test_the_default_cycle_toggle_stands_the_old_one_down(self):
        """It used to raise a Postgres exclusion violation at the user."""
        first = self.env['construction.cycle'].create(
            {'name': 'Default A', 'is_default': True})
        second = self.env['construction.cycle'].create({'name': 'Default B'})
        second.write({'is_default': True})       # the toggle on the form
        second.flush_recordset()
        first.invalidate_recordset()
        self.assertTrue(second.is_default)
        self.assertFalse(first.is_default, "the old default stood down")
        self.assertEqual(
            self.env['construction.cycle'].search_count(
                [('is_default', '=', True),
                 ('company_id', '=', second.company_id.id)]), 1)
