"""Payment stages raise payment certificates, where billing is installed.

The plan itself is tested in pc_construction_delivery_cycle. These are the parts that
only make sense once a contract exists to certify against.
"""

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDeliveryCycleBilling(TransactionCase):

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
            'name': 'PM', 'login': 'cycle.billing.pm',
            'group_ids': [Command.set([
                cls.env.ref('project.group_project_manager').id,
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
        """Record the customer's acceptance, which the contract now waits for."""
        order.write({'acceptance_mode': 'document',
                     'acceptance_reference': reference})
        order.action_record_acceptance()
        return order

    def _tasks(self, order):
        """The work the plan wrote, not every card on the project.

        The Construction bridge gives each work order a card of its own
        and puts the stage on it so it sits in the right column. Counting
        that card as work meant marking every payment stage marked one of
        them twice: a contract worth 120,000 certified 144,000, and the
        test read as a billing fault when the fault was in what it
        collected.
        """
        tasks = self.env['project.task'].search(
            [('project_id', '=', order.project_id.id)], order='id')
        if 'job.order' in self.env:
            phases = self.env['job.order'].sudo().search(
                [('task_id', 'in', tasks.ids)]).mapped('task_id')
            tasks -= phases
        return tasks

    def test_the_contract_is_written_and_opened(self):
        order = self._order(price=250000.0)
        contract = order.construction_contract_id
        self.assertTrue(contract)
        self.assertEqual(contract.state, 'open')
        self.assertEqual(contract.contract_value, 250000.0)
        self.assertEqual(contract.sale_order_id, order)
        self.assertEqual(contract.project_id, order.project_id)

    def test_reaching_a_payment_stage_raises_a_draft_certificate(self):
        order = self._order(price=120000.0)
        task = self._tasks(order).filtered('is_payment_stage')[0]
        task.with_user(self.manager).action_stage_reached()
        cert = task.certificate_id
        self.assertTrue(cert)
        self.assertEqual(cert.state, 'draft', "the surveyor still measures it")
        self.assertAlmostEqual(
            cert.cumulative_amount, 120000.0 * task.payment_percent / 100.0, 2)

    def test_ticking_the_milestone_checkmark_raises_the_certificate(self):
        """The gesture that used to mark a stage billed without billing it.

        Odoo's milestone list reaches a stage with one click on is_reached.
        That click wrote the field and nothing else: the stage read as
        reached while no certificate existed, so the customer was never
        billed for it - and the hold that stops the next stage starting
        before this one is paid had nothing to look at either.

        _cycle_bill is what raises the certificate, and it is reached from
        the write now, not only from the button.
        """
        # the schedule has to be built for the stages to reach the order
        # lines, and milestones are written one per line that carries a
        # stage. The tests above drive the task instead, which is the other
        # way into the same reach.
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_uom_qty': 1, 'price_unit': 120000.0})]})
        order.action_build_payment_schedule()
        order.invalidate_recordset()
        self._accept(order)
        order.action_confirm()

        milestone = self.env['project.milestone'].search(
            [('project_id', '=', order.project_id.id),
             ('cycle_stage_id', '!=', False)], order='id', limit=1)
        self.assertTrue(milestone, "the plan wrote a payment stage")
        self.assertFalse(milestone.certificate_id)

        milestone.write({'is_reached': True})     # the checkmark
        self.assertTrue(milestone.is_reached)
        self.assertTrue(milestone.certificate_id,
                        "the click raised the certificate, as the button does")
        self.assertEqual(milestone.certificate_id.state, 'draft',
                         "and left it for the surveyor to measure")

    def test_certificates_are_cumulative_across_stages(self):
        order = self._order(price=120000.0)
        stages = self._tasks(order).filtered('is_payment_stage')
        first, second = stages[0], stages[1]
        first.with_user(self.manager).action_stage_reached()
        second.with_user(self.manager).action_stage_reached()
        expected = 120000.0 * (first.payment_percent + second.payment_percent) / 100.0
        self.assertAlmostEqual(second.certificate_id.cumulative_amount, expected, 2)

    def test_marking_every_payment_stage_certifies_the_whole_contract(self):
        order = self._order(price=120000.0)
        stages = self._tasks(order).filtered('is_payment_stage')
        for task in stages:
            task.with_user(self.manager).action_stage_reached()
        self.assertAlmostEqual(stages[-1].certificate_id.cumulative_amount,
                               120000.0, 2)

    def test_a_stage_that_bills_nothing_raises_no_certificate(self):
        order = self._order()
        plain = self._tasks(order).filtered(lambda t: not t.is_payment_stage)[0]
        plain.with_user(self.manager).action_stage_reached()
        self.assertTrue(plain.stage_reached)
        self.assertFalse(plain.certificate_id)

    # --- the accepted quotation becomes the contract -----------------------
    def _quoted(self, qty=400.0, rate=50.0):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'note': '<p>Terms of this quotation</p>',
            'order_line': [Command.create({
                'product_id': self.product.id, 'boq_code': 'A1',
                'name': 'Excavation', 'product_uom_qty': qty,
                'price_unit': rate})],
        })
        return self._accept(order)

    def test_a_contract_waits_for_the_customer_to_accept(self):
        """Confirming is ours; accepting is theirs.

        It was measured that a colleague can confirm an order with
        require_signature set and no signature at all, and a contract was
        opened from it.
        """
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_uom_qty': 1, 'price_unit': 1000.0})],
        })
        with self.assertRaises(UserError):
            order.action_confirm()
        self.assertFalse(order.construction_contract_id)

    def test_the_accepted_quotation_becomes_the_schedule_of_values(self):
        order = self._quoted()
        order.action_confirm()
        contract = order.construction_contract_id
        self.assertTrue(contract.boq_line_ids)
        line = contract.boq_line_ids[0]
        self.assertEqual(line.code, 'A1')
        self.assertEqual(line.quantity, 400.0)
        self.assertAlmostEqual(line.rate, 50.0, 3)
        self.assertAlmostEqual(contract.boq_total, order.amount_untaxed, 3)
        self.assertAlmostEqual(contract.contract_value, order.amount_untaxed, 3)

    def test_sections_and_notes_are_not_billed_items(self):
        order = self._quoted()
        order.order_line = [Command.create({
            'display_type': 'line_section', 'name': 'Earthworks'})]
        order.action_confirm()
        contract = order.construction_contract_id
        self.assertEqual(len(contract.boq_line_ids), 1,
                         "a section carries no money and is not an item")

    def test_the_terms_travel_with_the_contract(self):
        order = self._quoted()
        order.action_confirm()
        self.assertIn('Terms of this quotation',
                      order.construction_contract_id.terms or '')

    def test_changing_the_template_afterwards_changes_nothing(self):
        order = self._quoted()
        order.action_confirm()
        contract = order.construction_contract_id
        self.env.company.invoice_terms = '<p>A completely new template</p>'
        order.invalidate_recordset(['note'])
        contract.invalidate_recordset(['terms'])
        self.assertIn('Terms of this quotation', order.note or '')
        self.assertIn('Terms of this quotation', contract.terms or '')

    def test_an_agreed_contract_will_not_take_new_terms(self):
        order = self._quoted()
        order.action_confirm()
        with self.assertRaises(UserError):
            order.construction_contract_id.write({'terms': '<p>Swapped</p>'})

    def test_one_accepted_quotation_makes_one_contract(self):
        order = self._quoted()
        order.action_confirm()
        with self.assertRaises(UserError):
            order._write_delivery_contract(order.project_id)
        self.assertEqual(
            self.env['construction.contract'].search_count(
                [('sale_order_id', '=', order.id)]), 1)

    def test_the_contract_is_independent_of_a_later_quotation_edit(self):
        order = self._quoted()
        order.action_confirm()
        contract = order.construction_contract_id
        before = contract.boq_total
        order.order_line[0].with_context(
            sale_write_from_compute=True).name = 'Renamed after the fact'
        contract.invalidate_recordset()
        self.assertAlmostEqual(contract.boq_total, before, 3)
        self.assertNotEqual(contract.boq_line_ids[0].name,
                            'Renamed after the fact')

    # --- the certificate measures what the board already recorded --------
    def _boq_order(self):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [
                Command.create({'display_type': 'line_section',
                                'name': 'Phase one'}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'A1', 'name': 'Excavation',
                                'product_uom_qty': 400.0,
                                'price_unit': 50.0}),
                Command.create({'product_id': self.product.id,
                                'boq_code': 'A2', 'name': 'Blinding',
                                'product_uom_qty': 300.0,
                                'price_unit': 9.0})],
        })
        self._accept(order, 'LOA/BOARD')
        order.action_confirm()
        return order

    def test_the_certificate_measures_from_the_board(self):
        """The quantity built was recorded twice - once by the people doing
        the work and again by the surveyor typing it in."""
        order = self._boq_order()
        tasks = self.env['project.task'].search(
            [('project_id', '=', order.project_id.id)])
        tasks.filtered(lambda t: t.name.startswith('A1')).qty_executed = 250.0
        tasks.filtered(lambda t: t.name.startswith('A2')).qty_executed = 180.0
        cert = self.env['construction.payment.certificate'].create({
            'contract_id': order.construction_contract_id.id})
        cert.action_measure_from_board()
        measured = {l.boq_line_id.code: l.cumulative_qty for l in cert.line_ids}
        self.assertEqual(measured, {'A1': 250.0, 'A2': 180.0})
        self.assertEqual(cert.gross_amount, 250.0 * 50.0 + 180.0 * 9.0)

    def test_an_unmeasured_item_is_left_alone_not_zeroed(self):
        """Certifying it at zero would read as a deliberate measurement of
        nothing, which is a different statement from 'not measured yet'."""
        order = self._boq_order()
        tasks = self.env['project.task'].search(
            [('project_id', '=', order.project_id.id)])
        tasks.filtered(lambda t: t.name.startswith('A1')).qty_executed = 250.0
        cert = self.env['construction.payment.certificate'].create({
            'contract_id': order.construction_contract_id.id})
        cert.action_measure_from_board()
        self.assertEqual(cert.line_ids.boq_line_id.mapped('code'), ['A1'])

    def test_measuring_a_posted_certificate_is_refused(self):
        order = self._boq_order()
        tasks = self.env['project.task'].search(
            [('project_id', '=', order.project_id.id)])
        tasks.filtered(lambda t: t.name.startswith('A1')).qty_executed = 250.0
        cert = self.env['construction.payment.certificate'].create({
            'contract_id': order.construction_contract_id.id})
        cert.action_measure_from_board()
        cert.action_submit()
        with self.assertRaises(UserError):
            cert.action_measure_from_board()

    def test_a_board_with_nothing_measured_says_so(self):
        order = self._boq_order()
        cert = self.env['construction.payment.certificate'].create({
            'contract_id': order.construction_contract_id.id})
        with self.assertRaises(UserError):
            cert.action_measure_from_board()

    def test_the_certificate_line_points_back_at_its_task(self):
        order = self._boq_order()
        tasks = self.env['project.task'].search(
            [('project_id', '=', order.project_id.id)])
        tasks.filtered(lambda t: t.name.startswith('A1')).qty_executed = 250.0
        cert = self.env['construction.payment.certificate'].create({
            'contract_id': order.construction_contract_id.id})
        cert.action_measure_from_board()
        line = cert.line_ids[0]
        self.assertTrue(line.task_id)
        self.assertEqual(line.task_id.sale_line_id.boq_code, 'A1')
