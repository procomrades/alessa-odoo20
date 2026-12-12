"""Reproduces the scenario that exposed three accounting defects in a
comparable Kuwaiti contracting implementation, and asserts that none of them
can happen here.

The reference figures come from that operational test: a villa contract worth
8,125 with an estimated cost of 6,500, 30% complete, a 10% advance and 10%
retention. There, the revenue account finished at 11,050 when the correct
figure was 2,437.50.
"""

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestContractBilling(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.currency = cls.company.currency_id
        Account = cls.env['account.account']

        def account(code, name, account_type, reconcile=False):
            existing = Account.search([('code', '=', code)], limit=1)
            if existing:
                return existing
            return Account.create({
                'code': code, 'name': name,
                'account_type': account_type, 'reconcile': reconcile,
            })

        cls.acc_receivable = account('110301', 'Customers', 'asset_receivable', True)
        # retention is another current asset, not a receivable: Odoo allows
        # only the payment-term line to be receivable on a customer invoice
        cls.acc_retention = account('110303', 'Retention Receivable',
                                    'asset_current', True)
        cls.acc_contract_asset = account('110304', 'Contract Asset', 'asset_current', True)
        cls.acc_advance = account('210201', 'Customer Advances', 'liability_current', True)
        cls.acc_contract_liability = account('210202', 'Contract Liability', 'liability_current', True)
        cls.acc_revenue = account('410101', 'Contract Revenue', 'income')
        cls.acc_bank = account('110201', 'Bank', 'asset_cash')

        cls.company.write({
            'contract_retention_receivable_account_id': cls.acc_retention.id,
            'contract_advance_liability_account_id': cls.acc_advance.id,
            'contract_asset_account_id': cls.acc_contract_asset.id,
            'contract_liability_account_id': cls.acc_contract_liability.id,
            'contract_revenue_account_id': cls.acc_revenue.id,
        })

        cls.bank_journal = cls.env['account.journal'].search(
            [('type', '=', 'bank'), ('company_id', '=', cls.company.id)], limit=1)
        if not cls.bank_journal:
            cls.bank_journal = cls.env['account.journal'].create({
                'name': 'Bank', 'code': 'TBNK', 'type': 'bank',
                'default_account_id': cls.acc_bank.id,
            })
        if not cls.env['account.journal'].search(
                [('type', '=', 'sale'), ('company_id', '=', cls.company.id)], limit=1):
            cls.env['account.journal'].create(
                {'name': 'Sales', 'code': 'TSAL', 'type': 'sale'})
        if not cls.env['account.journal'].search(
                [('type', '=', 'general'), ('company_id', '=', cls.company.id)], limit=1):
            cls.env['account.journal'].create(
                {'name': 'Misc', 'code': 'TMSC', 'type': 'general'})

        cls.partner = cls.env['res.partner'].create({'name': 'Villa Customer'})
        cls.partner.with_company(cls.company).property_account_receivable_id = cls.acc_receivable

        plan = cls.env['account.analytic.plan'].search([], limit=1)
        if not plan:
            plan = cls.env['account.analytic.plan'].create({'name': 'Projects'})
        cls.analytic = cls.env['account.analytic.account'].create({
            'name': 'Villa 400m2 - demo', 'plan_id': plan.id,
        })
        cls.project = cls.env['project.project'].create({
            'name': 'Villa 400m2 - demo', 'account_id': cls.analytic.id,
        })

        cls.contract = cls.env['construction.contract'].create({
            'name': 'Villa contract',
            'project_id': cls.project.id,
            'analytic_account_id': cls.analytic.id,
            'partner_id': cls.partner.id,
            'contract_value': 8125.0,
            'estimated_cost': 6500.0,
            'retention_percent': 10.0,
            'advance_percent': 10.0,
        })
        cls.contract.action_open()

    def setUp(self):
        super().setUp()
        self._baseline = {
            a.id: self._raw_balance(a)
            for a in (self.acc_receivable, self.acc_retention,
                      self.acc_contract_asset, self.acc_advance,
                      self.acc_contract_liability, self.acc_revenue, self.acc_bank)
        }

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    def _book_cost(self, amount):
        """Book cost against the contract's analytic account."""
        self.env['account.analytic.line'].create({
            'name': 'site cost',
            'account_id': self.analytic.id,
            'amount': -amount,
            'date': '2026-01-31',
        })
        self.contract.invalidate_recordset()

    def _raw_balance(self, account):
        self.env['account.move.line'].flush_model()
        lines = self.env['account.move.line'].search([
            ('account_id', '=', account.id),
            ('parent_state', '=', 'posted'),
        ])
        return sum(lines.mapped('debit')) - sum(lines.mapped('credit'))

    def _balance(self, account):
        """What *this test* moved on the account.

        The demo database carries seeded walkthrough entries, so an absolute
        balance would measure those too. Baselines are taken in setUp.
        """
        return self._raw_balance(account) - self._baseline.get(account.id, 0.0)

    def _certify(self, cumulative, approver=None):
        cert = self.env['construction.payment.certificate'].create({
            'contract_id': self.contract.id,
            'cumulative_amount': cumulative,
        })
        cert.action_submit()
        (cert.with_user(approver) if approver else cert).action_approve()
        cert.action_post()
        return cert

    # ------------------------------------------------------------------
    # the three defects
    # ------------------------------------------------------------------
    def test_revenue_equals_completion_not_billing(self):
        """Defect 1: revenue was recognised twice, reaching 11,050 instead of 2,437.50."""
        self._book_cost(1950.0)                      # 30% of the 6,500 estimate
        self.assertAlmostEqual(self.contract.progress_percent, 30.0, places=2)

        self._certify(2437.50)
        # billing alone must leave the revenue account untouched
        self.assertAlmostEqual(self._balance(self.acc_revenue), 0.0, places=2,
                               msg="Billing must not credit revenue.")

        rec = self.env['construction.revenue.recognition'].create({
            'contract_id': self.contract.id})
        rec.action_post()

        # revenue is a credit balance, so the signed balance is negative
        self.assertAlmostEqual(-self._balance(self.acc_revenue), 2437.50, places=2,
                               msg="Revenue must equal completion % x contract value.")
        self.assertAlmostEqual(self.contract.revenue_recognised, 2437.50, places=2)

    def test_certificate_posts_a_customer_invoice(self):
        """The certificate is the bill, so it must look like one to finance."""
        self.env['construction.customer.advance'].create({
            'contract_id': self.contract.id, 'amount': 812.50,
            'journal_id': self.bank_journal.id}).action_post()
        self._book_cost(1950.0)
        cert = self._certify(2437.50)

        invoice = cert.move_id
        self.assertEqual(invoice.move_type, 'out_invoice',
                         "A certificate must appear in Customer Invoices.")
        self.assertEqual(invoice.state, 'posted')
        self.assertEqual(invoice.partner_id, self.partner)
        # the invoice is for what is due now, not the gross certified value
        self.assertAlmostEqual(invoice.amount_total, cert.net_payable, places=2)
        self.assertAlmostEqual(invoice.amount_total, 1950.0, places=2)
        self.assertAlmostEqual(sum(invoice.line_ids.mapped('debit')),
                               sum(invoice.line_ids.mapped('credit')), places=2)
        # and it still never touches revenue
        self.assertAlmostEqual(self._balance(self.acc_revenue), 0.0, places=2)
        self.assertAlmostEqual(-self._balance(self.acc_contract_liability),
                               2437.50, places=2)
        # the receivable carries only the net
        self.assertAlmostEqual(self._balance(self.acc_receivable), 1950.0, places=2)

    def test_retention_is_an_asset(self):
        """Defect 2: retention was netted off revenue instead of held as a receivable."""
        self._book_cost(1950.0)
        cert = self._certify(2437.50)
        self.assertAlmostEqual(cert.retention_amount, 243.75, places=2)
        self.assertAlmostEqual(self._balance(self.acc_retention), 243.75, places=2,
                               msg="Retention must sit as a debit (asset).")
        self.assertAlmostEqual(self.contract.retention_outstanding, 243.75, places=2)

    def test_advance_recovery_closes_the_liability(self):
        """Defect 3: advance deduction hit revenue, so the liability never closed."""
        advance = self.env['construction.customer.advance'].create({
            'contract_id': self.contract.id,
            'amount': 812.50,
            'journal_id': self.bank_journal.id,
        })
        advance.action_post()
        self.assertAlmostEqual(-self._balance(self.acc_advance), 812.50, places=2)

        self._book_cost(1950.0)
        cert = self._certify(2437.50)
        self.assertAlmostEqual(cert.advance_recovery, 243.75, places=2)
        # liability reduced by exactly what was recovered
        self.assertAlmostEqual(-self._balance(self.acc_advance), 568.75, places=2)
        self.assertAlmostEqual(self.contract.advance_outstanding, 568.75, places=2)

    # ------------------------------------------------------------------
    # the missing caps
    # ------------------------------------------------------------------
    def _allow_retention_release(self):
        """Satisfy the handover gate where pc_construction_lifecycle is on.

        That module refuses a release before the defects period has run, and
        rightly: this test is about collecting the same retention twice, not
        about skipping the gate in front of it.
        """
        if 'construction.handover' not in self.env:
            return
        from datetime import timedelta
        handover = self.env['construction.handover'].create({
            'contract_id': self.contract.id,
            'handover_type': 'provisional',
            'date': fields.Date.today() - timedelta(days=400),
            'warranty_months': 12})
        handover.action_inspect()
        handover.action_accept()

    def test_retention_cannot_be_collected_twice(self):
        self._allow_retention_release()
        self._book_cost(1950.0)
        self._certify(2437.50)
        release = self.env['construction.retention.release'].create({
            'contract_id': self.contract.id, 'amount': 243.75,
            'journal_id': self.bank_journal.id})
        release.action_post()
        self.assertAlmostEqual(self.contract.retention_outstanding, 0.0, places=2)

        second = self.env['construction.retention.release'].create({
            'contract_id': self.contract.id, 'amount': 243.75,
            'journal_id': self.bank_journal.id})
        with self.assertRaises(UserError):
            second.action_post()

    def test_advance_recovery_capped_at_outstanding(self):
        self.env['construction.customer.advance'].create({
            'contract_id': self.contract.id, 'amount': 100.0,
            'journal_id': self.bank_journal.id}).action_post()
        self._book_cost(6500.0)
        cert = self.env['construction.payment.certificate'].create({
            'contract_id': self.contract.id, 'cumulative_amount': 8125.0})
        # 10% of 8,125 is 812.50, but only 100 was ever received
        self.assertAlmostEqual(cert.advance_recovery, 100.0, places=2)

    def test_cumulative_cannot_exceed_contract_value(self):
        with self.assertRaises(ValidationError):
            self.env['construction.payment.certificate'].create({
                'contract_id': self.contract.id, 'cumulative_amount': 9000.0})

    def test_completion_capped_at_100_percent(self):
        self._book_cost(9000.0)          # overspend against a 6,500 estimate
        self.assertAlmostEqual(self.contract.progress_percent, 100.0, places=2)

    def test_revenue_cannot_exceed_contract_value(self):
        self._book_cost(6500.0)
        rec = self.env['construction.revenue.recognition'].create({
            'contract_id': self.contract.id})
        rec.action_post()
        self.assertAlmostEqual(self.contract.revenue_recognised, 8125.0, places=2)
        second = self.env['construction.revenue.recognition'].create({
            'contract_id': self.contract.id})
        with self.assertRaises(UserError):
            second.action_post()

    # ------------------------------------------------------------------
    # segregation of duties
    # ------------------------------------------------------------------
    def test_submitter_cannot_approve_own_certificate(self):
        engineer = self.env['res.users'].create({
            'name': 'Site Engineer', 'login': 'site.engineer.test',
            'group_ids': [Command.set([self.env.ref('base.group_user').id])],
        })
        cert = self.env['construction.payment.certificate'].with_user(engineer).create({
            'contract_id': self.contract.id, 'cumulative_amount': 1000.0})
        cert.action_submit()
        with self.assertRaises(UserError):
            cert.action_approve()

    def test_posted_certificate_amounts_are_frozen(self):
        """A posted certificate is history: its figures must not drift.

        advance_recovery is stored and computed; it used to depend on the
        contract's outstanding advance, which in turn depends on the advance
        recovered on certificates. That cycle silently re-valued posted
        certificates to zero while their journal entries stayed as posted.
        """
        self.env['construction.customer.advance'].create({
            'contract_id': self.contract.id, 'amount': 812.50,
            'journal_id': self.bank_journal.id}).action_post()
        self._book_cost(1950.0)
        cert = self._certify(2437.50)

        recovered_at_posting = cert.advance_recovery
        self.assertAlmostEqual(recovered_at_posting, 243.75, places=2)

        # force every recompute Odoo might run later
        self.contract.invalidate_recordset()
        cert.invalidate_recordset()
        self.env['construction.payment.certificate'].flush_model()
        self.contract._compute_certificate_totals()

        self.assertAlmostEqual(cert.advance_recovery, recovered_at_posting, places=2,
                               msg="A posted certificate re-valued itself.")
        self.assertAlmostEqual(self.contract.advance_recovered, 243.75, places=2)
        self.assertAlmostEqual(self.contract.advance_outstanding, 568.75, places=2)
        # and the contract must agree with the ledger
        self.assertAlmostEqual(-self._balance(self.acc_advance),
                               self.contract.advance_outstanding, places=2,
                               msg="Contract and general ledger disagree.")

    def test_second_certificate_does_not_disturb_the_first(self):
        self.env['construction.customer.advance'].create({
            'contract_id': self.contract.id, 'amount': 812.50,
            'journal_id': self.bank_journal.id}).action_post()
        self._book_cost(1950.0)
        first = self._certify(2437.50)
        first_gross = first.gross_amount
        first_recovery = first.advance_recovery

        self._book_cost(1300.0)
        second = self._certify(3250.0)

        self.assertAlmostEqual(second.previous_amount, 2437.50, places=2)
        self.assertAlmostEqual(second.gross_amount, 812.50, places=2)
        self.assertAlmostEqual(first.gross_amount, first_gross, places=2)
        self.assertAlmostEqual(first.advance_recovery, first_recovery, places=2)
        self.assertAlmostEqual(self.contract.certified_to_date, 3250.0, places=2)

    def test_posted_certificate_cannot_be_reset_to_draft(self):
        """Resetting to draft left the entry posted and duplicated it on re-confirm."""
        self._book_cost(1950.0)
        cert = self._certify(2437.50)
        with self.assertRaises(UserError):
            cert.action_draft()
