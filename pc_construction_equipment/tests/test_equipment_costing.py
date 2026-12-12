"""Plant cost, from the register to the cost node.

The arithmetic is checkable by hand throughout. The owned excavator is
12.750 an hour, so 7.5 hours is 95.625 - a figure whose third decimal is
not zero, which would be 95.63 under two decimals and 95.625 under none,
so a rounding mistake cannot hide behind it. The hired crane is 85.333 a
day, chosen for the same reason.
"""
from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestEquipmentCosting(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = cls.env['account.analytic.account'].create(
            {'name': 'Equipment project', 'plan_id': plan.id})
        cls.project = cls.env['project.project'].create({
            'name': 'فيلا المعدات', 'account_id': analytic.id,
            'allow_timesheets': True})
        Node = cls.env['construction.cost.node']
        cls.node = Node.create({
            'code': 'EQ-N', 'name': "الحفر والأساسات",
            'node_type': 'zone', 'project_id': cls.project.id})
        cls.other_node = Node.create({
            'code': 'EQ-S', 'name': "الدور الأول",
            'node_type': 'zone', 'project_id': cls.project.id})
        cls.column = cls.env['account.analytic.line']._node_column()

        cls.hire_vendor = cls.env['res.partner'].create(
            {'name': 'شركة نواف لتأجير المعدات'})
        cls.excavator = cls.env['construction.equipment'].create({
            'code': 'EXC-02', 'name': "حفار كوماتسو",
            'category': 'excavator', 'ownership': 'owned',
            'billing_basis': 'hourly', 'internal_rate': 12.750,
            'plate_or_serial': 'PC200-99814'})
        cls.crane = cls.env['construction.equipment'].create({
            'code': 'CRN-01', 'name': "رافعة برجية",
            'category': 'crane', 'ownership': 'rented',
            'supplier_id': cls.hire_vendor.id,
            'billing_basis': 'daily', 'rental_rate': 85.333})
        cls.today = fields.Date.context_today(cls.env.user)

        cls.engineer = cls.env['res.users'].create({
            'name': 'مهندس الموقع', 'login': 'equipment.engineer.test',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref(
                    'pc_construction_equipment.group_equipment_operator').id,
            ])]})
        cls.plant_manager = cls.env['res.users'].create({
            'name': 'مدير المعدات', 'login': 'equipment.manager.test',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref(
                    'pc_construction_equipment.group_equipment_manager').id,
            ])]})

    def _log(self, lines=None, node=None, date=None):
        return self.env['construction.equipment.log'].create({
            'date': date or self.today,
            'project_id': self.project.id,
            'cost_node_id': (node or self.node).id,
            'line_ids': lines if lines is not None else [
                Command.create({'equipment_id': self.excavator.id,
                                'quantity_used': 7.5})],
        })

    def _node_actual(self, node):
        node.invalidate_recordset()
        return node.actual_own

    # --- the register --------------------------------------------------
    def test_an_owned_machine_is_priced_at_its_internal_rate(self):
        line = self._log().line_ids
        self.assertEqual(line.ownership, 'owned')
        self.assertEqual(line.rate_applied, 12.750)
        self.assertAlmostEqual(line.total_cost, 95.625, 3,
                               "7.5 x 12.750, three decimals")

    def test_a_hired_machine_is_priced_at_the_vendors_rate(self):
        log = self._log(lines=[Command.create({
            'equipment_id': self.crane.id, 'quantity_used': 3.0})])
        line = log.line_ids
        self.assertEqual(line.ownership, 'rented')
        self.assertEqual(line.billing_basis, 'daily')
        self.assertEqual(line.rate_applied, 85.333)
        self.assertAlmostEqual(line.total_cost, 255.999, 3, "3 x 85.333")

    def test_the_two_rates_do_not_fall_back_on_each_other(self):
        """An owned machine with no internal rate is unpriced, not charged
        at somebody's hire rate - and the sheet says so rather than
        inventing a figure nobody could trace."""
        bare = self.env['construction.equipment'].create({
            'code': 'GEN-07', 'name': "مولد", 'category': 'generator',
            'ownership': 'owned', 'billing_basis': 'daily',
            'rental_rate': 40.0})
        self.assertEqual(bare._unit_rate(), 0.0)
        self.assertFalse(bare._is_priced())
        log = self._log(lines=[Command.create({
            'equipment_id': bare.id, 'quantity_used': 1.0})])
        said = log._confirm_blockers()
        self.assertTrue(any('GEN-07' in line for line in said))
        with self.assertRaises(UserError):
            log.action_confirm()

    def test_a_hired_machine_needs_an_owner(self):
        with self.assertRaises(ValidationError):
            self.env['construction.equipment'].create({
                'code': 'LDR-09', 'name': "شيول", 'category': 'loader',
                'ownership': 'rented', 'billing_basis': 'daily',
                'rental_rate': 60.0})

    def test_a_negative_rate_is_refused(self):
        with self.assertRaises(ValidationError):
            self.excavator.internal_rate = -1.0

    def test_one_code_per_company(self):
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            with self.cr.savepoint():
                self.env['construction.equipment'].create({
                    'code': 'EXC-02', 'name': "حفار آخر",
                    'category': 'excavator', 'ownership': 'owned',
                    'billing_basis': 'hourly'})

    # --- what reaches the ledger ---------------------------------------
    def test_confirming_writes_one_analytic_line_carrying_the_node(self):
        log = self._log()
        log.action_confirm()
        self.assertEqual(log.state, 'confirmed')
        self.assertEqual(len(log.analytic_line_ids), 1)
        analytic = log.analytic_line_ids
        self.assertAlmostEqual(-analytic.amount, 95.625, 3)
        self.assertAlmostEqual(analytic.unit_amount, 7.5, 2)
        self.assertEqual(analytic[self.column],
                         self.node.analytic_account_id,
                         "written into the column the rollup reads")
        self.assertEqual(analytic.equipment_id, self.excavator)
        self.assertEqual(log.line_ids.analytic_line_id, analytic)

    def test_the_project_is_carried_analytically_not_as_a_timesheet(self):
        """hr_timesheet treats any analytic line with a project_id as a
        timesheet and refuses one without an employee, so the project
        reaches the line through its own plan's column instead."""
        log = self._log()
        log.action_confirm()
        analytic = log.analytic_line_ids
        self.assertFalse(analytic.project_id,
                         "a project_id here would force an employee on")
        account = self.project.account_id
        column = account.plan_id.root_id._column_name()
        self.assertEqual(analytic[column], account)
        self.assertEqual(analytic[self.column],
                         self.node.analytic_account_id,
                         "and the node keeps its own column")

    def test_the_analytic_line_carries_no_employee(self):
        """An operator written here would count as labour and as equipment
        both, and a node's breakdown would sum above its own total."""
        operator = self.env['hr.employee'].create({'name': 'مشغّل الحفار'})
        log = self._log(lines=[Command.create({
            'equipment_id': self.excavator.id, 'quantity_used': 8.0,
            'operator_id': operator.id})])
        log.action_confirm()
        self.assertEqual(log.line_ids.operator_id, operator,
                         "recorded on the sheet, where it is information")
        self.assertFalse(log.analytic_line_ids.employee_id,
                         "and not on the analytic line, where it is cost")

    def test_the_sheet_name_is_drawn_from_the_sequence_on_confirm(self):
        log = self._log()
        log.action_confirm()
        self.assertTrue(log.name.startswith('EQP/'))

    def test_a_line_may_sit_on_a_node_of_its_own(self):
        log = self._log(lines=[
            Command.create({'equipment_id': self.excavator.id,
                            'quantity_used': 4.0}),
            Command.create({'equipment_id': self.crane.id,
                            'quantity_used': 1.0,
                            'cost_node_id': self.other_node.id}),
        ])
        log.action_confirm()
        by_node = {line[self.column]: line
                   for line in log.analytic_line_ids}
        self.assertIn(self.node.analytic_account_id, by_node)
        self.assertIn(self.other_node.analytic_account_id, by_node)

    # --- the node's breakdown -------------------------------------------
    def test_the_node_reads_plant_beside_its_total(self):
        log = self._log(lines=[
            Command.create({'equipment_id': self.excavator.id,
                            'quantity_used': 7.5}),
            Command.create({'equipment_id': self.crane.id,
                            'quantity_used': 2.0}),
        ])
        log.action_confirm()
        self.node.invalidate_recordset()
        expected = round(7.5 * 12.750, 3) + round(2.0 * 85.333, 3)
        self.assertAlmostEqual(self.node.actual_equipment, expected, 3)
        self.assertAlmostEqual(self.node.actual_own, expected, 3,
                               "the same lines the total reads")
        self.assertAlmostEqual(self.node.equipment_percent, 100.0, 2)

    def test_owned_and_hired_plant_are_read_apart(self):
        """The hired figure is what a supplier's invoice is checked against,
        and the total is not."""
        log = self._log(lines=[
            Command.create({'equipment_id': self.excavator.id,
                            'quantity_used': 7.5}),
            Command.create({'equipment_id': self.crane.id,
                            'quantity_used': 2.0}),
        ])
        log.action_confirm()
        self.node.invalidate_recordset()
        self.assertAlmostEqual(self.node.owned_equipment_cost, 95.625, 3)
        self.assertAlmostEqual(self.node.rented_equipment_cost, 170.666, 3)

    def test_hours_and_days_are_not_added_together(self):
        """One hour of a breaker and one day of a crane are two units; a
        total of 2 over them would be a number with no meaning."""
        log = self._log(lines=[
            Command.create({'equipment_id': self.excavator.id,
                            'quantity_used': 7.5}),
            Command.create({'equipment_id': self.crane.id,
                            'quantity_used': 2.0}),
        ])
        log.action_confirm()
        self.node.invalidate_recordset()
        self.assertAlmostEqual(self.node.actual_equipment_hours, 7.5, 2)
        self.assertAlmostEqual(self.node.actual_equipment_days, 2.0, 2)

    def test_a_node_with_no_plant_reads_zero_not_the_total(self):
        self.node.invalidate_recordset()
        self.assertEqual(self.node.actual_equipment, 0.0)
        self.assertEqual(self.node.equipment_percent, 0.0)

    # --- freezing the figure ---------------------------------------------
    def test_a_confirmed_sheet_keeps_the_rate_it_was_costed_at(self):
        """A hire renegotiated in March does not re-price February - and
        the figure must not become zero either, which is what a stored
        compute that skips a record writes."""
        log = self._log()
        log.action_confirm()
        self.excavator.internal_rate = 20.0
        log.line_ids.invalidate_recordset()
        self.assertAlmostEqual(log.line_ids.total_cost, 95.625, 3)
        self.assertAlmostEqual(log.line_ids.rate_applied, 12.750, 3)
        self.assertAlmostEqual(log.total_cost, 95.625, 3)

    def test_a_draft_sheet_follows_a_rate_change(self):
        log = self._log()
        self.excavator.internal_rate = 20.0
        log.line_ids.invalidate_recordset()
        self.assertAlmostEqual(log.line_ids.total_cost, 150.0, 3)

    # --- cancelling -------------------------------------------------------
    def test_cancelling_takes_the_cost_off_the_job(self):
        log = self._log()
        log.action_confirm()
        self.assertAlmostEqual(self._node_actual(self.node), 95.625, 3)
        log.action_cancel()
        self.assertEqual(log.state, 'cancel')
        self.assertFalse(log.analytic_line_ids)
        self.assertAlmostEqual(self._node_actual(self.node), 0.0, 3,
                               "a cancelled sheet whose cost stays is a "
                               "document that says it never happened and a "
                               "figure that says otherwise")

    def test_a_sheet_that_wrote_lines_is_not_reset_to_draft(self):
        log = self._log()
        log.action_confirm()
        with self.assertRaises(UserError):
            log.action_draft()

    def test_a_cancelled_sheet_may_be_reset(self):
        log = self._log()
        log.action_confirm()
        log.action_cancel()
        log.action_draft()
        self.assertEqual(log.state, 'draft')

    # --- the refusals -----------------------------------------------------
    def test_an_empty_sheet_is_refused(self):
        log = self._log(lines=[])
        self.assertTrue(log._confirm_blockers())
        with self.assertRaises(UserError):
            log.action_confirm()

    def test_a_machine_with_no_quantity_is_refused(self):
        log = self._log(lines=[Command.create({
            'equipment_id': self.excavator.id, 'quantity_used': 0.0})])
        said = log._confirm_blockers()
        self.assertTrue(any('EXC-02' in line for line in said))

    def test_a_machine_in_maintenance_is_refused(self):
        self.excavator.action_set_maintenance()
        log = self._log()
        said = log._confirm_blockers()
        self.assertTrue(any('EXC-02' in line for line in said))

    def test_a_sheet_with_no_node_anywhere_is_refused(self):
        log = self.env['construction.equipment.log'].create({
            'date': self.today, 'project_id': self.project.id,
            'line_ids': [Command.create({
                'equipment_id': self.excavator.id, 'quantity_used': 1.0})]})
        self.assertTrue(log._confirm_blockers())

    def test_a_sheet_dated_ahead_is_refused(self):
        with self.assertRaises(ValidationError):
            self._log(date=self.today + timedelta(days=1))

    def test_a_node_from_another_project_is_refused(self):
        other = self.env['project.project'].create({'name': 'مشروع آخر'})
        with self.assertRaises(ValidationError):
            self.env['construction.equipment.log'].create({
                'date': self.today, 'project_id': other.id,
                'cost_node_id': self.node.id})

    def test_one_machine_per_sheet(self):
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            with self.cr.savepoint():
                self._log(lines=[
                    Command.create({'equipment_id': self.excavator.id,
                                    'quantity_used': 4.0}),
                    Command.create({'equipment_id': self.excavator.id,
                                    'quantity_used': 3.0}),
                ])

    def test_a_negative_quantity_is_refused(self):
        with self.assertRaises(ValidationError):
            self._log(lines=[Command.create({
                'equipment_id': self.excavator.id, 'quantity_used': -2.0})])

    # --- the day that cannot be split -------------------------------------
    def test_a_daily_machine_may_not_be_booked_twice_on_one_day(self):
        """Hours divide across zones; a day does not, and booking one twice
        charges the job two days for one."""
        first = self._log(lines=[Command.create({
            'equipment_id': self.crane.id, 'quantity_used': 1.0})])
        first.action_confirm()
        second = self._log(lines=[Command.create({
            'equipment_id': self.crane.id, 'quantity_used': 1.0})],
            node=self.other_node)
        said = second._confirm_blockers()
        self.assertTrue(any('CRN-01' in line for line in said))
        with self.assertRaises(UserError):
            second.action_confirm()

    def test_an_hourly_machine_may_be_split_across_zones(self):
        first = self._log(lines=[Command.create({
            'equipment_id': self.excavator.id, 'quantity_used': 4.0})])
        first.action_confirm()
        second = self._log(lines=[Command.create({
            'equipment_id': self.excavator.id, 'quantity_used': 4.0})],
            node=self.other_node)
        self.assertFalse(second._confirm_blockers())
        second.action_confirm()
        self.node.invalidate_recordset()
        self.other_node.invalidate_recordset()
        self.assertAlmostEqual(self.node.actual_equipment, 51.0, 3)
        self.assertAlmostEqual(self.other_node.actual_equipment, 51.0, 3)

    def test_a_cancelled_sheet_does_not_block_the_day(self):
        first = self._log(lines=[Command.create({
            'equipment_id': self.crane.id, 'quantity_used': 1.0})])
        first.action_confirm()
        first.action_cancel()
        second = self._log(lines=[Command.create({
            'equipment_id': self.crane.id, 'quantity_used': 1.0})],
            node=self.other_node)
        self.assertFalse(second._confirm_blockers())

    def test_the_double_booking_guard_reads_through_for_any_user(self):
        """A guard that answers "not booked" because this reader cannot see
        the other sheet is worse than no guard."""
        first = self._log(lines=[Command.create({
            'equipment_id': self.crane.id, 'quantity_used': 1.0})])
        first.action_confirm()
        second = self._log(lines=[Command.create({
            'equipment_id': self.crane.id, 'quantity_used': 1.0})],
            node=self.other_node)
        said = second.with_user(self.engineer)._confirm_blockers()
        self.assertTrue(any('CRN-01' in line for line in said))

    # --- what is said rather than refused ---------------------------------
    def test_more_than_a_days_worth_of_hours_is_said_out_loud(self):
        log = self._log(lines=[Command.create({
            'equipment_id': self.excavator.id, 'quantity_used': 26.0})])
        self.assertTrue(any('EXC-02' in line for line in log._warnings()))
        log.action_confirm()
        self.assertEqual(log.state, 'confirmed', "said, not refused")

    def test_the_hired_share_is_named_for_invoice_checking(self):
        log = self._log(lines=[Command.create({
            'equipment_id': self.crane.id, 'quantity_used': 2.0})])
        self.assertTrue(log._warnings())
