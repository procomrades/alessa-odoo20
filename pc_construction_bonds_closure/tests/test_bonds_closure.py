"""The books do not close over a guarantee the bank is still holding.

What is tested is the join, not either half: that the bonds register's
sentence reaches the closure's own list, so the screen says it before the
press and the refusal says the same thing.
"""
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBondsClosure(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = cls.env['account.analytic.account'].create(
            {'name': 'Closure bonds', 'plan_id': plan.id})
        cls.project = cls.env['project.project'].create({
            'name': 'فيلا الإقفال', 'account_id': analytic.id})
        cls.owner = cls.env['res.partner'].create({'name': 'صاحب العمل'})
        cls.contract = cls.env['construction.contract'].create({
            'name': 'CON/CLS/01',
            'project_id': cls.project.id,
            'analytic_account_id': analytic.id,
            'partner_id': cls.owner.id,
            'contract_value': 500000.0,
        })
        cls.today = fields.Date.context_today(cls.env.user)
        cls.closure = cls.env['construction.project.closure'].create({
            'contract_id': cls.contract.id})
        # action_close checks the closure right before anything else, and
        # the superuser does not carry it, so the refusal is tested as a
        # person who may close and would otherwise succeed.
        cls.closer = cls.env['res.users'].create({
            'name': 'مُقفل المشاريع', 'login': 'bonds.closure.closer.test',
            'group_ids': [(6, 0, [
                cls.env.ref('base.group_user').id,
                cls.env.ref(
                    'pc_construction_lifecycle.group_project_closer').id,
                cls.env.ref('pc_construction_bonds.group_bonds_user').id])]})

    def _bond(self, name, **vals):
        values = {
            'name': name, 'contract_id': self.contract.id,
            'partner_id': self.owner.id, 'issuing_bank': 'NBK',
            'guarantee_type': 'performance', 'direction': 'issued',
            'amount': 25000.0, 'issue_date': self.today,
            'expiry_date': self.today + timedelta(days=200),
        }
        values.update(vals)
        return self.env['construction.bank.guarantee'].create(values)

    def _bond_lines(self):
        """The closure's own blocker list, filtered to the bond sentences."""
        return [line for line in self.closure._closure_blockers()
                if 'كفالة' in line]

    def test_an_outstanding_guarantee_is_named_in_the_closure_list(self):
        bond = self._bond('LG/CLS/0001')
        bond.action_activate()
        said = self._bond_lines()
        self.assertEqual(len(said), 1)
        self.assertIn('LG/CLS/0001', said[0])

    def test_the_closure_screen_says_it_before_the_press(self):
        """The banner and the refusal read one list, so they cannot differ."""
        bond = self._bond('LG/CLS/0002')
        bond.action_activate()
        self.closure.invalidate_recordset()
        self.assertIn('LG/CLS/0002', self.closure.blocker_summary)
        with self.assertRaises(UserError) as caught:
            self.closure.with_user(self.closer).action_close()
        self.assertIn('LG/CLS/0002', str(caught.exception))

    def test_a_released_guarantee_does_not_block(self):
        bond = self._bond('LG/CLS/0003')
        bond.action_activate()
        bond.action_release()
        self.assertFalse(self._bond_lines())

    def test_a_liquidated_guarantee_does_not_block(self):
        """The money is gone, but nothing is outstanding to the bank."""
        bond = self._bond('LG/CLS/0004')
        bond.action_activate()
        bond.liquidation_reason = "صادرها صاحب العمل."
        bond.action_liquidate()
        self.assertFalse(self._bond_lines())

    def test_a_guarantee_that_lapsed_unclosed_still_blocks(self):
        """Expired is not settled: nobody told the bank, either way."""
        bond = self._bond('LG/CLS/0005')
        bond.action_activate()
        bond.write({'issue_date': self.today - timedelta(days=400),
                    'expiry_date': self.today - timedelta(days=5)})
        self.env['construction.bank.guarantee']._cron_check_expiry()
        self.assertEqual(bond.state, 'expired')
        said = self._bond_lines()
        self.assertEqual(len(said), 1)
        self.assertIn('LG/CLS/0005', said[0])

    def test_a_guarantee_we_hold_from_a_subcontractor_does_not_block(self):
        """Ours is an obligation; theirs is a protection we may simply drop."""
        sub = self.env['res.partner'].create({'name': 'مقاول فرعي'})
        bond = self._bond('LG/CLS/0006', direction='received',
                          partner_id=sub.id)
        bond.action_activate()
        self.assertFalse(self._bond_lines())

    def test_a_draft_guarantee_does_not_block(self):
        self._bond('LG/CLS/0007')
        self.assertFalse(self._bond_lines())

    def test_the_guard_reads_through_for_a_user_who_cannot_see_the_register(self):
        """A guard that answers 'nothing outstanding' for lack of access is
        worse than no guard, so the bond list is read with sudo."""
        bond = self._bond('LG/CLS/0008')
        bond.action_activate()
        blind = self.env['res.users'].create({
            'name': 'مُقفل بلا صلاحية كفالات',
            'login': 'bonds.closure.blind.test',
            'group_ids': [(6, 0, [
                self.env.ref('base.group_user').id,
                self.env.ref(
                    'pc_construction_lifecycle.group_project_closer').id])]})
        said = [line for line
                in self.closure.with_user(blind)._closure_blockers()
                if 'كفالة' in line]
        self.assertEqual(len(said), 1)
        self.assertIn('LG/CLS/0008', said[0])
