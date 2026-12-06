"""Site petty cash: the float ceiling, the balance, and the journal entries.

A site custody is real money held by a person, so the controls that matter are
that it cannot be funded above its ceiling, cannot pay out more than it holds,
cannot be closed with money still in it, and never leaves a posted entry
behind when a document is reversed.
"""

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPettyCash(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        Account = cls.env['account.account']

        def account(code, name, account_type, reconcile=False):
            found = Account.search([('code', '=', code)], limit=1)
            return found or Account.create({
                'code': code, 'name': name, 'account_type': account_type,
                'reconcile': reconcile,
            })

        cls.custody_account = account('110102', 'Petty Cash Custody', 'asset_cash')
        cls.bank_account = account('110201', 'Bank', 'asset_cash')
        cls.expense_account = account('510101', 'Project Cost', 'expense_direct_cost')

        cls.bank_journal = cls.env['account.journal'].search(
            [('type', '=', 'bank'), ('company_id', '=', cls.company.id)], limit=1)
        if not cls.bank_journal:
            cls.bank_journal = cls.env['account.journal'].create({
                'name': 'Bank', 'type': 'bank', 'code': 'TBNK',
                'company_id': cls.company.id,
            })

        cls.custodian = cls.env['res.users'].create({
            'name': 'أمين العهدة — اختبار', 'login': 'petty.cash.test',
            'group_ids': [Command.set([cls.env.ref('base.group_user').id])],
        })

    def _custody(self, limit=500.0):
        custody = self.env['construction.petty.cash'].create({
            'custodian_id': self.custodian.id,
            'float_limit': limit,
            'custody_account_id': self.custody_account.id,
            'bank_journal_id': self.bank_journal.id,
        })
        custody.action_open()
        return custody

    def _fund(self, custody, amount, post=True):
        topup = self.env['construction.petty.cash.topup'].create({
            'petty_cash_id': custody.id, 'amount': amount,
        })
        if post:
            topup.action_post()
        return topup

    def _voucher(self, custody, amount, settle=True):
        voucher = self.env['construction.petty.cash.voucher'].create({
            'petty_cash_id': custody.id, 'amount': amount,
            'description': 'مواد استهلاكية للموقع',
            'expense_account_id': self.expense_account.id,
        })
        if settle:
            voucher.action_settle()
        return voucher

    # --- the ceiling ------------------------------------------------------
    def test_funding_cannot_exceed_the_float_limit(self):
        custody = self._custody(limit=500.0)
        self._fund(custody, 400.0)
        with self.assertRaises(UserError):
            self._fund(custody, 200.0)
        self.assertEqual(custody.balance, 400.0)

    def test_funding_needs_a_float_limit(self):
        custody = self._custody(limit=0.0)
        with self.assertRaises(UserError):
            self._fund(custody, 100.0)

    def test_float_limit_cannot_be_negative(self):
        with self.assertRaises(ValidationError):
            self._custody(limit=-1.0)

    def test_funding_up_to_the_limit_exactly_is_allowed(self):
        custody = self._custody(limit=500.0)
        self._fund(custody, 500.0)
        self.assertEqual(custody.balance, 500.0)

    # --- the balance ------------------------------------------------------
    def test_balance_is_funded_less_spent_less_returned(self):
        custody = self._custody()
        self._fund(custody, 300.0)
        self._voucher(custody, 120.0)
        self.assertEqual(custody.funded_total, 300.0)
        self.assertEqual(custody.settled_total, 120.0)
        self.assertEqual(custody.balance, 180.0)

    def test_a_draft_voucher_does_not_move_the_balance(self):
        custody = self._custody()
        self._fund(custody, 300.0)
        self._voucher(custody, 120.0, settle=False)
        self.assertEqual(custody.balance, 300.0)

    def test_cannot_spend_more_than_the_custody_holds(self):
        custody = self._custody()
        self._fund(custody, 100.0)
        with self.assertRaises(UserError):
            self._voucher(custody, 150.0)

    def test_cannot_return_more_than_the_custody_holds(self):
        custody = self._custody()
        self._fund(custody, 100.0)
        topup = self.env['construction.petty.cash.topup'].create({
            'petty_cash_id': custody.id, 'amount': 150.0, 'is_return': True,
        })
        with self.assertRaises(UserError):
            topup.action_post()

    # --- closing ----------------------------------------------------------
    def test_cannot_close_a_custody_still_holding_money(self):
        custody = self._custody()
        self._fund(custody, 200.0)
        with self.assertRaises(UserError):
            custody.action_close()
        self.assertEqual(custody.state, 'open')

    def test_returning_the_balance_allows_the_custody_to_close(self):
        custody = self._custody()
        self._fund(custody, 200.0)
        self._voucher(custody, 75.0)
        self.assertEqual(custody.balance, 125.0)
        custody.action_return_balance().action_post()
        self.assertEqual(custody.balance, 0.0)
        custody.action_close()
        self.assertEqual(custody.state, 'closed')

    def test_nothing_to_return_on_an_empty_custody(self):
        custody = self._custody()
        with self.assertRaises(UserError):
            custody.action_return_balance()

    # --- the journal entries ----------------------------------------------
    def test_funding_debits_the_custody_and_credits_the_bank(self):
        custody = self._custody()
        topup = self._fund(custody, 250.0)
        self.assertEqual(topup.state, 'posted')
        self.assertEqual(topup.move_id.state, 'posted')
        lines = topup.move_id.line_ids
        debit = lines.filtered(lambda l: l.account_id == self.custody_account)
        self.assertEqual(debit.debit, 250.0)
        self.assertEqual(sum(lines.mapped('debit')), sum(lines.mapped('credit')))

    def test_settling_a_voucher_charges_the_expense_account(self):
        custody = self._custody()
        self._fund(custody, 250.0)
        voucher = self._voucher(custody, 90.0)
        lines = voucher.move_id.line_ids
        expense = lines.filtered(lambda l: l.account_id == self.expense_account)
        self.assertEqual(expense.debit, 90.0)
        credit = lines.filtered(lambda l: l.account_id == self.custody_account)
        self.assertEqual(credit.credit, 90.0)
        self.assertEqual(sum(lines.mapped('debit')), sum(lines.mapped('credit')))

    def test_unsettling_reverses_rather_than_leaving_the_entry_posted(self):
        """Resetting to draft with the entry still posted booked expenses twice."""
        custody = self._custody()
        self._fund(custody, 250.0)
        voucher = self._voucher(custody, 90.0)
        original = voucher.move_id
        voucher.action_unsettle()
        self.assertEqual(voucher.state, 'draft')

        # Odoo 20 has no 'reversed' move state: a reversed entry stays posted
        # and is answered by a reversal that points back at it. What matters
        # is that the expense nets to nothing, not that the original is undone.
        reversal = self.env['account.move'].search(
            [('reversed_entry_id', '=', original.id)])
        self.assertTrue(reversal, "un-settling must post a reversal")
        self.assertEqual(reversal.state, 'posted')
        booked = (original + reversal).line_ids.filtered(
            lambda l: l.account_id == self.expense_account)
        self.assertEqual(sum(booked.mapped('debit')) - sum(booked.mapped('credit')),
                         0.0, "the expense must net to nothing")
        self.assertEqual(custody.balance, 250.0)

    def test_amounts_must_be_positive(self):
        custody = self._custody()
        with self.assertRaises(ValidationError):
            self.env['construction.petty.cash.topup'].create({
                'petty_cash_id': custody.id, 'amount': -50.0})
        with self.assertRaises(ValidationError):
            self.env['construction.petty.cash.voucher'].create({
                'petty_cash_id': custody.id, 'amount': 0.0,
                'description': 'لا شيء',
                'expense_account_id': self.expense_account.id})
