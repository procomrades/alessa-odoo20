"""Correcting, cancelling and sequencing interim certificates.

An interim certificate is a link in a chain: each one measures cumulatively,
so it carries the ones before it inside its own figures. Three things follow,
and each was wrong before these tests were written:

  * "previous" means the certificates that come before this one, not every
    posted certificate on the contract
  * an over-measure is corrected by a further certificate, never by editing
    or deleting a posted one
  * what a BoQ item shows as certified is the latest measure, not the largest
"""

from datetime import date

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestCertificateSequence(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'Sequence customer'})
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = cls.env['account.analytic.account'].create(
            {'name': 'Sequence project', 'plan_id': plan.id})
        cls.project = cls.env['project.project'].create(
            {'name': 'Sequence project', 'account_id': analytic.id})

    def _contract(self, value=100000.0, qty=1000.0):
        contract = self.env['construction.contract'].create({
            'name': 'Sequence contract', 'project_id': self.project.id,
            'partner_id': self.partner.id, 'contract_value': value,
            'estimated_cost': value * 0.8,
            'retention_percent': 10.0, 'advance_percent': 0.0,
        })
        contract.boq_line_ids = [Command.create({
            'code': 'A1', 'name': 'Excavation',
            'quantity': qty, 'rate': value / qty})]
        contract.action_open()
        return contract

    def _cert(self, contract, when, qty, post=False, **values):
        payload = {
            'contract_id': contract.id, 'date': when,
            'line_ids': [Command.create({
                'boq_line_id': contract.boq_line_ids[0].id,
                'cumulative_qty': qty})],
        }
        payload.update(values)
        cert = self.env['construction.payment.certificate'].create(payload)
        if post:
            cert.action_submit()
            cert.action_approve()
            cert.action_post()
        return cert

    # --- order -------------------------------------------------------------
    def test_previous_counts_only_certificates_that_come_before(self):
        """A January certificate raised after March must not read March."""
        contract = self._contract()
        self._cert(contract, date(2026, 3, 31), 500.0, post=True)
        january = self._cert(contract, date(2026, 1, 31), 200.0)
        self.assertEqual(january.previous_amount, 0.0)
        self.assertEqual(january.line_ids[0].previous_qty, 0.0)
        self.assertEqual(january.line_ids[0].period_qty, 200.0)

    def test_an_ordinary_certificate_cannot_reduce_the_measure(self):
        contract = self._contract()
        self._cert(contract, date(2026, 3, 31), 500.0, post=True)
        with self.assertRaises(ValidationError):
            self._cert(contract, date(2026, 4, 30), 400.0)

    # --- cancelling --------------------------------------------------------
    def test_cannot_cancel_under_a_later_certificate(self):
        """Cancelling below a later one leaves work certified but unbilled."""
        contract = self._contract()
        first = self._cert(contract, date(2026, 3, 31), 500.0, post=True)
        self._cert(contract, date(2026, 4, 30), 800.0, post=True)
        with self.assertRaises(UserError):
            first.action_cancel()
        self.assertEqual(first.state, 'posted')

    def test_the_last_certificate_can_still_be_cancelled(self):
        contract = self._contract()
        self._cert(contract, date(2026, 3, 31), 500.0, post=True)
        last = self._cert(contract, date(2026, 4, 30), 800.0, post=True)
        last.action_cancel()
        self.assertEqual(last.state, 'cancel')
        self.assertEqual(last.move_id.state, 'cancel')

    # --- correcting --------------------------------------------------------
    def test_a_correction_credits_the_difference(self):
        contract = self._contract()
        self._cert(contract, date(2026, 3, 31), 500.0, post=True)
        over = self._cert(contract, date(2026, 4, 30), 800.0, post=True)
        before, before_move = over.cumulative_amount, over.move_id

        correction = self._cert(
            contract, date(2026, 5, 31), 700.0, post=True, is_correction=True,
            corrected_certificate_id=over.id,
            correction_reason='April over-measured by 100')

        self.assertEqual(correction.move_id.move_type, 'out_refund')
        self.assertLess(correction.gross_amount, 0.0)
        over.invalidate_recordset()
        self.assertEqual(over.cumulative_amount, before,
                         "the posted certificate must not be edited")
        self.assertEqual(over.move_id, before_move)

    def test_after_a_correction_the_figures_agree(self):
        contract = self._contract()
        self._cert(contract, date(2026, 3, 31), 500.0, post=True)
        over = self._cert(contract, date(2026, 4, 30), 800.0, post=True)
        self._cert(contract, date(2026, 5, 31), 700.0, post=True,
                   is_correction=True, corrected_certificate_id=over.id,
                   correction_reason='over-measured')
        contract.invalidate_recordset()
        contract.boq_line_ids.invalidate_recordset()
        self.assertAlmostEqual(contract.certified_to_date,
                               contract.boq_line_ids[0].certified_amount, 3)

    def test_the_next_certificate_carries_on_from_the_correction(self):
        """The standing measure is the corrected one, not the withdrawn one."""
        contract = self._contract()
        self._cert(contract, date(2026, 3, 31), 500.0, post=True)
        over = self._cert(contract, date(2026, 4, 30), 800.0, post=True)
        self._cert(contract, date(2026, 5, 31), 700.0, post=True,
                   is_correction=True, corrected_certificate_id=over.id,
                   correction_reason='over-measured')
        following = self._cert(contract, date(2026, 6, 30), 750.0)
        self.assertEqual(following.line_ids[0].previous_qty, 700.0)
        self.assertEqual(following.line_ids[0].period_qty, 50.0)

    def test_a_correction_must_say_what_and_why(self):
        contract = self._contract()
        over = self._cert(contract, date(2026, 3, 31), 500.0, post=True)
        with self.assertRaises(ValidationError):
            self._cert(contract, date(2026, 4, 30), 400.0, is_correction=True,
                       corrected_certificate_id=over.id)
        with self.assertRaises(ValidationError):
            self._cert(contract, date(2026, 4, 30), 400.0, is_correction=True,
                       correction_reason='no target given')

    # --- money -------------------------------------------------------------
    def test_rounding_ties_to_the_schedule_not_past_it(self):
        """The dinar carries three decimals, and some splits do not divide.

        A 100,000 contract on one item of 3 units is 33,333.333 each, which
        totals 99,999.999. That 0.001 is arithmetic, not an entry error, so
        what has to hold is this: the certificates tie exactly to the schedule
        of values, and the schedule sits within one rounding unit per line of
        the contract. Asserting the certificates equal the contract instead
        would be asserting that 100,000 divides by three.
        """
        contract = self._contract(value=100000.0, qty=3.0)
        first = self._cert(contract, date(2026, 3, 31), 1.0, post=True)
        second = self._cert(contract, date(2026, 4, 30), 2.0, post=True)
        third = self._cert(contract, date(2026, 5, 31), 3.0, post=True)
        certified = first.gross_amount + second.gross_amount + third.gross_amount

        self.assertAlmostEqual(certified, contract.boq_total, 3,
                               "certificates must tie to the schedule exactly")
        residue = abs(contract.boq_total - contract.contract_value)
        tolerance = (contract.currency_id.rounding or 0.001) * len(contract.boq_line_ids)
        self.assertLessEqual(residue, tolerance + 1e-9,
                             "the schedule may differ only by rounding")

    def test_the_ledger_balances_after_a_correction(self):
        contract = self._contract()
        over = self._cert(contract, date(2026, 3, 31), 800.0, post=True)
        self._cert(contract, date(2026, 4, 30), 700.0, post=True,
                   is_correction=True, corrected_certificate_id=over.id,
                   correction_reason='over-measured')
        moves = (over.move_id | self.env['construction.payment.certificate'].search(
            [('contract_id', '=', contract.id), ('is_correction', '=', True)]).move_id)
        lines = moves.line_ids
        self.assertAlmostEqual(sum(lines.mapped('debit')),
                               sum(lines.mapped('credit')), 3)
