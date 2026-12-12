"""Site hours, priced at the site's rate, landing on the right cost node.

The arithmetic is checkable by hand throughout: 7.5 hours at 1.375 is
10.3125, which in a currency of three decimals is 10.313 - a figure that
would be 10.31 under two decimals and 10.3125 under none, so a rounding
mistake cannot hide behind it.
"""

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestLabourCosting(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.currency = cls.env.company.currency_id
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = cls.env['account.analytic.account'].create(
            {'name': 'Labour project', 'plan_id': plan.id})
        cls.project = cls.env['project.project'].create({
            'name': 'فيلا العمالة', 'account_id': analytic.id,
            'allow_timesheets': True})
        cls.task = cls.env['project.task'].create(
            {'name': 'صبّ الأساسات', 'project_id': cls.project.id})
        Node = cls.env['construction.cost.node']
        cls.node = Node.create({
            'code': 'LAB-N', 'name': "الواجهة الشمالية",
            'node_type': 'zone', 'project_id': cls.project.id})
        cls.other_node = Node.create({
            'code': 'LAB-S', 'name': "الواجهة الجنوبية",
            'node_type': 'zone', 'project_id': cls.project.id})
        cls.column = Node._analytic_column()

        # a mason at 1.375 per hour and a helper with no site rate at all,
        # whose HR cost must be used rather than nothing
        cls.mason = cls.env['hr.employee'].create({
            'name': 'عبدالله كريم', 'site_trade': 'mason',
            'site_hourly_rate': 1.375})
        cls.helper = cls.env['hr.employee'].create({
            'name': 'نواف سالم', 'site_trade': 'helper',
            'hourly_cost': 0.750})
        cls.timekeeper = cls.env['res.users'].create({
            'name': 'أمين الوقت', 'login': 'labour.timekeeper.test',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref('pc_construction_labour.group_labour_timekeeper').id,
                cls.env.ref('hr_timesheet.group_hr_timesheet_user').id])]})

    # ------------------------------------------------------------------
    def _sheet(self, lines=None, node=None, date=None):
        return self.env['construction.daily.labour'].create({
            'date': date or fields.Date.context_today(self.env.user),
            'project_id': self.project.id,
            'task_id': self.task.id,
            'cost_node_id': (node or self.node).id,
            'line_ids': lines if lines is not None else [
                Command.create({'employee_id': self.mason.id, 'hours': 7.5})],
        })

    def _node_actual(self, node):
        node.invalidate_recordset()
        return node.actual_own

    # --- the rate ------------------------------------------------------
    def test_the_site_rate_prices_the_hour(self):
        sheet = self._sheet()
        line = sheet.line_ids[0]
        self.assertEqual(line.rate, 1.375, "the mason's site rate")
        self.assertAlmostEqual(line.cost, 10.313, 3,
                               "7.5 x 1.375 = 10.3125, three decimals")

    def test_an_employee_with_no_site_rate_falls_back_to_hr(self):
        """Nothing silently becomes free."""
        sheet = self._sheet(lines=[
            Command.create({'employee_id': self.helper.id, 'hours': 8.0})])
        self.assertEqual(sheet.line_ids[0].rate, 0.750,
                         "the HR hourly cost, since no site rate is set")
        self.assertAlmostEqual(sheet.line_ids[0].cost, 6.0, 3)

    def test_the_rate_is_frozen_once_confirmed(self):
        sheet = self._sheet()
        sheet.action_confirm()
        self.mason.site_hourly_rate = 2.500      # a rise agreed later
        sheet.line_ids.invalidate_recordset()
        self.assertEqual(sheet.line_ids[0].rate, 1.375,
                         "a rise does not re-price hours already costed")
        self.assertAlmostEqual(sheet.line_ids[0].cost, 10.313, 3)

    # --- the rollup ----------------------------------------------------
    def test_confirming_puts_the_cost_on_the_node(self):
        """The claim this module exists for, in KWD at three decimals."""
        before = self._node_actual(self.node)
        sheet = self._sheet()
        sheet.action_confirm()

        self.assertEqual(sheet.state, 'confirmed')
        self.assertEqual(len(sheet.timesheet_ids), 1)
        timesheet = sheet.timesheet_ids
        self.assertEqual(timesheet.employee_id, self.mason)
        self.assertEqual(timesheet.unit_amount, 7.5)
        self.assertEqual(timesheet.cost_node_id, self.node)
        self.assertEqual(timesheet[self.column], self.node.analytic_account_id,
                         "written into the column the node's rollup reads")
        self.assertAlmostEqual(timesheet.amount, -10.313, 3,
                               "Odoo priced it from the site rate")
        self.assertAlmostEqual(timesheet.labour_cost_kwd, 10.313, 3,
                               "and the readable figure agrees with it")
        self.assertAlmostEqual(self._node_actual(self.node) - before, 10.313, 3,
                               "the node consumed it")

    def test_the_node_reports_labour_apart_from_the_total(self):
        sheet = self._sheet()
        sheet.action_confirm()
        self.node.invalidate_recordset()
        self.assertAlmostEqual(self.node.actual_labour, 10.313, 3)
        self.assertAlmostEqual(self.node.actual_labour_hours, 7.5, 2)
        self.assertAlmostEqual(self.node.actual_labour, self.node.actual_own, 3,
                               "with only labour on it, the two agree")

    def test_a_line_can_leave_the_sheet_s_node_for_another(self):
        sheet = self._sheet(lines=[
            Command.create({'employee_id': self.mason.id, 'hours': 4.0}),
            Command.create({'employee_id': self.helper.id, 'hours': 4.0,
                            'cost_node_id': self.other_node.id}),
        ])
        sheet.action_confirm()
        by_node = {t.cost_node_id: t for t in sheet.timesheet_ids}
        self.assertEqual(set(by_node), {self.node, self.other_node})
        self.node.invalidate_recordset()
        self.other_node.invalidate_recordset()
        self.assertAlmostEqual(self.node.actual_labour, 4.0 * 1.375, 3)
        self.assertAlmostEqual(self.other_node.actual_labour, 4.0 * 0.750, 3)

    def test_overtime_is_its_own_line(self):
        sheet = self._sheet(lines=[Command.create({
            'employee_id': self.mason.id, 'hours': 8.0,
            'overtime_hours': 2.0})])
        sheet.action_confirm()
        self.assertEqual(len(sheet.timesheet_ids), 2,
                         "the site pays overtime differently and reads it apart")
        self.assertAlmostEqual(sum(sheet.timesheet_ids.mapped('unit_amount')),
                               10.0, 2)
        # The premium is not this module's claim: the multiplier is a hook
        # that returns one here and Article 64's rate once
        # pc_construction_labour_overtime_link is installed. Asserting the plain
        # 10 x 1.375 would make this test fail the moment the hook is
        # filled, which is the wrong thing to notice - what this module
        # promises is that the overtime hours are a line of their own and
        # that all ten hours reach the node.
        premium = sheet.line_ids._overtime_multiplier()
        self.node.invalidate_recordset()
        # rounded per line, the way the ledger stores them
        self.assertAlmostEqual(
            self.node.actual_labour,
            round(8.0 * 1.375, 3) + round(2.0 * 1.375 * premium, 3), 3)

    def test_three_decimals_survive_a_crew_of_fourteen(self):
        """Rounding each line, not the total, is where fils go missing."""
        crew = self.env['hr.employee'].create([
            {'name': 'عامل %s' % n, 'site_trade': 'helper',
             'site_hourly_rate': 0.333} for n in range(14)])
        sheet = self._sheet(lines=[
            Command.create({'employee_id': e.id, 'hours': 7.5}) for e in crew])
        sheet.action_confirm()
        expected = round(7.5 * 0.333, 3) * 14          # 2.498 x 14
        self.node.invalidate_recordset()
        self.assertAlmostEqual(self.node.actual_labour, expected, 3)
        self.assertAlmostEqual(sheet.total_cost, expected, 3,
                               "the sheet and the node agree to the fils")

    # --- what the screen says before the press -------------------------
    def test_a_sheet_with_no_task_is_refused_and_says_so(self):
        sheet = self.env['construction.daily.labour'].create({
            'date': fields.Date.context_today(self.env.user),
            'project_id': self.project.id,
            'cost_node_id': self.node.id,
            'line_ids': [Command.create({'employee_id': self.mason.id,
                                         'hours': 8.0})]})
        self.assertTrue(sheet._confirm_blockers())
        self.assertTrue(sheet.confirm_blockers, "the banner carries it")
        with self.assertRaises(UserError):
            sheet.action_confirm()

    def test_an_empty_sheet_is_refused(self):
        sheet = self._sheet(lines=[])
        self.assertTrue(sheet._confirm_blockers())
        with self.assertRaises(UserError):
            sheet.action_confirm()

    def test_a_man_with_no_rate_anywhere_is_named_before_the_press(self):
        unpriced = self.env['hr.employee'].create({'name': 'بلا سعر'})
        sheet = self._sheet(lines=[
            Command.create({'employee_id': unpriced.id, 'hours': 8.0})])
        blockers = sheet._confirm_blockers()
        self.assertTrue(any('بلا سعر' in b for b in blockers),
                        "he is named, because his hours would cost nothing")

    def test_a_sheet_cannot_be_written_for_tomorrow(self):
        with self.assertRaises(ValidationError):
            self._sheet(date=fields.Date.add(
                fields.Date.context_today(self.env.user), days=1))

    def test_the_same_man_is_not_entered_twice(self):
        with self.assertRaises(Exception):
            self._sheet(lines=[
                Command.create({'employee_id': self.mason.id, 'hours': 4.0}),
                Command.create({'employee_id': self.mason.id, 'hours': 4.0}),
            ]).flush_recordset()

    def test_a_day_longer_than_a_day_is_refused(self):
        with self.assertRaises(ValidationError):
            self._sheet(lines=[Command.create({
                'employee_id': self.mason.id, 'hours': 20.0,
                'overtime_hours': 6.0})])

    # --- cancelling takes the cost with it -----------------------------
    def test_cancelling_lifts_the_cost_off_the_job(self):
        """A cancelled sheet whose hours stay on the job is the fault this
        codebase keeps finding."""
        before = self._node_actual(self.node)
        sheet = self._sheet()
        sheet.action_confirm()
        self.assertAlmostEqual(self._node_actual(self.node) - before, 10.313, 3)

        sheet.action_cancel()
        self.assertEqual(sheet.state, 'cancel')
        self.assertFalse(sheet.timesheet_ids, "its hours are gone")
        self.assertAlmostEqual(self._node_actual(self.node), before, 3,
                               "and so is their cost")

    def test_a_confirmed_sheet_does_not_go_back_to_draft(self):
        sheet = self._sheet()
        sheet.action_confirm()
        with self.assertRaises(UserError):
            sheet.action_draft()
        self.assertEqual(sheet.state, 'confirmed')

    def test_a_cancelled_sheet_can_be_redrafted(self):
        sheet = self._sheet()
        sheet.action_confirm()
        sheet.action_cancel()
        sheet.action_draft()
        self.assertEqual(sheet.state, 'draft')

    def test_it_draws_a_number_when_it_is_confirmed(self):
        sheet = self._sheet()
        self.assertIn(sheet.name, ('جديد', '/', 'New'))
        sheet.action_confirm()
        self.assertTrue(sheet.name.startswith('LAB/'), sheet.name)

    # --- the node belongs to the project -------------------------------
    def test_a_node_from_another_project_is_refused(self):
        other_project = self.env['project.project'].create(
            {'name': 'مشروع آخر'})
        stray = self.env['construction.cost.node'].create({
            'code': 'OTH', 'name': "عقدة غريبة", 'node_type': 'zone',
            'project_id': other_project.id})
        sheet = self._sheet()
        sheet.action_confirm()
        with self.assertRaises(ValidationError):
            sheet.timesheet_ids[0].cost_node_id = stray

    # --- a timesheet typed by hand still works -------------------------
    def test_a_hand_typed_timesheet_reaches_the_node_too(self):
        """The crew sheet is a convenience, not the only way in."""
        line = self.env['account.analytic.line'].create({
            'name': 'ساعة مكتوبة باليد',
            'date': fields.Date.context_today(self.env.user),
            'project_id': self.project.id, 'task_id': self.task.id,
            'employee_id': self.mason.id, 'unit_amount': 2.0,
            'cost_node_id': self.node.id})
        self.assertEqual(line[self.column], self.node.analytic_account_id)
        self.assertAlmostEqual(line.amount, -2.75, 3)
        self.node.invalidate_recordset()
        self.assertAlmostEqual(self.node.actual_labour, 2.75, 3)
