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
                    'alessa_work_inspection.group_inspection_waiver').id])],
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
