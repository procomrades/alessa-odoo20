"""The Kuwaiti contracting chart: the CSV, and the chart actually loaded.

This module is data rather than logic, which is exactly why it needs tests:
a wrong account_type or a lost code does not raise anything, it just produces
a chart that reports the wrong thing. 110303 is checked by name because its
classification is the subject of a document delivered to a client, and because
a customer invoice cannot carry a non-payment-term line on a receivable
account - reverting it would silently break payment certificates.
"""

import csv
from pathlib import Path

from odoo.tests import TransactionCase, tagged

CHART = (Path(__file__).resolve().parents[1]
         / 'data' / 'template' / 'account.account-kw_contracting.csv')

SECTIONS = {
    '1': 'asset', '2': 'liability', '3': 'equity',
    '4': 'income', '5': 'expense', '6': 'expense', '7': ('income', 'expense'),
}

# accounts the system settings point at: losing one breaks the wiring on load
WIRED = [
    '110301', '110401', '110404', '110504', '110701', '110702', '110705',
    '210101', '210501', '410101', '410202', '410204', '410205',
    '510101', '510209', '610114', '710101', '710104',
]


@tagged('post_install', '-at_install')
class TestChartTemplate(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.rows = list(csv.DictReader(CHART.read_text().splitlines()))
        cls.by_code = {row['code']: row for row in cls.rows}

    # --- the source file --------------------------------------------------
    def test_the_chart_has_98_accounts(self):
        self.assertEqual(len(self.rows), 98)

    def test_codes_are_unique(self):
        codes = [row['code'] for row in self.rows]
        duplicates = {c for c in codes if codes.count(c) > 1}
        self.assertFalse(duplicates, f"duplicate codes: {sorted(duplicates)}")

    def test_xml_ids_are_unique(self):
        ids = [row['id'] for row in self.rows]
        duplicates = {i for i in ids if ids.count(i) > 1}
        self.assertFalse(duplicates, f"duplicate ids: {sorted(duplicates)}")

    def test_every_account_has_six_digits(self):
        wrong = [r['code'] for r in self.rows if not (
            r['code'].isdigit() and len(r['code']) == 6)]
        self.assertFalse(wrong, f"not six digits: {wrong}")

    def test_every_account_is_named_in_both_languages(self):
        missing = [r['code'] for r in self.rows
                   if not r['name'].strip() or not r.get('name@ar', '').strip()]
        self.assertFalse(missing, f"missing a name: {missing}")

    def test_xml_id_matches_the_code(self):
        wrong = [r['id'] for r in self.rows if r['id'] != f"kwc_{r['code']}"]
        self.assertFalse(wrong, f"id does not follow kwc_<code>: {wrong}")

    def test_account_type_agrees_with_the_leading_digit(self):
        """A 4xxxxx account that is not income would misstate the P&L."""
        wrong = []
        for row in self.rows:
            expected = SECTIONS[row['code'][0]]
            expected = expected if isinstance(expected, tuple) else (expected,)
            if not row['account_type'].startswith(expected):
                wrong.append(f"{row['code']} {row['account_type']}")
        self.assertFalse(wrong, f"section and type disagree: {wrong}")

    def test_the_accounts_the_settings_point_at_all_exist(self):
        missing = [code for code in WIRED if code not in self.by_code]
        self.assertFalse(missing, f"wired but missing from the chart: {missing}")

    # --- retention, the account a client document describes ----------------
    def test_retention_receivable_is_another_current_asset(self):
        row = self.by_code['110303']
        self.assertEqual(row['account_type'], 'asset_current',
                         "Odoo allows only the payment-term line on a receivable "
                         "account in a customer invoice; retention must not be "
                         "asset_receivable or payment certificates cannot post")
        self.assertEqual(row['reconcile'], 'True',
                         "retention must stay reconcilable to be released")

    def test_trade_receivable_and_payable_keep_their_types(self):
        self.assertEqual(self.by_code['110301']['account_type'], 'asset_receivable')
        self.assertEqual(self.by_code['210101']['account_type'], 'liability_payable')

    def test_receivable_and_payable_accounts_are_reconcilable(self):
        for row in self.rows:
            if row['account_type'] in ('asset_receivable', 'liability_payable'):
                self.assertEqual(row['reconcile'], 'True',
                                 f"{row['code']} must be reconcilable")

    # --- the chart as actually loaded --------------------------------------
    def test_the_loaded_chart_matches_the_file(self):
        """The file is the intent; this is what the company really has."""
        Account = self.env['account.account']
        for code in ('110301', '110303', '210101', '410101', '510101'):
            account = Account.search(
                [('code', '=', code),
                 ('company_ids', 'in', self.env.company.id)], limit=1)
            if not account:
                self.skipTest("the kw_contracting chart is not loaded here")
            self.assertEqual(
                account.account_type, self.by_code[code]['account_type'],
                f"{code} is loaded as {account.account_type}, the chart says "
                f"{self.by_code[code]['account_type']}")

    def test_loaded_retention_is_not_a_receivable(self):
        account = self.env['account.account'].search(
            [('code', '=', '110303'),
             ('company_ids', 'in', self.env.company.id)], limit=1)
        if not account:
            self.skipTest("the kw_contracting chart is not loaded here")
        self.assertEqual(account.account_type, 'asset_current')
        self.assertTrue(account.reconcile)
