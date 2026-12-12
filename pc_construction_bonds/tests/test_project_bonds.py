"""Guarantees and policies: the amount, the date, and who may end one.

The arithmetic is checkable by hand. A 5% performance bond on a contract
of 1,234,567.890 is 61,728.395 - a figure whose third decimal is not zero,
so a bond stored at two decimals would be 5 fils short and the percentage
read back off it would not be 5.00.
"""
from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestProjectBonds(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = cls.env['account.analytic.account'].create(
            {'name': 'Bonds project', 'plan_id': plan.id})
        cls.project = cls.env['project.project'].create({
            'name': 'فيلا الكفالات', 'account_id': analytic.id})
        cls.owner = cls.env['res.partner'].create({'name': 'وزارة الأشغال'})
        cls.subcontractor = cls.env['res.partner'].create(
            {'name': 'مؤسسة نواف للتكييف'})
        cls.contract = cls.env['construction.contract'].create({
            'name': 'CON/BOND/01',
            'project_id': cls.project.id,
            'analytic_account_id': analytic.id,
            'partner_id': cls.owner.id,
            'contract_value': 1234567.890,
        })
        cls.today = fields.Date.context_today(cls.env.user)

        cls.recorder = cls.env['res.users'].create({
            'name': 'موظف الكفالات', 'login': 'bonds.recorder.test',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref('pc_construction_bonds.group_bonds_user').id])]})
        cls.treasurer = cls.env['res.users'].create({
            'name': 'أمين الصندوق', 'login': 'bonds.treasurer.test',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref(
                    'pc_construction_bonds.group_bonds_finance').id])]})

    def _bond(self, name, **vals):
        values = {
            'name': name,
            'contract_id': self.contract.id,
            'partner_id': self.owner.id,
            'issuing_bank': 'KFH',
            'guarantee_type': 'performance',
            'direction': 'issued',
            'amount': 61728.395,
            'issue_date': self.today,
            'expiry_date': self.today + timedelta(days=365),
        }
        values.update(vals)
        return self.env['construction.bank.guarantee'].create(values)

    def _policy(self, name='POL/TEST/1', **vals):
        values = {
            'name': name,
            'contract_id': self.contract.id,
            'insurer_name': 'الخليج للتأمين',
            'policy_type': 'car',
            'insured_amount': 1234567.890,
            'premium_amount': 4321.125,
            'start_date': self.today,
            'expiry_date': self.today + timedelta(days=365),
        }
        values.update(vals)
        return self.env['construction.project.insurance'].create(values)

    # --- the amount and the percentage read off it ---------------------
    def test_a_guarantee_keeps_its_third_decimal(self):
        bond = self._bond('LG/2026/0001')
        self.assertAlmostEqual(bond.amount, 61728.395, 3)

    def test_the_percentage_is_read_from_the_amount(self):
        """Not typed: two numbers for one fact eventually disagree."""
        bond = self._bond('LG/2026/0002')
        self.assertAlmostEqual(bond.percentage, 5.0, 2,
                               "61,728.395 of 1,234,567.890")

    def test_a_bond_keyed_ten_times_too_large_is_visible(self):
        bond = self._bond('LG/2026/0003', amount=617283.95)
        self.assertAlmostEqual(bond.percentage, 50.0, 2)

    def test_the_percentage_follows_the_contract_value(self):
        """A variation that raises the contract makes the same bond a
        smaller share of it, and the register should say so without being
        touched. The contract value is constrained positive, so the
        division-by-zero branch in the compute is defensive only."""
        bond = self._bond('LG/2026/0004')
        self.assertAlmostEqual(bond.percentage, 5.0, 2)
        self.contract.contract_value = 2469135.780
        bond.invalidate_recordset()
        self.assertAlmostEqual(bond.percentage, 2.5, 2)

    # --- the effective expiry ------------------------------------------
    def test_the_expiry_everything_reads_is_the_original_one(self):
        bond = self._bond('LG/2026/0005')
        self.assertEqual(bond.expiry_effective, bond.expiry_date)

    def test_an_extension_moves_the_effective_expiry(self):
        """The date and the state cannot disagree, because one follows."""
        bond = self._bond('LG/2026/0006')
        bond.action_activate()
        later = bond.expiry_date + timedelta(days=180)
        bond.extended_until = later
        bond.action_extend()
        self.assertEqual(bond.state, 'extended')
        self.assertEqual(bond.expiry_effective, later)
        self.assertEqual(bond.days_to_expiry, (later - self.today).days)

    def test_an_extension_may_not_shorten_the_guarantee(self):
        bond = self._bond('LG/2026/0007')
        with self.assertRaises(ValidationError):
            bond.extended_until = bond.expiry_date - timedelta(days=30)

    def test_an_extension_with_no_date_is_refused(self):
        bond = self._bond('LG/2026/0008')
        bond.action_activate()
        with self.assertRaises(UserError):
            bond.action_extend()

    def test_a_guarantee_may_not_expire_before_it_is_issued(self):
        with self.assertRaises(ValidationError):
            self._bond('LG/2026/0009',
                       expiry_date=self.today - timedelta(days=1))

    # --- the cash margin -----------------------------------------------
    def test_the_margin_may_not_exceed_the_face_value(self):
        with self.assertRaises(ValidationError):
            self._bond('LG/2026/0010', cash_margin_amount=70000.0)

    def test_a_negative_amount_is_refused(self):
        with self.assertRaises(ValidationError):
            self._bond('LG/2026/0011', amount=-100.0)

    def test_the_contract_totals_only_count_what_is_in_force(self):
        live = self._bond('LG/2026/0012', cash_margin_amount=6172.840)
        live.action_activate()
        drafted = self._bond('LG/2026/0013', amount=1000.0,
                             cash_margin_amount=100.0)
        released = self._bond('LG/2026/0014', amount=2000.0,
                              cash_margin_amount=200.0)
        released.action_activate()
        released.action_release()
        self.contract.invalidate_recordset()
        self.assertAlmostEqual(self.contract.total_issued_lg, 61728.395, 3,
                               "the draft and the released one are not "
                               "outstanding")
        self.assertAlmostEqual(self.contract.total_cash_margin, 6172.840, 3)
        self.assertEqual(self.contract.guarantee_count, 3)
        self.assertTrue(drafted.state == 'draft')

    def test_issued_and_received_guarantees_are_not_netted(self):
        """One is an obligation and one is a protection."""
        ours = self._bond('LG/2026/0015', amount=50000.0)
        ours.action_activate()
        theirs = self._bond('LG/2026/0016', direction='received',
                            partner_id=self.subcontractor.id, amount=12000.0)
        theirs.action_activate()
        self.contract.invalidate_recordset()
        self.assertAlmostEqual(self.contract.total_issued_lg, 50000.0, 3)
        self.assertAlmostEqual(self.contract.total_received_lg, 12000.0, 3)

    def test_the_project_reads_the_same_position(self):
        bond = self._bond('LG/2026/0017', cash_margin_amount=6172.840)
        bond.action_activate()
        self.project.invalidate_recordset()
        self.assertAlmostEqual(self.project.total_cash_margin, 6172.840, 3)
        self.assertEqual(self.project.guarantee_count, 1)

    # --- who may end one ------------------------------------------------
    def test_a_recorder_may_file_a_guarantee_but_not_release_it(self):
        bond = self._bond('LG/2026/0018')
        bond.action_activate()
        as_recorder = bond.with_user(self.recorder)
        blockers = as_recorder._release_blockers()
        self.assertTrue(blockers, "the screen says it before the press")
        with self.assertRaises(UserError):
            as_recorder.action_release()

    def test_the_treasurer_releases_it(self):
        bond = self._bond('LG/2026/0019', cash_margin_amount=6172.840)
        bond.action_activate()
        as_treasurer = bond.with_user(self.treasurer)
        self.assertFalse(as_treasurer._release_blockers())
        as_treasurer.action_release()
        self.assertEqual(bond.state, 'released')
        self.assertEqual(bond.release_date, self.today)

    def test_a_release_is_not_repeated(self):
        bond = self._bond('LG/2026/0020')
        bond.action_activate()
        bond.action_release()
        with self.assertRaises(UserError):
            bond.action_release()

    def test_a_closed_guarantee_is_not_reopened(self):
        bond = self._bond('LG/2026/0021')
        bond.action_activate()
        bond.action_release()
        with self.assertRaises(UserError):
            bond.action_draft()

    def test_a_liquidation_says_why(self):
        bond = self._bond('LG/2026/0022')
        bond.action_activate()
        with self.assertRaises(UserError):
            bond.action_liquidate()
        bond.liquidation_reason = "تأخّر الإنجاز ١٢٠ يوماً وصادر صاحب العمل الكفالة."
        bond.action_liquidate()
        self.assertEqual(bond.state, 'liquidated')

    def test_an_unnumbered_guarantee_draws_its_sequence(self):
        bond = self._bond('New')
        bond.action_activate()
        self.assertTrue(bond.name.startswith('LG/'))
        self.assertNotEqual(bond.name, 'New')

    # --- the daily round -------------------------------------------------
    def test_the_cron_expires_what_has_lapsed(self):
        bond = self._bond('LG/2026/0023')
        bond.action_activate()
        # A guarantee issued last year whose date went by while it sat
        # active. Both dates move, because the constraint rightly refuses
        # one that expires before it was issued.
        bond.write({'issue_date': self.today - timedelta(days=400),
                    'expiry_date': self.today - timedelta(days=3)})
        self.env['construction.bank.guarantee']._cron_check_expiry()
        self.assertEqual(bond.state, 'expired')

    def test_the_cron_raises_one_activity_for_an_expiring_guarantee(self):
        bond = self._bond('LG/2026/0024',
                          expiry_date=self.today + timedelta(days=12))
        bond.action_activate()
        Guarantee = self.env['construction.bank.guarantee']
        Guarantee._cron_check_expiry()
        activities = self.env['mail.activity'].search([
            ('res_model', '=', bond._name), ('res_id', '=', bond.id)])
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities.date_deadline, bond.expiry_effective)
        # a daily cron must not become a daily nag
        Guarantee._cron_check_expiry()
        self.assertEqual(self.env['mail.activity'].search_count([
            ('res_model', '=', bond._name), ('res_id', '=', bond.id)]), 1)

    def test_an_extension_earns_a_fresh_activity(self):
        """The old one was answered by extending; the new date is new news."""
        bond = self._bond('LG/2026/0025',
                          expiry_date=self.today + timedelta(days=12))
        bond.action_activate()
        Guarantee = self.env['construction.bank.guarantee']
        Guarantee._cron_check_expiry()
        bond.extended_until = self.today + timedelta(days=20)
        bond.action_extend()
        Guarantee._cron_check_expiry()
        self.assertEqual(self.env['mail.activity'].search_count([
            ('res_model', '=', bond._name), ('res_id', '=', bond.id)]), 2)

    def test_a_guarantee_outside_the_notice_period_is_left_alone(self):
        bond = self._bond('LG/2026/0026',
                          expiry_date=self.today + timedelta(days=200))
        bond.action_activate()
        self.env['construction.bank.guarantee']._cron_check_expiry()
        self.assertFalse(self.env['mail.activity'].search_count([
            ('res_model', '=', bond._name), ('res_id', '=', bond.id)]))

    def test_the_expiring_count_reads_the_notice_period(self):
        soon = self._bond('LG/2026/0027',
                          expiry_date=self.today + timedelta(days=10))
        soon.action_activate()
        far = self._bond('LG/2026/0028',
                         expiry_date=self.today + timedelta(days=200))
        far.action_activate()
        self.contract.invalidate_recordset()
        self.assertEqual(self.contract.expiring_guarantee_count, 1)

    def test_days_to_expiry_is_searchable(self):
        soon = self._bond('LG/2026/0029',
                          expiry_date=self.today + timedelta(days=10))
        soon.action_activate()
        found = self.env['construction.bank.guarantee'].search([
            ('contract_id', '=', self.contract.id),
            ('days_to_expiry', '<=', 30), ('days_to_expiry', '>=', 0)])
        self.assertEqual(found, soon)

    # --- insurance -------------------------------------------------------
    def test_a_policy_keeps_its_third_decimal(self):
        policy = self._policy()
        self.assertAlmostEqual(policy.premium_amount, 4321.125, 3)

    def test_cover_may_not_end_before_it_starts(self):
        with self.assertRaises(ValidationError):
            self._policy(expiry_date=self.today - timedelta(days=1))

    def test_the_active_policy_count_is_what_the_contract_shows(self):
        active = self._policy('POL/A')
        active.action_activate()
        self._policy('POL/B')
        self.contract.invalidate_recordset()
        self.assertEqual(self.contract.active_insurance_count, 1)
        self.assertEqual(self.contract.insurance_count, 2)

    def test_the_cron_expires_a_lapsed_policy_and_chases_a_near_one(self):
        lapsed = self._policy('POL/C')
        lapsed.action_activate()
        lapsed.write({'start_date': self.today - timedelta(days=400),
                      'expiry_date': self.today - timedelta(days=2)})
        near = self._policy('POL/D',
                            expiry_date=self.today + timedelta(days=9))
        near.action_activate()
        self.env['construction.project.insurance']._cron_check_expiry()
        self.assertEqual(lapsed.state, 'expired')
        self.assertEqual(self.env['mail.activity'].search_count([
            ('res_model', '=', near._name), ('res_id', '=', near.id)]), 1)

    def test_a_policy_with_no_insured_amount_is_not_put_into_force(self):
        policy = self._policy('POL/E', insured_amount=0.0)
        with self.assertRaises(UserError):
            policy.action_activate()

    def test_one_policy_number_per_insurer(self):
        self._policy('POL/F')
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'):
            with self.cr.savepoint():
                self._policy('POL/F')
