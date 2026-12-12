"""The tender register: the gate, the ranking, and the lessons.

The arithmetic is checkable by hand. Our bid of 1,234,567.890 against a
lowest of 1,199,999.125 is a gap of 34,568.765 - a figure whose third
decimal is not zero, so a rounding mistake cannot hide behind it.
"""
from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestTenderManagement(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.client = cls.env['res.partner'].create(
            {'name': 'وزارة الأشغال العامة'})
        cls.consultant = cls.env['res.partner'].create(
            {'name': 'مكتب الخليج الهندسي'})
        cls.rival = cls.env['res.partner'].create(
            {'name': 'شركة نواف للمقاولات'})
        cls.today = fields.Date.context_today(cls.env.user)
        cls.deadline = fields.Datetime.now() + timedelta(days=30)

        cls.coordinator = cls.env['res.users'].create({
            'name': 'منسّق المناقصات', 'login': 'tender.coordinator.test',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref(
                    'pc_construction_tender.group_tender_coordinator').id,
            ])]})

    def _tender(self, name='TND/TEST/1', **vals):
        values = {
            'name': name,
            'title': "إنشاء مدرسة ثانوية - الجهراء",
            'tender_type': 'public_capt',
            'client_id': self.client.id,
            'consultant_id': self.consultant.id,
            'document_fee': 250.0,
            'announcement_date': self.today,
            'submission_deadline': self.deadline,
        }
        values.update(vals)
        return self.env['construction.tender'].create(values)

    def _ready(self, tender, bid=1234567.890):
        """A tender that has everything the window will ask for.

        The tender bond row is marked not mandatory, which is a real kind
        of tender and not a dodge: whether a bond is required, and whether
        one is in force, is pc_construction_tender_bonds_link's concern, and its own
        tests cover it. Leaving it mandatory here would make this module's
        tests fail the moment that bridge is installed - which is asserting
        the absence of a bridge rather than anything about this module.
        """
        tender.action_purchase_documents()
        tender.checklist_ids.write({'is_ready': True})
        tender.checklist_ids.filtered(
            lambda d: d.document_type == 'tender_bond'
        ).is_mandatory = False
        tender.our_bid_amount = bid
        return tender

    # --- the dates ------------------------------------------------------
    def test_the_validity_expiry_is_computed_not_typed(self):
        tender = self._tender()
        self.assertEqual(tender.validity_days, 90)
        self.assertEqual(tender.validity_expiry_date,
                         self.deadline.date() + timedelta(days=90))

    def test_changing_the_validity_moves_the_expiry(self):
        tender = self._tender()
        tender.validity_days = 120
        self.assertEqual(tender.validity_expiry_date,
                         self.deadline.date() + timedelta(days=120))

    def test_a_validity_of_no_days_is_refused(self):
        with self.assertRaises(ValidationError):
            self._tender(validity_days=0)

    def test_clarifications_may_not_close_after_the_envelopes(self):
        with self.assertRaises(ValidationError):
            self._tender(clarification_deadline=self.deadline.date()
                         + timedelta(days=3))

    def test_a_tender_may_not_close_before_it_is_announced(self):
        with self.assertRaises(ValidationError):
            self._tender(announcement_date=self.deadline.date()
                         + timedelta(days=5))

    def test_the_countdown_is_searchable(self):
        soon = self._tender('TND/SOON',
                            submission_deadline=fields.Datetime.now()
                            + timedelta(days=3))
        self._tender('TND/FAR', submission_deadline=fields.Datetime.now()
                     + timedelta(days=200))
        found = self.env['construction.tender'].search([
            ('client_id', '=', self.client.id),
            ('days_to_submission', '<=', 5),
            ('days_to_submission', '>=', 0)])
        self.assertIn(soon, found)
        self.assertEqual(len(found), 1)

    def test_one_reference_per_company(self):
        self._tender('TND/DUP')
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            with self.cr.savepoint():
                self._tender('TND/DUP')

    # --- the lifecycle ---------------------------------------------------
    def test_buying_the_documents_seeds_the_mandatory_checklist(self):
        tender = self._tender()
        tender.action_purchase_documents()
        self.assertEqual(tender.state, 'docs_purchased')
        self.assertEqual(len(tender.checklist_ids), 6)
        self.assertTrue(all(tender.checklist_ids.mapped('is_mandatory')))
        self.assertFalse(tender.documents_ready)
        self.assertEqual(tender.documents_outstanding, 6)

    def test_seeding_twice_does_not_duplicate_a_row(self):
        tender = self._tender()
        tender.action_purchase_documents()
        tender.action_seed_checklist()
        self.assertEqual(len(tender.checklist_ids), 6)

    def test_an_unnumbered_tender_draws_its_sequence(self):
        tender = self._tender(name='جديد')
        tender.action_purchase_documents()
        self.assertTrue(tender.name.startswith('TND/'))

    def test_the_full_run_to_award(self):
        tender = self._ready(self._tender())
        tender.action_submit()
        self.assertEqual(tender.state, 'submitted')
        self.assertTrue(tender.submitted_on)
        tender.action_open_envelopes()
        self.assertEqual(tender.state, 'under_evaluation')
        tender.action_award()
        self.assertEqual(tender.state, 'awarded')
        self.assertAlmostEqual(tender.winning_bid_amount, 1234567.890, 3)

    def test_an_awarded_tender_is_not_cancelled_or_reset(self):
        tender = self._ready(self._tender())
        tender.action_submit()
        tender.action_award()
        with self.assertRaises(UserError):
            tender.action_cancel()
        with self.assertRaises(UserError):
            tender.action_reset()

    # --- the gate ---------------------------------------------------------
    def test_a_tender_with_no_price_is_not_submitted(self):
        tender = self._tender()
        tender.action_purchase_documents()
        tender.checklist_ids.write({'is_ready': True})
        said = tender._submit_blockers()
        self.assertTrue(said)
        with self.assertRaises(UserError):
            tender.action_submit()

    def test_a_missing_document_refuses_the_submission(self):
        tender = self._ready(self._tender())
        licence = tender.checklist_ids.filtered(
            lambda d: d.document_type == 'company_license')
        licence.is_ready = False
        said = tender._submit_blockers()
        self.assertTrue(any(licence.display_name in line for line in said))
        with self.assertRaises(UserError):
            tender.action_submit()

    def test_the_screen_says_it_before_the_press(self):
        """The banner and the refusal read one list, so they cannot differ."""
        tender = self._ready(self._tender())
        tender.checklist_ids.filtered(
            lambda d: d.document_type == 'zakat_tax_cert').is_ready = False
        tender.invalidate_recordset()
        self.assertIn('براءة ذمة', tender.submit_blockers)
        with self.assertRaises(UserError) as caught:
            tender.action_submit()
        self.assertIn('براءة ذمة', str(caught.exception))

    def test_an_expired_certificate_is_as_good_as_a_missing_one(self):
        tender = self._ready(self._tender())
        chamber = tender.checklist_ids.filtered(
            lambda d: d.document_type == 'chamber_cert')
        chamber.write({'is_ready': False,
                       'expiry_date': self.today - timedelta(days=10)})
        self.assertTrue(chamber.is_expired)
        said = tender._submit_blockers()
        self.assertTrue(any(chamber.display_name in line for line in said))

    def test_an_expired_certificate_may_not_be_ticked_ready(self):
        tender = self._ready(self._tender())
        chamber = tender.checklist_ids.filtered(
            lambda d: d.document_type == 'chamber_cert')
        with self.assertRaises(ValidationError):
            chamber.write({'expiry_date': self.today - timedelta(days=1),
                           'is_ready': True})

    def test_a_document_this_tender_does_not_want_stops_blocking(self):
        tender = self._ready(self._tender())
        manpower = tender.checklist_ids.filtered(
            lambda d: d.document_type == 'manpower_cert')
        manpower.write({'is_ready': False, 'is_mandatory': False})
        self.assertFalse(tender._submit_blockers())
        tender.action_submit()
        self.assertEqual(tender.state, 'submitted')

    def test_a_tender_with_no_checklist_at_all_is_refused(self):
        tender = self._tender(our_bid_amount=500000.0)
        said = tender._submit_blockers()
        self.assertTrue(said)

    def test_one_document_type_per_tender(self):
        tender = self._tender()
        tender.action_purchase_documents()
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            with self.cr.savepoint():
                self.env['construction.tender.checklist'].create({
                    'tender_id': tender.id,
                    'document_type': 'company_license'})

    # --- the opening ------------------------------------------------------
    def _opened(self):
        tender = self._ready(self._tender())
        tender.action_submit()
        tender.write({'competitor_ids': [
            Command.create({'name': 'شركة نواف للمقاولات',
                            'partner_id': self.rival.id,
                            'amount': 1199999.125}),
            Command.create({'name': 'مؤسسة الديار', 'amount': 1300000.0}),
            Command.create({'name': 'شركة البناء الحديث',
                            'amount': 1450500.500}),
        ]})
        return tender

    def test_the_rank_counts_our_own_bid(self):
        tender = self._opened()
        self.assertEqual(tender.bid_count, 4)
        self.assertEqual(tender.our_rank, 2, "one rival came in lower")
        self.assertAlmostEqual(tender.lowest_bid_amount, 1199999.125, 3)
        self.assertAlmostEqual(tender.gap_to_lowest, 34568.765, 3)

    def test_the_lowest_rival_is_ranked_first(self):
        tender = self._opened()
        lowest = tender.competitor_ids.filtered(
            lambda c: c.partner_id == self.rival)
        self.assertEqual(lowest.rank, 1)
        self.assertTrue(lowest.is_lowest)
        self.assertAlmostEqual(lowest.gap_to_ours, 34568.765, 3)

    def test_the_rank_follows_a_corrected_figure(self):
        """A typed rank would now disagree with the amounts."""
        tender = self._opened()
        lowest = tender.competitor_ids.filtered(
            lambda c: c.partner_id == self.rival)
        lowest.amount = 1500000.0
        tender.invalidate_recordset()
        self.assertEqual(tender.our_rank, 1)
        self.assertFalse(lowest.is_lowest)

    def test_being_the_lowest_ourselves_is_read_correctly(self):
        tender = self._ready(self._tender(), bid=900000.0)
        tender.action_submit()
        tender.write({'competitor_ids': [Command.create(
            {'name': 'منافس', 'amount': 1000000.0})]})
        self.assertEqual(tender.our_rank, 1)
        self.assertAlmostEqual(tender.gap_to_lowest, 0.0, 3)

    def test_a_competitor_with_no_amount_is_refused(self):
        tender = self._opened()
        with self.assertRaises(ValidationError):
            tender.write({'competitor_ids': [Command.create(
                {'name': 'بلا رقم', 'amount': 0.0})]})

    def test_the_ranking_is_empty_before_anything_is_bid(self):
        tender = self._tender()
        self.assertEqual(tender.our_rank, 0)
        self.assertEqual(tender.bid_count, 0)
        self.assertEqual(tender.gap_to_lowest, 0.0)

    # --- the loss ---------------------------------------------------------
    def test_a_loss_needs_a_reason(self):
        tender = self._opened()
        said = tender._lose_blockers()
        self.assertTrue(said)
        with self.assertRaises(UserError):
            tender.action_lose()

    def test_a_loss_with_a_reason_is_recorded(self):
        tender = self._opened()
        tender.write({'loss_reason': 'price',
                      'winner_name': 'شركة نواف للمقاولات',
                      'winning_bid_amount': 1199999.125})
        tender.action_lose()
        self.assertEqual(tender.state, 'lost')

    # --- the estimate -----------------------------------------------------
    def test_the_button_makes_an_estimate_carrying_the_client(self):
        tender = self._tender()
        tender.action_purchase_documents()
        tender.action_open_estimate()
        estimate = tender.estimate_id
        self.assertTrue(estimate)
        self.assertEqual(estimate.partner_id, self.client)
        self.assertEqual(estimate.title, tender.title)
        self.assertEqual(tender.state, 'estimating')

    def test_opening_it_twice_does_not_make_a_second_estimate(self):
        tender = self._tender()
        tender.action_purchase_documents()
        tender.action_open_estimate()
        first = tender.estimate_id
        tender.action_open_estimate()
        self.assertEqual(tender.estimate_id, first)

    def test_the_bid_is_pulled_on_request_and_does_not_follow_after(self):
        """What went into the envelope is a fact. An amount that silently
        followed the estimate would rewrite what we are recorded as having
        bid, every time an item was re-priced."""
        tender = self._tender()
        tender.action_purchase_documents()
        tender.action_open_estimate()
        estimate = tender.estimate_id
        estimate.write({'item_ids': [Command.create({
            'name': 'أعمال خرسانية', 'quantity': 1.0,
            'markup_percent': 25.0,
            'cost_ids': [Command.create({
                'element': 'material', 'name': 'خرسانة جاهزة',
                'quantity': 100.0, 'unit_cost': 1000.0})]})]})
        tender.action_pull_bid_from_estimate()
        self.assertAlmostEqual(tender.our_bid_amount, estimate.sell_total, 3)
        pulled = tender.our_bid_amount
        estimate.item_ids[0].cost_ids[0].unit_cost = 2000.0
        tender.invalidate_recordset()
        self.assertAlmostEqual(tender.our_bid_amount, pulled, 3,
                               "the bid did not move with the estimate")
        self.assertNotEqual(tender.bid_vs_estimate, 0.0,
                            "and the divergence is said, not hidden")

    def test_pulling_with_no_estimate_is_refused(self):
        tender = self._tender()
        with self.assertRaises(UserError):
            tender.action_pull_bid_from_estimate()

    # --- the daily round ---------------------------------------------------
    def test_the_cron_chases_a_tender_about_to_close(self):
        tender = self._tender(submission_deadline=fields.Datetime.now()
                              + timedelta(days=3))
        tender.action_purchase_documents()
        Tender = self.env['construction.tender']
        Tender._cron_check_deadlines()
        activities = self.env['mail.activity'].search([
            ('res_model', '=', tender._name), ('res_id', '=', tender.id)])
        self.assertEqual(len(activities), 1)
        # a daily cron must not become a daily nag
        Tender._cron_check_deadlines()
        self.assertEqual(self.env['mail.activity'].search_count([
            ('res_model', '=', tender._name), ('res_id', '=', tender.id)]), 1)

    def test_the_cron_chases_a_bid_whose_validity_is_lapsing(self):
        tender = self._ready(self._tender(
            submission_deadline=fields.Datetime.now() - timedelta(days=85),
            announcement_date=self.today - timedelta(days=100),
            validity_days=90))
        tender.action_submit()
        self.env['construction.tender']._cron_check_deadlines()
        activities = self.env['mail.activity'].search([
            ('res_model', '=', tender._name), ('res_id', '=', tender.id)])
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities.date_deadline,
                         tender.validity_expiry_date)

    def test_a_tender_far_from_closing_is_left_alone(self):
        tender = self._tender(submission_deadline=fields.Datetime.now()
                              + timedelta(days=200))
        tender.action_purchase_documents()
        self.env['construction.tender']._cron_check_deadlines()
        self.assertFalse(self.env['mail.activity'].search_count([
            ('res_model', '=', tender._name), ('res_id', '=', tender.id)]))

    def test_a_closed_tender_is_not_chased(self):
        tender = self._ready(self._tender(
            submission_deadline=fields.Datetime.now() + timedelta(days=3)))
        tender.action_submit()
        tender.action_award()
        self.env['construction.tender']._cron_check_deadlines()
        self.assertFalse(self.env['mail.activity'].search_count([
            ('res_model', '=', tender._name), ('res_id', '=', tender.id)]))

    # --- what is said rather than refused -----------------------------------
    def test_a_bid_that_differs_from_the_estimate_is_said(self):
        tender = self._tender()
        tender.action_purchase_documents()
        tender.action_open_estimate()
        tender.estimate_id.write({'item_ids': [Command.create({
            'name': 'أعمال', 'quantity': 1.0,
            'cost_ids': [Command.create({
                'element': 'material', 'name': 'مواد',
                'quantity': 10.0, 'unit_cost': 100.0})]})]})
        tender.our_bid_amount = 900.0
        said = tender._warnings()
        self.assertTrue(any('التقدير' in line for line in said))
