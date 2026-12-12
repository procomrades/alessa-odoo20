"""Measuring a lump sum contract item by item.

The company is a main contractor on lump sum. The price is fixed, so the bill
of quantities is not there to re-price the work: it is how the fixed price is
divided so that each month's certificate can be measured and checked rather
than typed.
"""

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestContractBoq(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'BoQ customer'})
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = cls.env['account.analytic.account'].create(
            {'name': 'BoQ project', 'plan_id': plan.id})
        cls.project = cls.env['project.project'].create(
            {'name': 'BoQ project', 'account_id': analytic.id})
        cls.m3 = cls.env.ref('uom.product_uom_cubic_meter', raise_if_not_found=False) \
            or cls.env.ref('uom.product_uom_unit')

    def _contract(self, value=100000.0, boq=True):
        contract = self.env['construction.contract'].create({
            'name': 'Lump sum contract',
            'project_id': self.project.id,
            'partner_id': self.partner.id,
            'contract_value': value,
            'estimated_cost': value * 0.8,
            'retention_percent': 10.0,
            'advance_percent': 0.0,
        })
        if boq:
            contract.boq_line_ids = [
                Command.create({'code': 'A1', 'name': 'Excavation',
                                'uom_id': self.m3.id, 'quantity': 400.0,
                                'rate': value * 0.2 / 400.0}),
                Command.create({'code': 'A2', 'name': 'Concrete',
                                'uom_id': self.m3.id, 'quantity': 320.0,
                                'rate': value * 0.8 / 320.0}),
            ]
        contract.action_open()
        return contract

    def _certificate(self, contract, measures):
        return self.env['construction.payment.certificate'].create({
            'contract_id': contract.id,
            'date': self.env.cr.now().date(),
            'line_ids': [Command.create({'boq_line_id': boq.id,
                                         'cumulative_qty': qty})
                         for boq, qty in measures],
        })

    # --- the schedule of values -------------------------------------------
    def test_the_boq_must_total_the_contract_at_approval(self):
        """Checked when the contract opens, not while it is being typed."""
        contract = self.env['construction.contract'].create({
            'name': 'Draft contract', 'project_id': self.project.id,
            'partner_id': self.partner.id, 'contract_value': 100000.0,
            'estimated_cost': 80000.0,
        })
        # an incomplete draft saves without complaint
        contract.boq_line_ids = [Command.create(
            {'name': 'Part only', 'quantity': 1.0, 'rate': 100.0})]
        contract.flush_recordset()
        self.assertEqual(contract.state, 'draft')
        with self.assertRaises(UserError):
            contract.action_open()

    def test_a_contract_with_no_boq_is_still_allowed(self):
        """Contracts certified before the schedule existed must keep working."""
        contract = self._contract(boq=False)
        self.assertFalse(contract.boq_line_ids)
        self.assertEqual(contract.state, 'open')

    def test_boq_amount_is_quantity_times_rate(self):
        contract = self._contract()
        line = contract.boq_line_ids[0]
        self.assertAlmostEqual(line.amount, line.quantity * line.rate, 3)
        self.assertAlmostEqual(contract.boq_total, contract.contract_value, 3)

    # --- measuring ---------------------------------------------------------
    def test_the_cumulative_is_measured_not_typed(self):
        contract = self._contract()
        cert = self._certificate(contract, [(contract.boq_line_ids[0], 200.0)])
        self.assertAlmostEqual(
            cert.cumulative_amount, 200.0 * contract.boq_line_ids[0].rate, 3)

    def test_previous_current_and_cumulative(self):
        contract = self._contract()
        excavation = contract.boq_line_ids[0]
        first = self._certificate(contract, [(excavation, 200.0)])
        first.action_submit(); first.action_approve(); first.action_post()

        second = self._certificate(contract, [(excavation, 400.0)])
        line = second.line_ids[0]
        self.assertAlmostEqual(line.previous_qty, 200.0, 3)
        self.assertAlmostEqual(line.period_qty, 200.0, 3)
        self.assertAlmostEqual(line.cumulative_qty, 400.0, 3)
        self.assertAlmostEqual(second.previous_amount, first.cumulative_amount, 3)
        self.assertAlmostEqual(
            second.gross_amount, second.cumulative_amount - first.cumulative_amount, 3)

    def test_cannot_certify_beyond_the_contract_quantity(self):
        """A lump sum stops being fixed if an item can be over-measured."""
        contract = self._contract()
        with self.assertRaises(ValidationError):
            self._certificate(contract, [(contract.boq_line_ids[0], 500.0)])

    def test_a_cumulative_measure_cannot_go_backwards(self):
        contract = self._contract()
        excavation = contract.boq_line_ids[0]
        first = self._certificate(contract, [(excavation, 300.0)])
        first.action_submit(); first.action_approve(); first.action_post()
        with self.assertRaises(ValidationError):
            self._certificate(contract, [(excavation, 100.0)])

    def test_certified_rolls_up_onto_the_boq_item(self):
        contract = self._contract()
        excavation = contract.boq_line_ids[0]
        cert = self._certificate(contract, [(excavation, 100.0)])
        cert.action_submit(); cert.action_approve(); cert.action_post()
        excavation.invalidate_recordset()
        self.assertAlmostEqual(excavation.certified_qty, 100.0, 3)
        self.assertAlmostEqual(excavation.certified_percent, 25.0, 2)
        self.assertAlmostEqual(
            excavation.remaining_amount, excavation.amount - excavation.certified_amount, 3)

    def test_a_posted_certificate_does_not_revalue_itself(self):
        contract = self._contract()
        excavation = contract.boq_line_ids[0]
        cert = self._certificate(contract, [(excavation, 200.0)])
        cert.action_submit(); cert.action_approve(); cert.action_post()
        before = cert.cumulative_amount
        later = self._certificate(contract, [(excavation, 400.0)])
        later.action_submit(); later.action_approve(); later.action_post()
        cert.invalidate_recordset()
        self.assertAlmostEqual(cert.cumulative_amount, before, 3)

    # --- the schedule cannot move behind money already billed -------------
    def test_a_certified_item_locks_its_rate_and_quantity(self):
        """Measured on a live contract before this was fixed.

        A rate of 3,500 was doubled on an item with a posted certificate
        against it. The edit was accepted; the item then claimed 7,000
        certified against a certificate frozen at 3,500 and a customer
        invoice raised for 3,500; and the posted certificate's own line
        showed the new rate beside its old amount.
        """
        contract = self._contract()
        excavation = contract.boq_line_ids[0]
        cert = self._certificate(contract, [(excavation, 200.0)])
        cert.action_submit(); cert.action_approve(); cert.action_post()
        billed = cert.line_ids[0].cumulative_amount
        with self.assertRaises(ValidationError):
            excavation.rate = excavation.rate * 2
        with self.assertRaises(ValidationError):
            excavation.quantity = 100.0          # 200 already certified
        excavation.invalidate_recordset()
        self.assertAlmostEqual(excavation.certified_amount, billed, 3,
                               "the item reads the certificate, not its rate")
        self.assertAlmostEqual(cert.line_ids[0].rate,
                               billed / 200.0, 3,
                               "and the document keeps the rate it billed at")

    def test_an_uncertified_item_is_still_priced_freely(self):
        contract = self._contract()
        excavation, concrete = contract.boq_line_ids[0], contract.boq_line_ids[1]
        cert = self._certificate(contract, [(excavation, 200.0)])
        cert.action_submit(); cert.action_approve(); cert.action_post()
        concrete.rate = concrete.rate + 10.0     # nothing certified on it
        self.assertEqual(concrete.certified_amount, 0.0)

    def test_a_contract_with_a_certificate_in_approval_is_not_closed(self):
        contract = self._contract()
        cert = self._certificate(contract, [(contract.boq_line_ids[0], 200.0)])
        cert.action_submit()
        contract.invalidate_recordset()
        self.assertEqual(contract.in_flight_count, 1)
        self.assertIn(cert.name, contract.close_blockers or '',
                      "the form names it before the press")
        with self.assertRaises(UserError):
            contract.action_close()
        cert.action_approve(); cert.action_post()
        contract.invalidate_recordset()
        contract.action_close()
        self.assertEqual(contract.state, 'closed')

    def test_a_certified_contract_does_not_go_back_to_draft(self):
        """Measured live: it went to draft, then closed, on two presses."""
        contract = self._contract()
        cert = self._certificate(contract, [(contract.boq_line_ids[0], 200.0)])
        cert.action_submit(); cert.action_approve(); cert.action_post()
        contract.invalidate_recordset()
        self.assertEqual(contract.certified_count, 1)
        self.assertTrue(contract._draft_blockers())
        with self.assertRaises(UserError):
            contract.action_draft()
        self.assertEqual(contract.state, 'open')

    def test_an_uncertified_contract_still_goes_back_to_draft(self):
        contract = self._contract()
        self.assertFalse(contract.certified_count)
        contract.action_draft()
        self.assertEqual(contract.state, 'draft')

    def test_closing_with_retention_held_is_allowed_and_recorded(self):
        """Retention outlives the work: a warning, not a refusal."""
        contract = self._contract()
        cert = self._certificate(contract, [(contract.boq_line_ids[0], 400.0)])
        cert.action_submit(); cert.action_approve(); cert.action_post()
        contract.invalidate_recordset()
        self.assertTrue(contract.retention_outstanding)
        self.assertTrue(contract.close_blockers,
                        "the banner says what closing leaves behind")
        contract.action_close()
        self.assertEqual(contract.state, 'closed')
