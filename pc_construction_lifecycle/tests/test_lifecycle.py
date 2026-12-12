"""Variation, handover, defects liability, closure: each refuses the shortcut.

Only the rules this module adds are tested. The certificate, contract and
retention mechanics have their own suites and are not retested here.
"""

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestLifecycle(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'LC Client'})
        cls.project = cls.env['project.project'].create({'name': 'LC Villa'})
        cls.contract = cls.env['construction.contract'].create({
            'name': 'LC/C/001', 'project_id': cls.project.id,
            'partner_id': cls.partner.id, 'contract_value': 100000.0,
            'date_end': fields.Date.to_date('2027-06-30'),
            'boq_line_ids': [Command.create({
                'code': 'A1', 'name': 'Blockwork',
                'quantity': 1000.0, 'rate': 100.0})],
        })
        cls.contract.action_open()
        cls.boq = cls.contract.boq_line_ids[0]
        cls.approver = cls.env['res.users'].create({
            'name': 'LC Director', 'login': 'lc.director',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref('account.group_account_manager').id,
                cls.env.ref(
                    'pc_construction_lifecycle.group_change_order_approver').id,
                cls.env.ref(
                    'pc_construction_lifecycle.group_project_closer').id])],
        })

    def _variation(self, qty=200.0, rate=100.0, boq=True):
        return self.env['construction.change.order'].create({
            'contract_id': self.contract.id,
            'reason': 'Client added the boundary wall',
            'line_ids': [Command.create({
                'boq_line_id': self.boq.id if boq else False,
                'name': 'Extra blockwork', 'quantity': qty, 'rate': rate})],
        })

    # --- variations ---------------------------------------------------------
    def test_an_approved_variation_moves_value_and_ceiling_together(self):
        vo = self._variation(qty=200.0, rate=100.0)
        vo.action_submit()
        vo.with_user(self.approver).action_approve()
        self.assertEqual(self.contract.contract_value, 120000.0)
        self.assertEqual(self.boq.quantity, 1200.0,
                         "the item ceiling moves with the value, or the work "
                         "cannot be measured")
        self.assertEqual(self.contract.original_value, 100000.0,
                         "the agreed value is kept beside the new one")

    def test_the_baseline_is_stamped_once(self):
        for _i in range(2):
            vo = self._variation(qty=100.0)
            vo.action_submit()
            vo.with_user(self.approver).action_approve()
        self.assertEqual(self.contract.original_value, 100000.0)
        self.assertEqual(self.contract.contract_value, 120000.0)
        self.assertEqual(self.contract.variations_value, 20000.0)

    def test_approving_needs_the_right_and_another_person(self):
        vo = self._variation()
        vo.action_submit()
        plain = self.env['res.users'].create({
            'name': 'LC Engineer', 'login': 'lc.engineer',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref('account.group_account_manager').id])]})
        with self.assertRaises(UserError):
            vo.with_user(plain).action_approve()

    def test_a_time_extension_moves_the_completion_date(self):
        vo = self._variation()
        vo.time_extension_days = 30
        vo.action_submit()
        vo.with_user(self.approver).action_approve()
        self.assertEqual(self.contract.date_end,
                         fields.Date.to_date('2027-07-30'))

    def test_an_omission_cannot_remove_certified_work(self):
        cert = self.env['construction.payment.certificate'].create({
            'contract_id': self.contract.id,
            'line_ids': [Command.create({
                'boq_line_id': self.boq.id, 'cumulative_qty': 800.0})]})
        cert.action_submit()
        cert.with_user(self.approver).action_approve()
        cert.with_user(self.approver).action_post()
        with self.assertRaises(ValidationError):
            self._variation(qty=-500.0)   # would leave 500 under 800 certified

    def test_an_approved_variation_is_not_edited(self):
        vo = self._variation()
        vo.action_submit()
        vo.with_user(self.approver).action_approve()
        with self.assertRaises(UserError):
            vo.reason = 'Changed my mind'
        with self.assertRaises(UserError):
            vo.action_cancel()

    # --- handover and the defects period ------------------------------------
    def _handover(self, kind='provisional', date=None, months=12):
        return self.env['construction.handover'].create({
            'contract_id': self.contract.id, 'handover_type': kind,
            'date': date or fields.Date.context_today(self),
            'warranty_months': months})

    def test_a_handover_is_not_accepted_over_an_open_snag(self):
        ho = self._handover()
        self.env['construction.snag'].create({
            'handover_id': ho.id, 'name': 'Paint damage to stair core'})
        ho.action_inspect()
        with self.assertRaises(UserError):
            ho.action_accept()
        ho.snag_ids.action_close()
        ho.action_accept()
        self.assertEqual(ho.state, 'accepted')

    def test_the_defects_period_runs_from_the_handover(self):
        ho = self._handover(date='2025-01-31', months=12)
        ho.action_inspect()
        ho.action_accept()
        self.assertEqual(ho.warranty_end, fields.Date.to_date('2026-01-31'))
        self.assertTrue(ho.is_warranty_elapsed,
                        "a period that ended before today has elapsed")
        self.assertEqual(self.contract.warranty_end,
                         fields.Date.to_date('2026-01-31'))

    def test_a_running_period_has_not_elapsed(self):
        """The flag is not stored: a stored one would stay false for ever,
        because no data change happens when a day simply passes."""
        ho = self._handover(date=fields.Date.context_today(self), months=12)
        ho.action_inspect()
        ho.action_accept()
        self.assertFalse(ho.is_warranty_elapsed)
        self.assertFalse(
            self.env['construction.handover']._fields[
                'is_warranty_elapsed'].store,
            "it must be computed on read, or it will never become true")

    def test_the_works_are_taken_over_once(self):
        first = self._handover()
        first.action_inspect()
        first.action_accept()
        second = self._handover()
        second.action_inspect()
        with self.assertRaises(UserError):
            second.action_accept()

    def test_a_final_handover_waits_for_the_defects_period(self):
        prov = self._handover(date=fields.Date.context_today(self), months=12)
        prov.action_inspect()
        prov.action_accept()
        final = self._handover(kind='final')
        final.action_inspect()
        with self.assertRaises(UserError):
            final.action_accept()

    def test_a_final_handover_needs_a_provisional_one(self):
        final = self._handover(kind='final')
        final.action_inspect()
        with self.assertRaises(UserError):
            final.action_accept()

    # --- retention ----------------------------------------------------------
    def test_retention_is_not_released_before_the_defects_period_ends(self):
        release = self.env['construction.retention.release'].create({
            'contract_id': self.contract.id, 'amount': 5000.0,
            'journal_id': self.env['account.journal'].search(
                [('type', '=', 'general')], limit=1).id})
        with self.assertRaises(UserError):
            release.action_post()           # no handover at all
        prov = self._handover(date=fields.Date.context_today(self), months=12)
        prov.action_inspect()
        prov.action_accept()
        with self.assertRaises(UserError):
            release.action_post()           # period still running

    # --- closure ------------------------------------------------------------
    def test_closure_refuses_while_anything_is_open(self):
        closure = self.env['construction.project.closure'].create({
            'contract_id': self.contract.id})
        blockers = closure._closure_blockers()
        self.assertTrue(blockers, "a project with no handover is not closeable")
        with self.assertRaises(UserError):
            closure.with_user(self.approver).action_close()

    def test_closure_needs_the_right(self):
        closure = self.env['construction.project.closure'].create({
            'contract_id': self.contract.id})
        plain = self.env['res.users'].create({
            'name': 'LC Clerk', 'login': 'lc.clerk',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref('account.group_account_manager').id])]})
        with self.assertRaises(UserError):
            closure.with_user(plain).action_close()

    def test_a_pending_variation_blocks_closure(self):
        vo = self._variation()
        vo.action_submit()
        closure = self.env['construction.project.closure'].create({
            'contract_id': self.contract.id})
        blockers = closure.with_context(lang='en_US')._closure_blockers()
        self.assertTrue(any('change order' in b for b in blockers))

    def test_reopening_needs_a_reason(self):
        closure = self.env['construction.project.closure'].create({
            'contract_id': self.contract.id, 'state': 'closed'})
        with self.assertRaises(UserError):
            closure.with_user(self.approver).action_reopen()
        closure.reopen_reason = 'Client raised a defect under the warranty'
        closure.with_user(self.approver).action_reopen()
        self.assertEqual(closure.state, 'reopened')
        self.assertEqual(self.contract.state, 'open')

    def test_the_lifecycle_stage_is_not_inferred_from_completion(self):
        contract = self.contract.with_context(lang='en_US')
        self.assertEqual(contract.lifecycle_stage, "In execution")
        prov = self._handover(date='2026-01-31', months=12)
        prov.action_inspect()
        prov.action_accept()
        contract.invalidate_recordset()
        self.assertIn("defects liability", contract.lifecycle_stage)
