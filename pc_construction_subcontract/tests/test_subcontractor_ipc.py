"""Subcontractor certificates, held to the same standard as the customer side.

Every assertion here corresponds to something that went wrong in operational
testing of a comparable implementation: retention netted off instead of held,
advances never extinguished, posted documents re-valuing themselves, and one
person clearing an entire approval chain.
"""
from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestSubcontractorIpc(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        A = cls.env['account.account']

        def account(code, name, atype, reconcile=False):
            found = A.search([('code', '=', code)], limit=1)
            return found or A.create({'code': code, 'name': name,
                                      'account_type': atype, 'reconcile': reconcile})

        cls.acc_cost = account('510207', 'Subcontracting', 'expense_direct_cost')
        cls.acc_retention = account('210203', 'Retention Payable', 'liability_current')
        cls.acc_advance = account('110502', 'Advances to Subcontractors', 'asset_current')
        cls.acc_materials = account('110402', 'WIP Materials', 'asset_current')
        cls.acc_payable = account('210102', 'Subcontractors', 'liability_payable', True)
        cls.acc_bank = account('110201', 'Bank', 'asset_cash')
        cls.company.write({
            'subcontract_cost_account_id': cls.acc_cost.id,
            'subcontract_retention_account_id': cls.acc_retention.id,
            'subcontract_advance_account_id': cls.acc_advance.id,
            'subcontract_materials_account_id': cls.acc_materials.id,
        })

        J = cls.env['account.journal']
        cls.bank_journal = J.search([('type', '=', 'bank')], limit=1) or J.create(
            {'name': 'Bank', 'code': 'SBNK', 'type': 'bank',
             'default_account_id': cls.acc_bank.id})
        if not J.search([('type', '=', 'purchase')], limit=1):
            J.create({'name': 'Bills', 'code': 'SBIL', 'type': 'purchase'})

        cls.partner = cls.env['res.partner'].create(
            {'name': 'Blockwork subcontractor - test', 'supplier_rank': 1})
        cls.partner.with_company(cls.company).property_account_payable_id = cls.acc_payable
        cls.project = cls.env['project.project'].create({'name': 'Tower - test'})

        cls.sub = cls.env['construction.subcontract'].create({
            'title': 'Blockwork and plaster',
            'project_id': cls.project.id,
            'partner_id': cls.partner.id,
            'retention_percent': 10.0,
            'advance_percent': 10.0,
            'boq_line_ids': [
                Command.create({'code': 'B1', 'name': 'Blockwork 200mm',
                                'quantity': 1000.0, 'rate': 8.0}),      # 8,000
                Command.create({'code': 'B2', 'name': 'Internal plaster',
                                'quantity': 2000.0, 'rate': 3.0}),      # 6,000
            ],
        })
        cls.sub.action_open()
        cls.blockwork = cls.sub.boq_line_ids[0]
        cls.plaster = cls.sub.boq_line_ids[1]

        def user(login, *groups):
            return cls.env['res.users'].create({
                'name': login, 'login': login,
                'group_ids': [Command.set(
                    [cls.env.ref('base.group_user').id]
                    + [cls.env.ref(g).id for g in groups])]})

        base = 'pc_construction_subcontract.'
        cls.clerk = user('sub.clerk.test', base + 'group_subcontract_user')
        cls.qs = user('sub.qs.test', base + 'group_subcontract_qs')
        cls.pm = user('sub.pm.test', base + 'group_subcontract_pm')
        cls.finance = user('sub.finance.test', base + 'group_subcontract_finance',
                           'account.group_account_manager')

    def setUp(self):
        super().setUp()
        self._baseline = {a.id: self._raw_balance(a) for a in (
            self.acc_cost, self.acc_retention, self.acc_advance,
            self.acc_materials, self.acc_payable)}

    # ------------------------------------------------------------------
    def _raw_balance(self, account):
        self.env['account.move.line'].flush_model()
        lines = self.env['account.move.line'].search([
            ('account_id', '=', account.id), ('parent_state', '=', 'posted')])
        return sum(lines.mapped('debit')) - sum(lines.mapped('credit'))

    def _balance(self, account):
        """What this test moved, ignoring any seeded demo data."""
        return self._raw_balance(account) - self._baseline.get(account.id, 0.0)

    def _certificate(self, measures, materials=0.0, prepared_by=None):
        model = self.env['construction.subcontract.certificate']
        if prepared_by:
            model = model.with_user(prepared_by)
        return model.create({
            'subcontract_id': self.sub.id,
            'materials_on_site': materials,
            'line_ids': [Command.create({'boq_line_id': boq.id, 'cumulative_qty': qty})
                         for boq, qty in measures],
        })

    def _walk_through(self, cert):
        cert.action_submit()
        cert.with_user(self.qs).action_approve_qs()
        cert.with_user(self.pm).action_approve_pm()
        cert.with_user(self.finance).action_approve_finance()
        cert.with_user(self.finance).action_post()
        return cert

    def _advance(self, amount):
        adv = self.env['construction.subcontract.advance'].create({
            'subcontract_id': self.sub.id, 'amount': amount,
            'journal_id': self.bank_journal.id})
        adv.action_post()
        return adv

    # ------------------------------------------------------------------
    # valuation
    # ------------------------------------------------------------------
    def test_contract_value_comes_from_the_bill_of_quantities(self):
        self.assertAlmostEqual(self.sub.contract_value, 14000.0, places=2)

    def test_certificate_pays_only_the_difference(self):
        first = self._walk_through(self._certificate([(self.blockwork, 400.0)]))
        self.assertAlmostEqual(first.work_amount, 3200.0, places=2)

        second = self._certificate([(self.blockwork, 650.0),
                                    (self.plaster, 500.0)])
        self.assertAlmostEqual(second.previous_work, 3200.0, places=2)
        # (650-400)*8 + 500*3 = 2000 + 1500
        self.assertAlmostEqual(second.work_amount, 3500.0, places=2)
        self.assertAlmostEqual(second.cumulative_work, 6700.0, places=2)
        line = second.line_ids.filtered(lambda l: l.boq_line_id == self.blockwork)
        self.assertAlmostEqual(line.previous_qty, 400.0, places=2)
        self.assertAlmostEqual(line.period_qty, 250.0, places=2)

    def test_a_certificate_need_not_restate_every_item(self):
        """A month of plaster should not be dragged negative by last month's
        blockwork. The period is valued line by line."""
        self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        plaster_only = self._certificate([(self.plaster, 1000.0)])
        self.assertAlmostEqual(plaster_only.work_amount, 3000.0, places=2)
        self.assertAlmostEqual(plaster_only.previous_work, 8000.0, places=2)
        self.assertAlmostEqual(plaster_only.cumulative_work, 11000.0, places=2)

    def test_cannot_over_certify_a_boq_item(self):
        with self.assertRaises(ValidationError):
            self._certificate([(self.blockwork, 1200.0)])

    def test_cumulative_cannot_fall_below_what_was_certified(self):
        self._walk_through(self._certificate([(self.blockwork, 400.0)]))
        with self.assertRaises(ValidationError):
            self._certificate([(self.blockwork, 100.0)])

    # ------------------------------------------------------------------
    # accounting
    # ------------------------------------------------------------------
    def test_retention_is_held_as_a_liability(self):
        cert = self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        self.assertAlmostEqual(cert.gross_amount, 8000.0, places=2)
        self.assertAlmostEqual(cert.retention_amount, 800.0, places=2)
        # a credit balance: still owed to the subcontractor
        self.assertAlmostEqual(-self._balance(self.acc_retention), 800.0, places=2)
        # cost recognised is the gross, not the net
        self.assertAlmostEqual(self._balance(self.acc_cost), 8000.0, places=2)
        self.assertAlmostEqual(self.sub.retention_outstanding, 800.0, places=2)

    def test_advance_recovery_extinguishes_the_advance(self):
        self._advance(1400.0)
        self.assertAlmostEqual(self._balance(self.acc_advance), 1400.0, places=2)
        cert = self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        self.assertAlmostEqual(cert.advance_recovery, 800.0, places=2)
        # the asset is reduced by exactly what was recovered
        self.assertAlmostEqual(self._balance(self.acc_advance), 600.0, places=2)
        self.assertAlmostEqual(self.sub.advance_outstanding, 600.0, places=2)

    def test_bill_totals_the_net_payable(self):
        self._advance(1400.0)
        cert = self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        self.assertAlmostEqual(cert.net_payable, 6400.0, places=2)  # 8000-800-800
        bill = cert.move_id
        self.assertEqual(bill.move_type, 'in_invoice')
        self.assertEqual(bill.state, 'posted')
        self.assertAlmostEqual(bill.amount_total, 6400.0, places=2,
                               msg="The vendor bill must total the net payable.")
        self.assertAlmostEqual(-self._balance(self.acc_payable), 6400.0, places=2)

    def test_materials_on_site_are_an_asset(self):
        cert = self._walk_through(
            self._certificate([(self.blockwork, 500.0)], materials=1200.0))
        self.assertAlmostEqual(cert.work_amount, 4000.0, places=2)
        self.assertAlmostEqual(cert.gross_amount, 5200.0, places=2)
        self.assertAlmostEqual(self._balance(self.acc_materials), 1200.0, places=2)
        self.assertAlmostEqual(self._balance(self.acc_cost), 4000.0, places=2,
                               msg="Materials on site are not yet a cost.")

    def test_posted_certificate_amounts_are_frozen(self):
        self._advance(1400.0)
        first = self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        recovery, work = first.advance_recovery, first.work_amount

        self._walk_through(self._certificate([(self.plaster, 1000.0)]))
        first.invalidate_recordset()
        self.env['construction.subcontract.certificate'].flush_model()

        self.assertAlmostEqual(first.advance_recovery, recovery, places=2,
                               msg="A certified document re-valued itself.")
        self.assertAlmostEqual(first.work_amount, work, places=2)
        self.assertAlmostEqual(-self._balance(self.acc_advance) * -1,
                               self.sub.advance_paid - self.sub.advance_recovered,
                               places=2,
                               msg="Subcontract and ledger disagree on the advance.")

    # ------------------------------------------------------------------
    # retention release
    # ------------------------------------------------------------------
    def test_retention_cannot_be_released_twice(self):
        self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        R = self.env['construction.subcontract.retention']
        R.create({'subcontract_id': self.sub.id, 'amount': 800.0,
                  'journal_id': self.bank_journal.id}).action_post()
        self.sub.invalidate_recordset()
        self.assertAlmostEqual(self.sub.retention_outstanding, 0.0, places=2)
        again = R.create({'subcontract_id': self.sub.id, 'amount': 800.0,
                          'journal_id': self.bank_journal.id})
        with self.assertRaises(UserError):
            again.action_post()

    def test_advance_recovery_capped_at_what_was_paid(self):
        self._advance(300.0)
        cert = self._certificate([(self.blockwork, 1000.0)])
        # 10% of 8,000 is 800, but only 300 was ever advanced
        self.assertAlmostEqual(cert.advance_recovery, 300.0, places=2)

    # ------------------------------------------------------------------
    # segregation of duties
    # ------------------------------------------------------------------
    def test_preparer_cannot_approve(self):
        cert = self._certificate([(self.blockwork, 100.0)], prepared_by=self.qs)
        cert.with_user(self.qs).action_submit()
        with self.assertRaises(UserError):
            cert.with_user(self.qs).action_approve_qs()

    def test_one_person_cannot_hold_two_stages(self):
        omni = self.env['res.users'].create({
            'name': 'sub.omni.test', 'login': 'sub.omni.test',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref('pc_construction_subcontract.group_subcontract_qs').id,
                self.env.ref('pc_construction_subcontract.group_subcontract_pm').id,
                self.env.ref('pc_construction_subcontract.group_subcontract_finance').id,
            ])]})
        cert = self._certificate([(self.blockwork, 100.0)], prepared_by=self.clerk)
        cert.with_user(self.clerk).action_submit()
        cert.with_user(omni).action_approve_qs()
        with self.assertRaises(UserError):
            cert.with_user(omni).action_approve_pm()

    def test_cannot_certify_before_all_three_approvals(self):
        cert = self._certificate([(self.blockwork, 100.0)], prepared_by=self.clerk)
        cert.with_user(self.clerk).action_submit()
        cert.with_user(self.qs).action_approve_qs()
        with self.assertRaises(UserError):
            cert.with_user(self.finance).action_post()

    def test_rejection_needs_a_reason(self):
        cert = self._certificate([(self.blockwork, 100.0)], prepared_by=self.clerk)
        cert.with_user(self.clerk).action_submit()
        with self.assertRaises(UserError):
            cert.action_reject()
        cert.rejection_reason = 'Quantities disputed on site.'
        cert.action_reject()
        self.assertEqual(cert.state, 'draft')

    def test_subcontract_without_a_boq_cannot_start(self):
        empty = self.env['construction.subcontract'].create({
            'title': 'No scope yet', 'project_id': self.project.id,
            'partner_id': self.partner.id})
        with self.assertRaises(UserError):
            empty.action_open()

    def test_submit_needs_something_measured(self):
        """Loading the BoQ is not measuring it.

        action_submit checked only that lines existed, but Load BoQ creates a
        line per item with nothing measured, so a certificate worth 0.00 went
        through to the quantity surveyor for signature.
        """
        cert = self._certificate([(self.blockwork, 0.0)], prepared_by=self.clerk)
        self.assertTrue(cert.line_ids, "the BoQ line should exist")
        self.assertEqual(cert.gross_amount, 0.0)
        with self.assertRaises(UserError):
            cert.with_user(self.clerk).action_submit()
        self.assertEqual(cert.state, 'draft')

    def test_submit_passes_once_a_quantity_is_measured(self):
        cert = self._certificate([(self.blockwork, 0.0)], prepared_by=self.clerk)
        cert.line_ids.cumulative_qty = 100.0
        cert.with_user(self.clerk).action_submit()
        self.assertEqual(cert.state, 'qs')

    def test_materials_on_site_alone_can_be_submitted(self):
        """Material delivered but not yet built in is a real certificate."""
        cert = self._certificate([(self.blockwork, 0.0)], materials=500.0,
                                 prepared_by=self.clerk)
        cert.with_user(self.clerk).action_submit()
        self.assertEqual(cert.state, 'qs')

    def test_the_ceiling_that_refuses_is_on_the_certificate(self):
        """The subcontract's position, on the document that moves it.

        The rule compares the cumulative value against the subcontract
        value, and that value was the one figure the screen never showed: a
        certificate was measured, submitted, and refused by a number the
        person measuring could not see. The fields are related to the
        subcontract, so the figure shown is the figure the rule uses.
        """
        cert = self._certificate([(self.sub.boq_line_ids[0], 100.0)])
        self.assertAlmostEqual(cert.subcontract_value,
                               self.sub.contract_value, 3)
        self.assertAlmostEqual(cert.advance_outstanding,
                               self.sub.advance_outstanding, 3)
        self.assertAlmostEqual(cert.retention_outstanding,
                               self.sub.retention_outstanding, 3)

        # measured to the ceiling: accepted
        at_ceiling = self._certificate(
            [(line, line.quantity) for line in self.sub.boq_line_ids])
        self.assertAlmostEqual(at_ceiling.cumulative_work,
                               at_ceiling.subcontract_value, 3)

        # and above it: refused, by the figure now on screen
        with self.assertRaises(ValidationError):
            self._certificate([(self.sub.boq_line_ids[0],
                                self.sub.boq_line_ids[0].quantity + 10.0)])

    def test_the_administrator_can_open_it_and_still_not_sign_it_twice(self):
        """The grant that made the screens readable must not undo the chain.

        The four groups shipped empty and the administrator was in none of
        them, so a certificate could not be read by the person who installs
        and supports the system. He now holds all four levels - and holding
        them is not permission to approve his own work, nor to approve twice.
        That is checked on the record, against who prepared it and who has
        already signed, so four distinct people are still required.
        """
        admin = self.env.ref('base.user_admin')
        for xmlid in ('group_subcontract_user', 'group_subcontract_qs',
                      'group_subcontract_pm', 'group_subcontract_finance'):
            self.assertTrue(
                admin.has_group(f'pc_construction_subcontract.{xmlid}'),
                f"the administrator cannot open the screens: {xmlid}")

        cert = self._certificate([(self.sub.boq_line_ids[0], 100.0)],
                                 prepared_by=admin)
        cert.with_user(admin).action_submit()
        # he prepared it, so he may not approve it at any level
        with self.assertRaises(UserError):
            cert.with_user(admin).action_approve_qs()

        # and somebody who signed one level may not sign another
        cert.with_user(self.qs).action_approve_qs()
        with self.assertRaises(UserError):
            cert.with_user(self.qs).action_approve_pm()

    # ------------------------------------------------------------------
    # the schedule cannot move behind certified money, and the screen
    # says what the buttons will refuse
    # ------------------------------------------------------------------
    def test_a_certified_item_locks_its_rate_and_quantity(self):
        """The fault that made four figures disagree at once.

        Measured before the fix: the rate went from 8 to 16 with 1,000
        certified, and the posted certificate then read 1,000 x 16 beside
        the 8,000 it had frozen, while the item claimed 16,000 certified
        against a subcontract that had certified 8,000.
        """
        cert = self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        self.assertEqual(cert.work_amount, 8000.0)
        with self.assertRaises(ValidationError):
            self.blockwork.rate = 16.0
        with self.assertRaises(ValidationError):
            self.blockwork.quantity = 100.0
        self.blockwork.invalidate_recordset()
        self.assertEqual(self.blockwork.certified_amount, 8000.0,
                         "the item reads the certificate, not its own rate")
        self.assertEqual(cert.line_ids[0].rate, 8.0,
                         "and the document keeps the rate it was paid at")

    def test_the_certified_value_is_the_one_on_the_document(self):
        """An uncertified line stays editable, and re-pricing it is fine."""
        self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        self.plaster.rate = 4.0          # nothing certified against it yet
        self.assertEqual(self.plaster.certified_amount, 0.0)
        self.assertEqual(self.sub.contract_value, 8000.0 + 8000.0)
        self.assertEqual(self.sub.certified_to_date,
                         self.blockwork.certified_amount,
                         "the subcontract and the item agree")

    def test_a_subcontract_with_a_certificate_in_flight_is_not_closed(self):
        cert = self._certificate([(self.blockwork, 400.0)])
        cert.action_submit()
        self.sub.invalidate_recordset()
        self.assertEqual(self.sub.in_flight_count, 1)
        self.assertIn(cert.name, self.sub.close_blockers or '',
                      "the form names it before the press")
        with self.assertRaises(UserError):
            self.sub.action_close()
        cert.with_user(self.qs).action_approve_qs()
        cert.with_user(self.pm).action_approve_pm()
        cert.with_user(self.finance).action_approve_finance()
        cert.with_user(self.finance).action_post()
        self.sub.invalidate_recordset()
        self.sub.action_close()
        self.assertEqual(self.sub.state, 'closed')

    def test_closing_with_retention_held_is_allowed_and_recorded(self):
        """Retention outlives the work, so this is a warning, not a refusal."""
        self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        self.sub.invalidate_recordset()
        self.assertTrue(self.sub.retention_outstanding)
        self.assertTrue(self.sub.close_blockers,
                        "the banner says what closing leaves behind")
        self.sub.action_close()
        self.assertEqual(self.sub.state, 'closed')
        self.assertTrue(
            any("retention" in (m.body or '').lower()
                or "الضمان" in (m.body or '') for m in self.sub.message_ids),
            "and the chatter records that it was left open")

    def test_a_certified_subcontract_does_not_go_back_to_draft(self):
        """Reset to Draft had no guard, and the schedule is edited in place."""
        self._walk_through(self._certificate([(self.blockwork, 1000.0)]))
        self.sub.invalidate_recordset()
        self.assertEqual(self.sub.certified_count, 1)
        self.assertTrue(self.sub.boq_locked)
        self.assertTrue(self.sub._draft_blockers())
        with self.assertRaises(UserError):
            self.sub.action_draft()
        self.assertEqual(self.sub.state, 'open')

    def test_an_uncertified_subcontract_still_goes_back_to_draft(self):
        self.assertFalse(self.sub.certified_count)
        self.sub.action_draft()
        self.assertEqual(self.sub.state, 'draft')
        self.assertTrue(
            any("draft" in (m.body or '').lower()
                or "مسوّدة" in (m.body or '') for m in self.sub.message_ids),
            "and it is recorded, because the schedule is open again")
