"""A rejection holds the quantity it covers, and not the item above it.

The rule under test is the one that was corrected in scoping: thirty columns
on one bill of quantities line, two of them rejected, and the twenty-eight
that passed still get paid.
"""

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestWorkInspection(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'INSP Client'})
        cls.project = cls.env['project.project'].create({'name': 'INSP Villa'})
        cls.contract = cls.env['construction.contract'].create({
            'name': 'INSP/C/001',
            'project_id': cls.project.id,
            'partner_id': cls.partner.id,
            'contract_value': 30000.0,
            'boq_line_ids': [Command.create({
                'code': 'A1', 'name': 'Reinforced concrete columns',
                'quantity': 30.0, 'rate': 1000.0})],
        })
        cls.contract.action_open()
        cls.boq = cls.contract.boq_line_ids[0]

    def _inspection(self, qty, mandatory=True):
        return self.env['construction.work.inspection'].create({
            'contract_id': self.contract.id,
            'boq_line_id': self.boq.id,
            'quantity': qty,
            'is_mandatory': mandatory,
        })

    def _certificate(self, qty):
        return self.env['construction.payment.certificate'].create({
            'contract_id': self.contract.id,
            'line_ids': [Command.create({
                'boq_line_id': self.boq.id, 'cumulative_qty': qty})],
        })

    def _submit(self, cert):
        cert.action_submit()
        return cert

    # --- the quantity, not the item ----------------------------------------
    def test_the_quantity_that_passed_is_certified(self):
        """Two rejected columns must not hold the twenty-eight that passed."""
        passed = self._inspection(28.0)
        passed.action_pass()
        rejected = self._inspection(2.0)
        rejected.finding = 'Honeycombing on two columns'
        rejected.action_fail()

        cert = self._submit(self._certificate(28.0))
        cert.with_user(self._approver()).action_approve()
        self.assertEqual(cert.state, 'approved',
                         "the work that passed inspection is payable")

    def test_the_rejected_quantity_is_held(self):
        rejected = self._inspection(2.0)
        rejected.finding = 'Honeycombing on two columns'
        rejected.action_fail()
        cert = self._submit(self._certificate(30.0))
        with self.assertRaises(UserError):
            cert.with_user(self._approver()).action_approve()

    def test_a_mandatory_inspection_not_yet_done_holds_its_quantity(self):
        self._inspection(5.0)          # pending, mandatory
        cert = self._submit(self._certificate(30.0))
        with self.assertRaises(UserError):
            cert.with_user(self._approver()).action_approve()
        # but 25 is certifiable
        cert.line_ids.cumulative_qty = 25.0
        cert.with_user(self._approver()).action_approve()
        self.assertEqual(cert.state, 'approved')

    def test_an_optional_inspection_holds_nothing(self):
        pending = self._inspection(5.0, mandatory=False)
        self.assertEqual(pending.state, 'pending')
        cert = self._submit(self._certificate(30.0))
        cert.with_user(self._approver()).action_approve()
        self.assertEqual(cert.state, 'approved')

    # --- re-inspection and waiver ------------------------------------------
    def test_a_passed_re_inspection_releases_the_quantity(self):
        rejected = self._inspection(2.0)
        rejected.finding = 'Honeycombing'
        rejected.action_fail()
        again = self.env['construction.work.inspection'].browse(
            rejected.action_reinspect()['res_id'])
        self.assertEqual(again.previous_inspection_id, rejected)
        self.assertEqual(again.quantity, 2.0,
                         "a re-inspection covers the same quantity")
        again.action_pass()
        self.assertTrue(rejected.is_superseded,
                        "the answered finding no longer holds the quantity")
        cert = self._submit(self._certificate(30.0))
        cert.with_user(self._approver()).action_approve()
        self.assertEqual(cert.state, 'approved')
        self.assertEqual(rejected.state, 'failed',
                         "the original finding stays on file")

    def test_a_waiver_needs_the_right_and_a_reason(self):
        rejected = self._inspection(2.0)
        rejected.finding = 'Honeycombing'
        rejected.action_fail()
        plain = self.env['res.users'].create({
            'name': 'INSP Engineer', 'login': 'insp.engineer',
            'group_ids': [Command.set([self.env.ref('base.group_user').id])],
        })
        with self.assertRaises(UserError):
            rejected.with_user(plain).action_waive()
        waiver = self.env['res.users'].create({
            'name': 'INSP Director', 'login': 'insp.director',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref(
                    'pc_construction_inspection.group_inspection_waiver').id])],
        })
        with self.assertRaises(UserError):
            rejected.with_user(waiver).action_waive()   # no reason
        rejected.waiver_reason = 'Repaired and load tested, consultant letter 44'
        rejected.with_user(waiver).action_waive()
        self.assertEqual(rejected.state, 'waived')
        self.assertEqual(rejected.waiver_uid, waiver)
        cert = self._submit(self._certificate(30.0))
        cert.with_user(self._approver()).action_approve()
        self.assertEqual(cert.state, 'approved')

    # --- the rule is in the model, not on the screen ------------------------
    def test_the_rule_holds_on_posting_too(self):
        """A rejection between approval and posting still stops the invoice."""
        cert = self._submit(self._certificate(30.0))
        cert.with_user(self._approver()).action_approve()
        rejected = self._inspection(2.0)
        rejected.finding = 'Cracking found after approval'
        rejected.action_fail()
        with self.assertRaises(UserError):
            cert.action_post()

    def test_a_finding_is_not_edited(self):
        rejected = self._inspection(2.0)
        rejected.finding = 'Honeycombing'
        rejected.action_fail()
        with self.assertRaises(UserError):
            rejected.action_fail()
        with self.assertRaises(UserError):
            rejected.action_pass()

    def test_an_inspection_cannot_cover_more_than_the_contract(self):
        with self.assertRaises(ValidationError):
            self._inspection(31.0)

    def test_an_inspection_needs_a_quantity(self):
        with self.assertRaises(ValidationError):
            self._inspection(0.0)

    def test_a_rejection_says_what_was_wrong(self):
        rejected = self._inspection(2.0)
        with self.assertRaises(UserError):
            rejected.action_fail()

    # --- a quantity is not covered, or released, twice -------------------
    def test_the_same_quantity_cannot_be_inspected_twice(self):
        """Two inspections of 28 against an item of 30 was measured: the
        same work covered twice, so a quantity accepted once could be
        presented again."""
        first = self._inspection(28.0)
        first.action_pass()
        with self.assertRaises(ValidationError):
            self._inspection(28.0)

    def test_inspections_may_cover_the_item_exactly_once(self):
        self._inspection(28.0).action_pass()
        self._inspection(2.0).action_pass()
        total = sum(self.env['construction.work.inspection'].search(
            [('boq_line_id', '=', self.boq.id)]).mapped('quantity'))
        self.assertEqual(total, 30.0, "the item is covered once, in full")

    def test_a_reinspection_cannot_widen_its_scope(self):
        """Widening a re-inspection from 2 to 30 released a hold on 28 units
        nobody had looked at."""
        rejected = self._inspection(2.0)
        rejected.finding = 'Honeycombing'
        rejected.action_fail()
        again = self.env['construction.work.inspection'].browse(
            rejected.action_reinspect()['res_id'])
        with self.assertRaises(ValidationError):
            again.quantity = 30.0

    def test_a_reinspection_may_cover_less(self):
        rejected = self._inspection(4.0)
        rejected.finding = 'Two of the four'
        rejected.action_fail()
        again = self.env['construction.work.inspection'].browse(
            rejected.action_reinspect()['res_id'])
        again.quantity = 2.0
        again.action_pass()
        self.assertEqual(again.quantity, 2.0)

    # --- a rejection after the money was paid ------------------------------
    def test_a_rejection_of_certified_work_alerts_and_does_not_edit(self):
        passed = self._inspection(30.0)
        passed.action_pass()
        cert = self._submit(self._certificate(30.0))
        approver = self._approver()
        cert.with_user(approver).action_approve()
        cert.with_user(approver).action_post()
        self.assertEqual(cert.state, 'posted')
        before = cert.gross_amount
        messages = len(self.contract.message_ids)

        again = self.env['construction.work.inspection'].browse(
            passed.action_reinspect()['res_id'])
        again.finding = 'Cracking found after payment'
        again.action_fail()

        self.assertEqual(again.already_certified_qty, 30.0,
                         "the inspection knows the work was paid for")
        self.assertGreater(len(self.contract.message_ids), messages,
                           "the contract is told")
        self.assertTrue(
            self.contract.activity_ids.filtered(
                lambda a: again.name in (a.summary or '')),
            "somebody is asked to decide")
        cert.invalidate_recordset()
        self.assertEqual(cert.gross_amount, before,
                         "the posted certificate is not touched")
        self.assertEqual(cert.state, 'posted')

    def test_an_ordinary_rejection_raises_no_alarm(self):
        rejected = self._inspection(2.0)
        rejected.finding = 'Honeycombing'
        rejected.action_fail()
        self.assertEqual(rejected.already_certified_qty, 0.0)
        self.assertFalse(self.contract.activity_ids)

    def test_the_schedule_shows_what_inspection_is_holding(self):
        """The figure on the screen is the figure that refuses the measure.

        It is read through the same helper the refusal calls, so the two
        cannot disagree - a screen that contradicts the refusal is worse
        than a screen that says nothing. Tested by asserting that the
        certifiable quantity is accepted and a measure above it is refused.
        The step is half a unit, not a thousandth: a quantity is stored at
        the product's own precision, so a thousandth is rounded away before
        the rule ever sees it - which is how this test first passed the
        over-measure it meant to refuse.
        """
        total = self.boq.quantity
        self.boq.invalidate_recordset()
        self.assertAlmostEqual(self.boq.inspection_held_qty, 0.0, 3)
        self.assertAlmostEqual(self.boq.certifiable_qty, total, 3)

        failed = self._inspection(2.0)
        failed.finding = "تعشيش في الخرسانة"
        failed.action_fail()
        pending = self._inspection(3.0)
        self.boq.invalidate_recordset()

        self.assertAlmostEqual(self.boq.inspection_held_qty, 5.0, 3,
                               "the schedule does not show what is held")
        self.assertAlmostEqual(self.boq.certifiable_qty, total - 5.0, 3)
        self.assertEqual(self.boq.inspection_open_count, 2)

        # the number shown is the ceiling the rule enforces
        ok = self._certificate(self.boq.certifiable_qty)
        ok._check_inspections_allow_the_measure()

        over = self._certificate(self.boq.certifiable_qty + 0.5)
        with self.assertRaises(UserError):
            over._check_inspections_allow_the_measure()

        # a waiver releases it, and the screen follows
        pending.action_pass()
        self.boq.invalidate_recordset()
        self.assertAlmostEqual(self.boq.inspection_held_qty, 2.0, 3)
        self.assertEqual(self.boq.inspection_open_count, 1)

    def _approver(self):
        """Somebody other than the submitter, as the certificate requires."""
        existing = self.env['res.users'].search(
            [('login', '=', 'insp.approver')], limit=1)
        if existing:
            return existing
        return self.env['res.users'].create({
            'name': 'INSP Approver', 'login': 'insp.approver',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref('account.group_account_manager').id])],
        })
