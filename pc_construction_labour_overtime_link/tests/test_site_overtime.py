"""The overtime premium on a crew sheet, and where it ends up.

The arithmetic is checkable by hand. The mason costs 1.375 an hour, so
eight ordinary hours are 11.000 and two overtime hours after the official
hours are 2 x 1.375 x 1.25 = 3.4375, which in a currency of three decimals
is 3.438. The same two hours on the weekly rest day are 4.125, and on an
Eid 5.500. A sheet that priced them at 2.750 - the plain rate, which is
what it did before this module - is low by a quarter to a full hour's pay
per man per day, which on forty men is a figure the job never sees.
"""
from datetime import date, datetime

from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestSiteOvertime(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = cls.env['account.analytic.account'].create(
            {'name': 'Overtime project', 'plan_id': plan.id})
        cls.project = cls.env['project.project'].create({
            'name': 'فيلا الساعات الإضافية', 'account_id': analytic.id,
            'allow_timesheets': True})
        cls.task = cls.env['project.task'].create(
            {'name': 'صبّ السقف', 'project_id': cls.project.id})
        cls.node = cls.env['construction.cost.node'].create({
            'code': 'OT-N', 'name': "الدور الأول", 'node_type': 'zone',
            'project_id': cls.project.id})

        # Sunday to Thursday worked: Friday and Saturday are rest days.
        cls.calendar = cls.env['resource.calendar'].create({
            'name': 'أسبوع الموقع',
            'hours_per_day': 8.0,
            'attendance_ids': [Command.create({
                'dayofweek': day, 'hour_from': 7.0, 'hour_to': 15.0,
            }) for day in ('6', '0', '1', '2', '3')],
        })
        cls.mason = cls.env['hr.employee'].create({
            'name': 'عبدالله كريم', 'site_trade': 'mason',
            'site_hourly_rate': 1.375, 'tz': 'Asia/Kuwait',
            'resource_calendar_id': cls.calendar.id})

        cls.working_day = date(2026, 2, 25)    # a Wednesday
        cls.rest_day = date(2026, 2, 27)       # a Friday

    def _sheet(self, day, hours=8.0, overtime=2.0, employee=None):
        return self.env['construction.daily.labour'].create({
            'date': day,
            'project_id': self.project.id,
            'task_id': self.task.id,
            'cost_node_id': self.node.id,
            'line_ids': [Command.create({
                'employee_id': (employee or self.mason).id,
                'hours': hours, 'overtime_hours': overtime})],
        })

    def _holiday(self, day):
        return self.env['resource.calendar.leaves'].create({
            'name': 'عطلة رسمية', 'company_id': self.company.id,
            'date_from': datetime.combine(day, datetime.min.time()),
            'date_to': datetime.combine(day, datetime.max.time()),
        })

    # --- the draft estimate -------------------------------------------
    def test_after_hours_overtime_carries_the_quarter(self):
        line = self._sheet(self.working_day).line_ids
        self.assertEqual(line._overtime_multiplier(), 1.25)
        self.assertAlmostEqual(line.cost, 14.438, 3,
                               "8 x 1.375 + 2 x 1.375 x 1.25")

    def test_rest_day_overtime_carries_the_half(self):
        line = self._sheet(self.rest_day).line_ids
        self.assertEqual(line._overtime_multiplier(), 1.50)
        self.assertAlmostEqual(line.cost, 15.125, 3,
                               "8 x 1.375 + 2 x 1.375 x 1.50")

    def test_a_public_holiday_doubles_the_hour(self):
        self._holiday(self.working_day)
        line = self._sheet(self.working_day).line_ids
        self.assertEqual(line._overtime_multiplier(), 2.00)
        self.assertAlmostEqual(line.cost, 16.500, 3,
                               "8 x 1.375 + 2 x 1.375 x 2.00")

    def test_a_sheet_with_no_overtime_is_unchanged(self):
        line = self._sheet(self.working_day, overtime=0.0).line_ids
        self.assertAlmostEqual(line.cost, 11.000, 3)

    # --- what reaches the ledger ---------------------------------------
    def test_the_premium_reaches_the_timesheet_and_the_node(self):
        """Through Odoo's own costing, so the node needs no telling."""
        sheet = self._sheet(self.rest_day)
        sheet.action_confirm()
        ordinary = sheet.timesheet_ids.filtered(lambda t: not t.is_site_overtime)
        overtime = sheet.timesheet_ids.filtered('is_site_overtime')
        self.assertEqual(len(overtime), 1, "overtime is a line of its own")
        self.assertAlmostEqual(-ordinary.amount, 11.000, 3)
        self.assertAlmostEqual(-overtime.amount, 4.125, 3,
                               "2 x 1.375 x 1.50")
        self.assertAlmostEqual(overtime.labour_cost_kwd, 4.125, 3,
                               "the same figure the other way up")
        self.node.invalidate_recordset()
        self.assertAlmostEqual(self.node.actual_labour, 15.125, 3,
                               "the node reads the premium without being "
                               "told overtime exists")

    def test_a_confirmed_sheet_keeps_what_it_was_costed_at(self):
        """A rate agreed later must not re-price a day already costed."""
        sheet = self._sheet(self.rest_day)
        sheet.action_confirm()
        self.mason.site_hourly_rate = 2.000
        sheet.line_ids.invalidate_recordset()
        self.assertAlmostEqual(sheet.line_ids.cost, 15.125, 3)

    # --- what the sheet says before it is confirmed ---------------------
    def test_the_rate_is_said_once_for_the_men_it_covers(self):
        other = self.env['hr.employee'].create({
            'name': 'نواف سالم', 'site_trade': 'helper',
            'site_hourly_rate': 0.750, 'tz': 'Asia/Kuwait',
            'resource_calendar_id': self.calendar.id})
        sheet = self._sheet(self.rest_day)
        sheet.write({'line_ids': [Command.create({
            'employee_id': other.id, 'hours': 8.0, 'overtime_hours': 1.0})]})
        said = sheet._overtime_notes()
        self.assertEqual(len(said), 1, "one rate, one sentence")
        self.assertIn('1.5', said[0])
        self.assertIn('2', said[0], "the two men it covers")

    def test_two_rates_on_one_sheet_are_said_separately(self):
        """A man on the office week and a man on the site week differ."""
        office = self.env['resource.calendar'].create({
            'name': 'أسبوع المكتب', 'hours_per_day': 8.0,
            'attendance_ids': [Command.create({
                'dayofweek': day, 'hour_from': 8.0, 'hour_to': 16.0,
            }) for day in ('6', '0', '1', '2', '3', '4')],   # Friday worked
        })
        clerk = self.env['hr.employee'].create({
            'name': 'موظف المكتب', 'site_hourly_rate': 1.0,
            'tz': 'Asia/Kuwait', 'resource_calendar_id': office.id})
        sheet = self._sheet(self.rest_day)
        sheet.write({'line_ids': [Command.create({
            'employee_id': clerk.id, 'hours': 8.0, 'overtime_hours': 2.0})]})
        self.assertEqual(sheet.line_ids.filtered(
            lambda l: l.employee_id == clerk)._overtime_multiplier(), 1.25)
        self.assertEqual(len(sheet._overtime_notes()), 2)

    def test_more_than_two_overtime_hours_names_the_man(self):
        sheet = self._sheet(self.working_day, overtime=5.0)
        said = sheet._overtime_notes()
        breaches = [line for line in said if '69' in line]
        self.assertEqual(len(breaches), 1)
        self.assertIn(self.mason.name, breaches[0])

    def test_nothing_is_said_about_a_sheet_with_no_overtime(self):
        sheet = self._sheet(self.working_day, overtime=0.0)
        self.assertFalse(sheet._overtime_notes())
        self.assertFalse(sheet.overtime_notes)

    def test_the_overtime_hours_are_totalled_beside_the_ordinary_ones(self):
        sheet = self._sheet(self.working_day)
        self.assertAlmostEqual(sheet.total_hours, 8.0, 2)
        self.assertAlmostEqual(sheet.total_overtime_hours, 2.0, 2)
