"""Overtime pricing: the kind of day, and the rate it carries.

The failure these tests are written against is quiet. Overtime priced at
the wrong multiplier produces a payslip that looks ordinary - the figure is
not absurd, it is just low - and nobody notices until an employee counts
his Eid hours. So the cases here are the ones where the kind of day is
arguable: a holiday that falls on the rest day, a day the calendar does not
work, a company that pays above the law.
"""
from datetime import date, datetime

from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestKwOvertime(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.kw_working_days_per_month = 26.0

        # A Kuwaiti site week: Sunday to Thursday worked, Friday and
        # Saturday rest. dayofweek is Monday=0, so Friday is '4' and
        # Saturday '5' - both left out.
        cls.calendar = cls.env['resource.calendar'].create({
            'name': 'أسبوع الموقع',
            'hours_per_day': 8.0,
            # v20: resource.calendar.attendance has no `name`, and
            # `day_period` is a stored compute - writing either raises.
            'attendance_ids': [Command.create({
                'dayofweek': day,
                'hour_from': 7.0,
                'hour_to': 15.0,
            }) for day in ('6', '0', '1', '2', '3')],
        })
        cls.employee = cls.env['hr.employee'].create({
            'name': 'فهد مطلق',
            'resource_calendar_id': cls.calendar.id,
            'tz': 'Asia/Kuwait',
        })
        cls.employee.sudo().version_id.write({
            'wage': 520.0, 'contract_date_start': date(2024, 1, 1)})

        # 2026-02-25 is a Wednesday: worked. 2026-02-27 is a Friday: rest.
        cls.worked_day = date(2026, 2, 25)
        cls.rest_day = date(2026, 2, 27)

    def _holiday(self, day, calendar=None):
        """A public holiday, recorded the way Kuwait's are: no resource."""
        return self.env['resource.calendar.leaves'].create({
            'name': 'عطلة رسمية',
            'calendar_id': calendar.id if calendar else False,
            'company_id': self.company.id,
            'date_from': datetime.combine(day, datetime.min.time()),
            'date_to': datetime.combine(day, datetime.max.time()),
        })

    # ------------------------------------------------------------------
    # which kind of day
    # ------------------------------------------------------------------

    def test_a_worked_day_is_regular(self):
        self.assertEqual(self.employee.kw_day_kind(self.worked_day),
                         'regular')

    def test_a_day_the_calendar_does_not_work_is_a_rest_day(self):
        self.assertEqual(self.employee.kw_day_kind(self.rest_day), 'rest_day')

    def test_a_company_wide_holiday_is_read_without_a_calendar(self):
        """Kuwait's holidays are recorded against the company, not a shift."""
        self._holiday(self.worked_day)
        self.assertEqual(self.employee.kw_day_kind(self.worked_day),
                         'public_holiday')

    def test_a_holiday_on_the_rest_day_is_paid_as_a_holiday(self):
        """The order matters: reading rest day first would pay 1.50 for Eid."""
        self._holiday(self.rest_day)
        self.assertEqual(self.employee.kw_day_kind(self.rest_day),
                         'public_holiday')
        self.assertEqual(
            self.employee.kw_overtime_multiplier(self.rest_day), 2.00)

    def test_a_calendar_with_no_working_days_is_priced_as_regular(self):
        """An empty calendar must not turn every day into a rest day.

        A calendar is required on an employee, so the unconfigured case is
        not a missing calendar but a calendar with no attendances - and
        reading that as "no day is a working day" would pay 1.50 for every
        hour of ordinary overtime.
        """
        empty = self.env['resource.calendar'].create({'name': 'بلا دوام'})
        loose = self.env['hr.employee'].create({
            'name': 'بلا دوام', 'resource_calendar_id': empty.id})
        self.assertEqual(loose.kw_day_kind(self.worked_day), 'regular')
        self.assertEqual(loose.kw_overtime_multiplier(self.worked_day), 1.25)

    # ------------------------------------------------------------------
    # the rate that kind of day carries
    # ------------------------------------------------------------------

    def test_the_seeded_rates_are_the_statutory_ones(self):
        self.assertEqual(self.company.kw_overtime_rate('regular'), 1.25)
        self.assertEqual(self.company.kw_overtime_rate('rest_day'), 1.50)
        self.assertEqual(self.company.kw_overtime_rate('public_holiday'), 2.00)

    def test_a_company_that_pays_above_the_law_is_read_not_the_default(self):
        kind = self.env['hr.kw.overtime.type'].search(
            [('day_kind', '=', 'regular')], limit=1)
        kind.rate = 1.50
        self.assertEqual(self.company.kw_overtime_rate('regular'), 1.50)
        self.assertEqual(
            self.employee.kw_overtime_multiplier(self.worked_day), 1.50)

    def test_a_rate_below_the_law_is_refused(self):
        kind = self.env['hr.kw.overtime.type'].search(
            [('day_kind', '=', 'public_holiday')], limit=1)
        with self.assertRaises(ValidationError):
            kind.rate = 1.75

    def test_an_unknown_kind_of_day_prices_at_one_not_at_zero(self):
        """A multiplier of zero would stop paying overtime in silence."""
        self.assertEqual(self.company.kw_overtime_rate('piece'), 1.0)

    # ------------------------------------------------------------------
    # the band table
    # ------------------------------------------------------------------

    def _piece(self, rate=1.0, bands=()):
        """The seeded piece-work type, given a band table.

        Created rather than built fresh because one kind of day carries one
        type by construction - see the uniqueness test below.
        """
        kind = self.env['hr.kw.overtime.type'].search(
            [('day_kind', '=', 'piece')], limit=1)
        kind.write({
            'rate': rate,
            'rule_ids': [Command.clear()] + [
                Command.create(dict(zip(
                    ('name', 'from_days', 'to_days', 'rate'), band)))
                for band in bands],
        })
        return kind

    def test_a_band_prices_the_quantity_it_covers(self):
        kind = self._piece(bands=[('أول خمسة', 0.0, 5.0, 1.25),
                                  ('ما بعدها', 5.0, 30.0, 1.50)])
        self.assertEqual(kind._rate_for(3.0), 1.25)
        self.assertEqual(kind._rate_for(5.0), 1.25)   # the boundary belongs up
        self.assertEqual(kind._rate_for(5.5), 1.50)

    def test_a_quantity_outside_every_band_takes_the_types_own_rate(self):
        """Not zero: outside the table is unpriced, not unpaid."""
        kind = self._piece(rate=1.10, bands=[('شريحة', 1.0, 5.0, 2.0)])
        self.assertEqual(kind._rate_for(40.0), 1.10)

    def test_a_band_that_runs_backwards_is_refused(self):
        with self.assertRaises(ValidationError):
            self._piece(bands=[('معكوسة', 9.0, 2.0, 1.5)])

    def test_overlapping_bands_are_refused(self):
        """Two bands over one quantity makes the rate depend on read order."""
        with self.assertRaises(ValidationError):
            self._piece(bands=[('أ', 0.0, 6.0, 1.25), ('ب', 4.0, 10.0, 1.50)])

    def test_one_kind_of_day_carries_one_rate(self):
        """Two types for one kind would make the rate depend on read order."""
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            with self.cr.savepoint():
                self.env['hr.kw.overtime.type'].create({
                    'name': 'ثانية', 'day_kind': 'rest_day', 'rate': 1.50})

    # ------------------------------------------------------------------
    # what the hour is worth
    # ------------------------------------------------------------------

    def test_the_hour_wage_comes_off_the_monthly_wage(self):
        version = self.employee.sudo().current_version_id
        self.assertEqual(version.kw_day_wage, 20.0)      # 520 / 26
        self.assertEqual(version.kw_hour_wage, 2.5)      # 520 / 26 / 8

    def test_a_rate_typed_by_hand_sticks_until_the_wage_changes(self):
        version = self.employee.sudo().current_version_id
        version.kw_hour_wage = 3.0
        self.assertEqual(version.kw_hour_wage, 3.0)
        version.wage = 780.0
        self.assertEqual(version.kw_hour_wage, 3.75)     # 780 / 26 / 8

    def test_overtime_is_priced_at_the_rate_of_its_day(self):
        # 2 hours, hour wage 2.500, after official hours: x 1.25
        self.assertEqual(
            self.employee.kw_overtime_amount(self.worked_day, 2.0), 6.250)
        # the same two hours on the rest day: x 1.50
        self.assertEqual(
            self.employee.kw_overtime_amount(self.rest_day, 2.0), 7.500)
        self._holiday(self.worked_day)
        self.assertEqual(
            self.employee.kw_overtime_amount(self.worked_day, 2.0), 10.000)

    def test_a_caller_may_price_against_its_own_rate(self):
        """A site costs the trade's rate, payroll costs the contract wage."""
        self.assertEqual(
            self.employee.kw_overtime_amount(self.worked_day, 3.0,
                                             hourly_rate=1.750),
            6.563)   # 3 x 1.750 x 1.25 = 6.5625, to the fils

    def test_the_amount_is_rounded_to_the_fils(self):
        amount = self.employee.kw_overtime_amount(
            self.worked_day, 1.0, hourly_rate=0.3333)
        self.assertEqual(amount, 0.417)

    # ------------------------------------------------------------------
    # Article 69
    # ------------------------------------------------------------------

    def test_more_than_two_hours_is_said_out_loud(self):
        said = self.employee.kw_overtime_warnings(self.worked_day, 4.0)
        self.assertTrue(any('69' in line for line in said))

    def test_two_hours_passes_without_a_word(self):
        self.assertFalse(
            self.employee.kw_overtime_warnings(self.worked_day, 2.0))

    def test_a_holiday_is_named_on_the_screen_that_records_it(self):
        self._holiday(self.worked_day)
        said = self.employee.kw_overtime_warnings(self.worked_day, 1.0)
        self.assertEqual(len(said), 1)
        self.assertIn('2.0', said[0])
