"""The pack must tie back to the books, or it is worse than useless."""
import io
import zipfile
from datetime import date

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestMociAuditPack(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        A = cls.env['account.account']

        def account(code, name, atype, reconcile=False):
            found = A.search([('code', '=', code)], limit=1)
            return found or A.create({'code': code, 'name': name,
                                      'account_type': atype,
                                      'reconcile': reconcile})

        cls.bank = account('110201', 'Bank', 'asset_cash')
        cls.receivable = account('110301', 'Customers', 'asset_receivable', True)
        cls.payable = account('210101', 'Suppliers', 'liability_payable', True)
        cls.revenue = account('410101', 'Revenue', 'income')
        cls.cost = account('510201', 'Materials', 'expense_direct_cost')
        cls.journal = cls.env['account.journal'].search(
            [('type', '=', 'general')], limit=1)
        cls.customer = cls.env['res.partner'].create({'name': 'Audit customer'})
        cls.vendor = cls.env['res.partner'].create({'name': 'Audit vendor'})

        cls.period_from = date(2026, 7, 1)
        cls.period_to = date(2026, 7, 31)

        cls._entry(date(2026, 6, 20), 'opening sale', cls.receivable,
                   cls.revenue, 5000.0, cls.customer)          # before period
        cls._entry(date(2026, 7, 10), 'july sale', cls.receivable,
                   cls.revenue, 8000.0, cls.customer)
        cls._entry(date(2026, 7, 12), 'july purchase', cls.cost,
                   cls.payable, 3000.0, cls.vendor)
        cls._entry(date(2026, 7, 20), 'collection', cls.bank,
                   cls.receivable, 4000.0, cls.customer)

    @classmethod
    def _entry(cls, when, label, debit_account, credit_account, amount, partner):
        move = cls.env['account.move'].create({
            'move_type': 'entry', 'journal_id': cls.journal.id,
            'date': when, 'ref': label, 'partner_id': partner.id,
            'line_ids': [
                (0, 0, {'name': label, 'account_id': debit_account.id,
                        'debit': amount, 'credit': 0.0, 'partner_id': partner.id}),
                (0, 0, {'name': label, 'account_id': credit_account.id,
                        'debit': 0.0, 'credit': amount, 'partner_id': partner.id}),
            ]})
        move.action_post()
        return move

    def _wizard(self, **kw):
        values = {'date_from': self.period_from, 'date_to': self.period_to}
        values.update(kw)
        return self.env['moci.audit.pack'].create(values)

    # ------------------------------------------------------------------
    def test_pack_is_a_valid_workbook_with_the_expected_sheets(self):
        wizard = self._wizard()
        wizard.action_generate()
        self.assertTrue(wizard.file_data, "No workbook was produced.")
        raw = bytes(wizard.file_data)
        archive = zipfile.ZipFile(io.BytesIO(raw))
        self.assertIsNone(archive.testzip(), "The workbook is corrupt.")
        self.assertTrue(wizard.file_name.endswith('.xlsx'))
        shared = archive.read('xl/sharedStrings.xml').decode('utf-8', 'replace')
        for expected in ("Trial Balance", "ميزان المراجعة",
                         "Statement of Financial Position", "قائمة المركز المالي",
                         "Profit or Loss", "Cash Movement", "حركة النقدية",
                         "Receivables Ageing", "أعمار الذمم المدينة",
                         "Journal Entries", "Audit Trail", "سجل التدقيق"):
            self.assertIn(expected, shared, f"{expected!r} missing from the pack.")

    def test_movements_separate_opening_from_the_period(self):
        wizard = self._wizard()
        movements = wizard._account_movements()
        receivable = movements[self.receivable]
        # 5,000 raised in June is opening; July adds 8,000 and collects 4,000
        self.assertAlmostEqual(receivable['opening'], 5000.0, places=2)
        self.assertAlmostEqual(receivable['debit'], 8000.0, places=2)
        self.assertAlmostEqual(receivable['credit'], 4000.0, places=2)
        self.assertAlmostEqual(receivable['closing'], 9000.0, places=2)

    def test_the_trial_balance_balances(self):
        wizard = self._wizard()
        movements = wizard._account_movements()
        debit = sum(v['debit'] for v in movements.values())
        credit = sum(v['credit'] for v in movements.values())
        self.assertAlmostEqual(debit, credit, places=2,
                               msg="A trial balance that does not balance is "
                                   "not worth handing to an auditor.")
        closing = sum(v['closing'] for v in movements.values())
        self.assertAlmostEqual(closing, 0.0, places=2)

    def test_period_revenue_excludes_earlier_entries(self):
        wizard = self._wizard()
        movements = wizard._account_movements()
        revenue = movements[self.revenue]
        self.assertAlmostEqual(revenue['credit'] - revenue['debit'], 8000.0,
                               places=2, msg="June's sale must not be in July.")
        self.assertAlmostEqual(revenue['opening'], -5000.0, places=2)

    def test_ledger_and_audit_trail_can_be_switched_off(self):
        wizard = self._wizard(include_ledger=False, include_audit_trail=False)
        wizard.action_generate()
        archive = zipfile.ZipFile(io.BytesIO(bytes(wizard.file_data)))
        shared = archive.read('xl/sharedStrings.xml').decode('utf-8', 'replace')
        self.assertNotIn("دفتر الأستاذ التفصيلي", shared)
        self.assertNotIn("سجل التدقيق", shared)

    def test_an_empty_period_is_refused(self):
        wizard = self._wizard(date_from=date(2030, 1, 1), date_to=date(2030, 1, 31))
        with self.assertRaises(UserError):
            wizard.action_generate()

    def test_an_inverted_period_is_refused(self):
        wizard = self._wizard(date_from=date(2026, 7, 31), date_to=date(2026, 7, 1))
        with self.assertRaises(UserError):
            wizard.action_generate()

    def test_vat_sheet_only_appears_when_tax_was_recorded(self):
        wizard = self._wizard()
        self.assertFalse(wizard._tax_lines(),
                         "No tax was posted in this fixture.")
        wizard.action_generate()
        archive = zipfile.ZipFile(io.BytesIO(bytes(wizard.file_data)))
        shared = archive.read('xl/sharedStrings.xml').decode('utf-8', 'replace')
        self.assertNotIn("ملخص ضريبة القيمة المضافة", shared,
                         "A VAT sheet with nothing in it misleads the auditor.")
