"""Kuwait end-of-service indemnity, with the arithmetic done by hand.

Every expected figure below is worked out in the comment beside it, so a
reader can check the law against the number without running anything. The
two ported corrections each have a test of their own, because they are the
mistakes this calculation invites.
"""
from datetime import date

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged

from odoo.addons.alessa_kw_payroll.models.kw_gratuity import compute_gratuity


@tagged('post_install', '-at_install')
class TestKwIndemnity(TransactionCase):
    """The pure calculation, before any ORM is involved."""

    def test_four_years_resignation_is_half(self):
        """Article 53: three to five years resigns at 50%.

        Service is measured in days over 365, not in whole years, so a
        four-calendar-year span is 1,461 days - 2024 is a leap year - and
        4.002740 years, not 4. That is the calculation being correct and my
        first expectation being wrong:
          1461/365 = 4.002740 y x 0.5 month = 2.001370 months
          x 1,200 = 2,401.644, halved = 1,200.822
        """
        result = compute_gratuity(
            hire_date=date(2021, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1200.0, termination_reason='resignation')
        self.assertAlmostEqual(result['years_of_service'], 4.0, places=1)
        self.assertEqual(result['tier_percentage'], 0.5)
        self.assertAlmostEqual(float(result['gratuity_before_tier']),
                               2401.644, 3)
        self.assertAlmostEqual(float(result['gratuity_final']), 1200.822, 3)
        self.assertIn('53', result['applied_articles'])

    def test_seven_years_termination_is_full(self):
        """Terminated by the employer: the tier does not apply at all.

        2,557 days (two leap years in the span) = 7.005479 y:
          5 x 0.5 + 2.005479 x 1.0 = 4.505479 months
          x 1,200 = 5,406.575, at 100%.
        """
        result = compute_gratuity(
            hire_date=date(2018, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1200.0,
            termination_reason='employer_no_cause')
        self.assertAlmostEqual(result['years_of_service'], 7.0, places=1)
        self.assertEqual(result['tier_percentage'], 1.0)
        self.assertAlmostEqual(float(result['gratuity_final']), 5406.575, 3)

    def test_under_three_years_resignation_earns_nothing(self):
        """And that is the correct answer, not a failure to compute."""
        result = compute_gratuity(
            hire_date=date(2023, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1200.0, termination_reason='resignation')
        self.assertEqual(result['tier_percentage'], 0.0)
        self.assertEqual(float(result['gratuity_final']), 0.0)
        self.assertGreater(float(result['gratuity_before_tier']), 0.0,
                           "the entitlement existed; the tier took it")

    def test_seven_years_resignation_is_two_thirds(self):
        """4.505479 months x 1,200 = 5,406.575 x 0.6667 = 3,604.564"""
        result = compute_gratuity(
            hire_date=date(2018, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1200.0, termination_reason='resignation')
        self.assertEqual(result['tier_percentage'], 0.6667)
        self.assertAlmostEqual(float(result['gratuity_final']), 3604.564, 3)

    def test_ten_years_resignation_is_full(self):
        result = compute_gratuity(
            hire_date=date(2015, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1000.0, termination_reason='resignation')
        self.assertEqual(result['tier_percentage'], 1.0)

    def test_a_fixed_term_expiry_pays_in_full_at_two_years(self):
        """The resignation tiers are for indefinite contracts only."""
        # 2022-01-01 to 2024-01-01 is 730 days, exactly two years, so the
        # figure is clean: 2 x 0.5 = 1 month = 900.000
        result = compute_gratuity(
            hire_date=date(2022, 1, 1), termination_date=date(2024, 1, 1),
            last_full_salary=900.0, contract_type='fixed_term',
            termination_reason='fixed_term_expiry')
        self.assertEqual(result['tier_percentage'], 1.0)
        self.assertAlmostEqual(float(result['gratuity_final']), 900.0, 3)

    def test_article_52_pays_in_full_however_short_the_service(self):
        for reason in ('marriage', 'childbirth', 'disability', 'death'):
            result = compute_gratuity(
                hire_date=date(2024, 1, 1), termination_date=date(2025, 1, 1),
                last_full_salary=600.0, termination_reason=reason)
            self.assertEqual(result['tier_percentage'], 1.0, reason)
            self.assertIn('52', result['applied_articles'], reason)

    # --- the two ported corrections ------------------------------------
    def test_a_monthly_gratuity_is_not_the_day_count_over_26(self):
        """PORTED CORRECTION 1.

        The reading that inflates by 30/26. Four years of service at 1,200:
          right:  4 x 0.5 month        = 2 months   = 2,400.000
          wrong:  4 x 15 days / 26     = 2.3077 mo  = 2,769.231
        """
        result = compute_gratuity(
            hire_date=date(2021, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1200.0,
            termination_reason='employer_no_cause')
        self.assertAlmostEqual(float(result['gratuity_final']), 2401.644, 3)
        wrong = (1461 / 365) * 15 * (1200.0 / 26)      # 2,771.128
        self.assertNotAlmostEqual(float(result['gratuity_final']), wrong, 0)
        self.assertLess(float(result['gratuity_final']), wrong,
                        "the wrong reading is the larger one, by 30/26")

    def test_accrual_does_not_stop_at_eighteen_years(self):
        """PORTED CORRECTION 2.

        Twenty-five years at 1,000. Accrual is 2.5 + 20 = 22.5 months,
        which the 18-month cap cuts to 18,000.000. Had accrual stopped at
        18 years the entitlement would have been 2.5 + 13 = 15.5 months,
        15,500.000, and the cap could never bind.
        """
        result = compute_gratuity(
            hire_date=date(2000, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1000.0,
            termination_reason='employer_no_cause')
        self.assertTrue(result['cap_applied'], "the 18-month cap binds")
        self.assertAlmostEqual(float(result['gratuity_final']), 18000.0, 0)
        self.assertNotAlmostEqual(float(result['gratuity_final']), 15500.0, 0)

    def test_the_daily_wage_type_uses_ten_and_fifteen_days_over_26(self):
        """Daily-paid, 2,557 days = 7.005479 y:
          5 x 10 + 2.005479 x 15 = 80.082192 days
          x (780/26 = 30.000) = 2,402.466
        """
        result = compute_gratuity(
            hire_date=date(2018, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=780.0, wage_type='daily',
            termination_reason='employer_no_cause')
        self.assertAlmostEqual(float(result['daily_wage']), 30.0, 3)
        self.assertAlmostEqual(result['entitled_days'], 80.082192, places=5)
        self.assertAlmostEqual(float(result['gratuity_final']), 2402.466, 3)

    def test_the_daily_cap_is_twelve_months_not_eighteen(self):
        result = compute_gratuity(
            hire_date=date(1995, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=500.0, wage_type='daily',
            termination_reason='employer_no_cause')
        self.assertTrue(result['cap_applied'])
        self.assertAlmostEqual(float(result['gratuity_final']), 6000.0, 0)

    def test_unpaid_days_do_not_build_service(self):
        """A year of unpaid leave used to earn a year of gratuity."""
        with_leave = compute_gratuity(
            hire_date=date(2019, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1000.0, termination_reason='employer_no_cause',
            excluded_service_days=365)
        without = compute_gratuity(
            hire_date=date(2019, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1000.0, termination_reason='employer_no_cause')
        self.assertAlmostEqual(with_leave['years_of_service'], 5.0, places=1)
        self.assertAlmostEqual(without['years_of_service'], 6.0, places=1)
        self.assertLess(float(with_leave['gratuity_final']),
                        float(without['gratuity_final']))

    def test_unused_leave_is_cashed_out_at_the_26_day_wage(self):
        """Article 73, and this IS where the /26 divisor belongs.

        20 days of 1,300/26 = 50.000 a day = 1,000.000
        """
        result = compute_gratuity(
            hire_date=date(2020, 1, 1), termination_date=date(2025, 1, 1),
            last_full_salary=1300.0, termination_reason='employer_no_cause',
            unused_leave_days=20)
        self.assertAlmostEqual(float(result['unused_leave_cashout']), 1000.0, 3)
        self.assertIn('73', result['applied_articles'])
        self.assertAlmostEqual(
            float(result['final_settlement']),
            float(result['gratuity_final']) + 1000.0, 3)

    def test_leaving_before_joining_is_refused(self):
        with self.assertRaises(ValidationError):
            compute_gratuity(hire_date=date(2025, 1, 1),
                             termination_date=date(2024, 1, 1),
                             last_full_salary=1000.0)

    def test_fils_are_not_lost(self):
        """Half-up at the third decimal, on an exact 365-day year.

        333.333 for one year is 0.5 x 333.333 = 166.6665, which is 166.667
        rounded half up and would be 166.666 rounded half down. A fils is
        a thousandth of a dinar and the direction of that rounding is the
        difference between footing to the bank file and not.
        """
        result = compute_gratuity(
            hire_date=date(2023, 1, 1), termination_date=date(2024, 1, 1),
            last_full_salary=333.333,
            termination_reason='employer_no_cause')
        self.assertEqual(str(result['gratuity_final']), '166.667')


@tagged('post_install', '-at_install')
class TestKwSettlement(TransactionCase):
    """The document, its posting, and what refuses it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.employee = cls.env['hr.employee'].create({
            'name': 'سالم مبارك', 'civil_id': '290010112345',
            'kw_iban': 'KW81CBKU0000000000001234560101',
            'kw_bank_code': 'CBK', 'kw_residency_article': '18'})
        version = cls.employee.sudo().version_id
        version.write({
            'contract_date_start': date(2018, 1, 1), 'wage': 1200.0,
            'kw_wage_type': 'monthly', 'kw_contract_term': 'indefinite',
            'kw_fixed_allowances': 0.0})
        cls.version = version

        def account(code, name, kind):
            found = cls.env['account.account'].search(
                [('code', '=', code)], limit=1)
            return found or cls.env['account.account'].create(
                {'code': code, 'name': name, 'account_type': kind})

        cls.provision = account('220201', "مخصص مكافأة نهاية الخدمة",
                                'liability_non_current')
        cls.expense = account('610102', "مكافأة نهاية الخدمة (مصروف)",
                              'expense')
        cls.payable = account('210301', "رواتب وأجور مستحقة",
                              'liability_current')
        cls.journal = cls.env['account.journal'].search(
            [('type', '=', 'general'), ('company_id', '=', cls.company.id)],
            limit=1)
        cls.company.write({
            'kw_indemnity_journal_id': cls.journal.id,
            'kw_indemnity_provision_account_id': cls.provision.id,
            'kw_indemnity_expense_account_id': cls.expense.id,
            'kw_indemnity_payable_account_id': cls.payable.id,
        })

    def _settlement(self, **kw):
        values = {
            'employee_id': self.employee.id,
            'version_id': self.version.id,
            'hire_date': date(2018, 1, 1),
            'termination_date': date(2025, 1, 1),
            'termination_reason': 'employer_no_cause',
            'last_full_salary': 1200.0,
        }
        values.update(kw)
        return self.env['construction.indemnity.settlement'].create(values)

    def test_the_document_carries_the_calculation(self):
        settlement = self._settlement()
        settlement.action_compute()
        self.assertEqual(settlement.state, 'computed')
        self.assertAlmostEqual(settlement.gratuity_final, 5406.575, 3,
                               "2,557 days of service, not seven flat years")
        # the document shows years to three decimals - a thousandth of a
        # year is about nine hours, which is more than a settlement needs -
        # while the money above is computed from the full-precision value,
        # not from this rounded one
        self.assertAlmostEqual(settlement.years_of_service, 7.005, places=3)
        self.assertIn('51', settlement.applied_articles)
        self.assertTrue(settlement.computed_on)

    def test_posting_balances_and_draws_a_number(self):
        settlement = self._settlement()
        settlement.action_compute()
        settlement.action_post()
        self.assertEqual(settlement.state, 'posted')
        self.assertTrue(settlement.name.startswith('EOS/'), settlement.name)
        move = settlement.move_id
        self.assertEqual(move.state, 'posted')
        self.assertAlmostEqual(sum(move.line_ids.mapped('debit')),
                               sum(move.line_ids.mapped('credit')), 3)
        self.assertAlmostEqual(sum(move.line_ids.mapped('credit')),
                               settlement.final_settlement, 3)

    def test_the_provision_is_used_before_the_expense(self):
        """4,000 provided against 5,400 settled: 4,000 released, 1,400 charged."""
        self.env['account.move'].create({
            'journal_id': self.journal.id,
            'date': date(2024, 12, 31),
            'line_ids': [
                Command.create({'account_id': self.expense.id,
                                'name': 'accrual', 'debit': 4000.0}),
                Command.create({'account_id': self.provision.id,
                                'name': 'accrual', 'credit': 4000.0})],
        }).action_post()

        settlement = self._settlement()
        settlement.action_compute()
        settlement.action_post()
        by_account = {l.account_id: l.debit for l in settlement.move_id.line_ids
                      if l.debit}
        self.assertAlmostEqual(by_account.get(self.provision, 0.0), 4000.0, 3)
        self.assertAlmostEqual(by_account.get(self.expense, 0.0),
                               settlement.final_settlement - 4000.0, 3)

    def test_a_zero_settlement_is_refused_with_the_reason(self):
        settlement = self._settlement(hire_date=date(2023, 1, 1),
                                      termination_reason='resignation')
        settlement.action_compute()
        self.assertEqual(settlement.final_settlement, 0.0)
        self.assertTrue(settlement._post_blockers())
        self.assertTrue(settlement.post_blockers, "named on the form")
        with self.assertRaises(UserError):
            settlement.action_post()

    def test_a_missing_journal_is_named_before_the_press(self):
        self.company.kw_indemnity_journal_id = False
        settlement = self._settlement()
        settlement.action_compute()
        blockers = settlement._post_blockers()
        self.assertTrue(any('يومية' in b for b in blockers))
        with self.assertRaises(UserError):
            settlement.action_post()

    def test_it_is_not_posted_twice(self):
        settlement = self._settlement()
        settlement.action_compute()
        settlement.action_post()
        with self.assertRaises(UserError):
            settlement.action_post()

    def test_a_posted_settlement_is_not_cancelled_or_redrafted(self):
        settlement = self._settlement()
        settlement.action_compute()
        settlement.action_post()
        with self.assertRaises(UserError):
            settlement.action_cancel()
        with self.assertRaises(UserError):
            settlement.action_draft()

    def test_the_version_helper_agrees_with_the_document(self):
        """One calculation, reachable from the record and from the screen."""
        from_version = self.version.compute_kw_eos_gratuity(
            termination_date=date(2025, 1, 1),
            termination_reason='employer_no_cause')
        settlement = self._settlement()
        settlement.action_compute()
        self.assertAlmostEqual(float(from_version['gratuity_final']),
                               settlement.gratuity_final, 3)


@tagged('post_install', '-at_install')
class TestKwEmployeeMetadata(TransactionCase):

    def test_a_civil_id_must_be_twelve_digits(self):
        for bad in ('1234', '29001011234A', '2900101123456'):
            with self.assertRaises(ValidationError, msg=bad):
                self.env['hr.employee'].create(
                    {'name': 'x', 'civil_id': bad})

    def test_a_civil_id_is_not_shared(self):
        self.env['hr.employee'].create(
            {'name': 'أول', 'civil_id': '277010112345'})
        with self.assertRaises(Exception):
            self.env['hr.employee'].create(
                {'name': 'ثان', 'civil_id': '277010112345'}).flush_recordset()

    def test_an_iban_must_be_kuwaiti_and_thirty_long(self):
        for bad in ('KW81CBKU000000000000123456', 'AE070331234567890123456',
                    'KW81CBKU00000000000012345601011'):
            with self.assertRaises(ValidationError, msg=bad):
                self.env['hr.employee'].create(
                    {'name': 'x', 'kw_iban': bad})

    def test_a_good_iban_is_accepted_and_normalised_on_read(self):
        employee = self.env['hr.employee'].create({
            'name': 'نورة كريم',
            'kw_iban': 'kw81cbku0000000000001234560101'})
        self.assertEqual(employee._kw_wps_iban(),
                         'KW81CBKU0000000000001234560101')

    def test_a_passport_inside_six_months_is_flagged_and_searchable(self):
        soon = fields.Date.add(fields.Date.context_today(self.env.user),
                               months=3)
        later = fields.Date.add(fields.Date.context_today(self.env.user),
                                months=18)
        near = self.env['hr.employee'].create(
            {'name': 'قريب', 'kw_passport_expiry': soon})
        far = self.env['hr.employee'].create(
            {'name': 'بعيد', 'kw_passport_expiry': later})
        self.assertTrue(near.kw_passport_expiring)
        self.assertFalse(far.kw_passport_expiring)
        found = self.env['hr.employee'].search(
            [('kw_passport_expiring', '=', True)])
        self.assertIn(near, found)
        self.assertNotIn(far, found)
