from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDrawingRegister(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.project = cls.env['project.project'].create({'name': 'Tower A - test'})
        cls.other_project = cls.env['project.project'].create({'name': 'Tower B - test'})
        cls.arc = cls.env.ref('pc_construction_drawings.discipline_arc')
        cls.consultant = cls.env['res.partner'].create({'name': 'Consultant - test'})
        cls.today = fields.Date.context_today(cls.env['construction.drawing'])

    def _drawing(self, code='ARC-101', **kw):
        values = {
            'code': code, 'name': 'Ground floor plan',
            'project_id': self.project.id, 'discipline_id': self.arc.id,
            'drawing_type': 'shop',
        }
        values.update(kw)
        return self.env['construction.drawing'].create(values)

    def _attachment(self):
        # Odoo 20 removed ir.attachment.datas in favour of raw
        return self.env['ir.attachment'].create({
            'name': 'plan.pdf', 'raw': b'%PDF-1.4 test drawing'})

    def _revision(self, drawing, **kw):
        values = {'drawing_id': drawing.id, 'description': 'first issue'}
        values.update(kw)
        rev = self.env['construction.drawing.revision'].create(values)
        rev.attachment_ids = self._attachment()
        return rev

    # ------------------------------------------------------------------
    def test_revisions_are_numbered_and_drive_the_drawing_state(self):
        drawing = self._drawing()
        self.assertEqual(drawing.state, 'draft')
        self.assertFalse(drawing.current_revision)

        r0 = self._revision(drawing)
        self.assertEqual(r0.name, 'R0')
        self.assertEqual(drawing.current_revision, 'R0')

        r0.action_submit()
        self.assertEqual(drawing.state, 'submitted')
        self.assertEqual(drawing.first_submitted_date, self.today)

        r0.comments = 'Fix the stair core dimension.'
        r0.action_reject()
        self.assertEqual(drawing.state, 'rejected')

        r1 = self._revision(drawing, description='stair core corrected')
        self.assertEqual(r1.name, 'R1')
        self.assertEqual(drawing.current_revision, 'R1',
                         "The newest revision must be the current one.")
        r1.action_submit()
        r1.action_approve()
        self.assertEqual(drawing.state, 'approved')
        self.assertEqual(drawing.approved_date, self.today)
        self.assertEqual(drawing.revision_count, 2)
        # the earlier revision is kept, not overwritten
        self.assertEqual(r0.state, 'rejected')
        self.assertEqual(r0.comments, 'Fix the stair core dimension.')

    def test_cannot_submit_without_the_drawing_file(self):
        drawing = self._drawing()
        rev = self.env['construction.drawing.revision'].create(
            {'drawing_id': drawing.id})
        with self.assertRaises(UserError):
            rev.action_submit()

    def test_rejection_and_conditional_approval_need_comments(self):
        drawing = self._drawing()
        rev = self._revision(drawing)
        rev.action_submit()
        with self.assertRaises(UserError):
            rev.action_reject()
        with self.assertRaises(UserError):
            rev.action_approve_with_comments()
        rev.comments = 'Coordinate with structural.'
        rev.action_approve_with_comments()
        self.assertEqual(drawing.state, 'approved_comments')

    def test_cannot_answer_a_revision_that_was_never_submitted(self):
        rev = self._revision(self._drawing())
        with self.assertRaises(UserError):
            rev.action_approve()

    def test_returned_before_submitted_is_refused(self):
        drawing = self._drawing()
        rev = self._revision(drawing, submitted_date=self.today)
        with self.assertRaises(ValidationError):
            rev.returned_date = self.today - timedelta(days=3)

    def test_drawing_number_is_unique_per_project_only(self):
        self._drawing(code='ARC-101')
        with self.assertRaises(Exception):
            with self.env.cr.savepoint():
                self._drawing(code='ARC-101')
        # the same number on a different project is fine
        twin = self._drawing(code='ARC-101', project_id=self.other_project.id)
        self.assertTrue(twin.id)

    # ------------------------------------------------------------------
    def test_overdue_submission_is_flagged_and_chased(self):
        late = self._drawing(
            code='ARC-200',
            planned_submission_date=self.today - timedelta(days=5))
        on_time = self._drawing(
            code='ARC-201',
            planned_submission_date=self.today + timedelta(days=5))
        self.assertTrue(late.is_overdue)
        self.assertFalse(on_time.is_overdue)
        self.assertIn(late, self.env['construction.drawing'].search(
            [('is_overdue', '=', True)]))

        self.env['construction.drawing']._cron_check_overdue()
        activities = self.env['mail.activity'].search([
            ('res_model', '=', 'construction.drawing'), ('res_id', '=', late.id)])
        self.assertEqual(len(activities), 1)
        # running it again must not pile up duplicates
        self.env['construction.drawing']._cron_check_overdue()
        self.assertEqual(self.env['mail.activity'].search_count([
            ('res_model', '=', 'construction.drawing'), ('res_id', '=', late.id)]), 1)

    def test_submitting_clears_the_overdue_flag(self):
        drawing = self._drawing(
            planned_submission_date=self.today - timedelta(days=2))
        self.assertTrue(drawing.is_overdue)
        self._revision(drawing).action_submit()
        drawing.invalidate_recordset()
        self.assertFalse(drawing.is_overdue)

    def test_overdue_review_is_chased(self):
        drawing = self._drawing()
        rev = self._revision(drawing, review_days=7)
        rev.submitted_date = self.today - timedelta(days=30)
        rev.action_submit()
        rev.invalidate_recordset()
        self.assertEqual(rev.review_due_date,
                         self.today - timedelta(days=23))
        self.assertTrue(rev.is_review_overdue)
        self.env['construction.drawing.revision']._cron_check_review_overdue()
        self.assertEqual(self.env['mail.activity'].search_count([
            ('res_model', '=', 'construction.drawing.revision'),
            ('res_id', '=', rev.id)]), 1)

    # ------------------------------------------------------------------
    def test_transmittal_sends_and_submits_its_revisions(self):
        d1, d2 = self._drawing(code='ARC-301'), self._drawing(code='ARC-302')
        r1, r2 = self._revision(d1), self._revision(d2)
        trn = self.env['construction.transmittal'].create({
            'project_id': self.project.id,
            'partner_id': self.consultant.id,
            'line_ids': [(0, 0, {'revision_id': r1.id}),
                         (0, 0, {'revision_id': r2.id, 'copies': 2})],
        })
        self.assertEqual(trn.drawing_count, 2)
        trn.action_send()
        self.assertEqual(trn.state, 'sent')
        self.assertNotEqual(trn.name, 'New')
        self.assertEqual(r1.state, 'submitted')
        self.assertEqual(r2.state, 'submitted')

        trn.action_acknowledge()
        self.assertEqual(trn.state, 'acknowledged')
        self.assertEqual(trn.acknowledged_date, self.today)

    def _sent_transmittal(self, *codes):
        revisions = [self._revision(self._drawing(code=c)) for c in codes]
        trn = self.env['construction.transmittal'].create({
            'project_id': self.project.id,
            'partner_id': self.consultant.id,
            'line_ids': [(0, 0, {'revision_id': r.id}) for r in revisions],
        })
        trn.action_send()
        return trn, revisions

    def test_an_answered_transmittal_is_not_withdrawn(self):
        """The consultant's answer is the proof the drawings went out."""
        trn, (r1, r2) = self._sent_transmittal('ARC-311', 'ARC-312')
        r1.action_approve()
        trn.invalidate_recordset()
        self.assertTrue(trn._withdraw_blockers())
        self.assertIn(r1.display_name, trn.withdraw_blockers or '',
                      "the form names it before the press")
        with self.assertRaises(UserError):
            trn.action_cancel()
        with self.assertRaises(UserError):
            trn.action_draft()
        self.assertEqual(trn.state, 'sent')

    def test_withdrawing_an_unanswered_note_says_what_it_leaves_standing(self):
        """Measured on the live database before this was fixed.

        TRN/2026/0003, sent, two drawings submitted on 3 and 5 December,
        was cancelled and then redrafted by two calls. Both revisions kept
        their submission dates and their running review clocks, so the
        register said the drawings had never been issued while the
        consultant's time to answer was still counting down, and nothing
        was written anywhere.
        """
        trn, (r1, r2) = self._sent_transmittal('ARC-313', 'ARC-314')
        self.assertFalse(trn._withdraw_blockers())
        trn.action_cancel()
        self.assertEqual(trn.state, 'cancel')
        self.assertEqual(r1.state, 'submitted',
                         "cancelling does not un-submit what was handed over")
        self.assertTrue(
            any(r1.display_name in (m.body or '') for m in trn.message_ids),
            "but the record says the submission still stands")

    def test_redrafting_clears_an_acknowledgement(self):
        trn, (r1,) = self._sent_transmittal('ARC-315')
        trn.action_acknowledge()
        trn.acknowledged_by = 'Consultant front desk'
        self.assertTrue(trn.acknowledged_date)
        trn.action_draft()
        self.assertEqual(trn.state, 'draft')
        self.assertFalse(trn.acknowledged_date,
                         "a draft note has not been received")
        self.assertFalse(trn.acknowledged_by)
        self.assertTrue(
            any('Consultant front desk' in (m.body or '')
                for m in trn.message_ids),
            "and what was cleared is on the record")

    def test_empty_transmittal_cannot_be_sent(self):
        trn = self.env['construction.transmittal'].create({
            'project_id': self.project.id, 'partner_id': self.consultant.id})
        with self.assertRaises(UserError):
            trn.action_send()

    # ------------------------------------------------------------------
    def test_excel_register_exports(self):
        drawing = self._drawing(
            planned_submission_date=self.today - timedelta(days=1))
        self._revision(drawing).action_submit()
        wizard = self.env['construction.drawing.register.xlsx'].create(
            {'project_id': self.project.id})
        wizard.action_export()
        self.assertTrue(wizard.file_data, "No Excel file was produced.")
        self.assertTrue(wizard.file_name.endswith('.xlsx'))

    def test_excel_register_refuses_an_empty_selection(self):
        wizard = self.env['construction.drawing.register.xlsx'].create(
            {'project_id': self.other_project.id})
        with self.assertRaises(UserError):
            wizard.action_export()
