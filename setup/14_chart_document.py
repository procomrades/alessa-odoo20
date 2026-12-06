#!/usr/bin/env python3
"""Regenerate the chart of accounts workbook, matching the letterhead PDF.

The workbook and the PDF are the same document in two formats, so the text
they share — the intro, the change row, the effects, the mapping, the notes —
is imported from 15_chart_document_pdf.py rather than copied. Only the English
column, which the Arabic-only PDF does not carry, lives here.

The chart itself is read from alessa_kw_base, which is what the running
systems use, so the document cannot drift from the system.

Run:  python3 14_chart_document.py
"""
import csv
import importlib.util
from pathlib import Path

import xlsxwriter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[0]
OUT = Path.home() / 'Downloads' / 'دليل الحسابات — محدّث (Chart of Accounts v2).xlsx'


def _pdf_document():
    """Load the PDF generator as a module, for the text the two documents share."""
    spec = importlib.util.spec_from_file_location(
        'chart_document_pdf', HERE / '15_chart_document_pdf.py')
    assert spec and spec.loader, "15_chart_document_pdf.py not found next to this script"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


D = _pdf_document()

# --- the English column, which the Arabic-only PDF does not carry -----------
CHANGE_EN = {
    'name': "Retention Receivable (held by customers)",
    'was': "Trade receivable (asset_receivable)",
    'now': "Other current asset (asset_current)",
    'reason': "Odoo allows only the payment-term line to sit on a receivable "
              "account in a customer invoice.",
}
EFFECTS_EN = [
    "Retention remains an asset owed by the customer and is still never deducted "
    "from revenue — the substance of the original finding is unchanged.",
    "It is presented under 'Other current assets' rather than 'Trade receivables'.",
    "It leaves the receivables ageing, which is preferable: retention is not yet "
    "due and should not compete with live invoices in collections.",
    "The interim payment certificate is issued as a customer invoice, appearing in "
    "Customer Invoices and reconciling against payments.",
    "The account remains reconcilable, and keeps its code 110303 and its name.",
]
NOTES_EN = [
    "This update changes one line of the previously approved chart; every other "
    "account is unchanged.",
    "No adjusting entries are required: the account and its balances are untouched; "
    "only its classification changes.",
    "This document is generated from the chart in live use, so the document and the "
    "system cannot drift apart.",
]
MAPPING_EN = [
    "Project module — default revenue account",
    "Project module — default expense account",
    "Revenue recognition — contract asset",
    "Revenue recognition — contract liability",
    "Revenue recognition — revenue",
    "Retention — retention receivable",
    "Customer advances",
    "Subcontractors — subcontracting cost",
    "Subcontractors — retention payable",
    "Subcontractors — advances paid",
    "Subcontractors — materials on site",
    "Overhead allocation — account charged to projects",
    "Petty cash custody — petty cash account",
    "Bank journal — suspense account",
    "Bank journal — outstanding receipts",
    "Bank journal — outstanding payments",
    "Internal transfers between journals",
    "Receipt setup — stock valuation account",
    "Receipt setup — goods received / invoice received (GR/IR)",
    "Exchange difference — gain / loss",
]
SECTIONS_EN = {
    '1': 'Assets', '2': 'Liabilities', '3': 'Equity', '4': 'Revenue',
    '5': 'Project Costs (direct)', '6': 'Administrative Expenses',
    '7': 'Other Income and Expenses',
}

assert len(MAPPING_EN) == len(D.MAPPING), "mapping columns out of step with the PDF"
assert len(EFFECTS_EN) == len(D.EFFECTS), "effects out of step with the PDF"
assert len(NOTES_EN) == len(D.NOTES), "notes out of step with the PDF"


def formats(book):
    return {
        'title': book.add_format({'bold': True, 'font_size': 16, 'font_color': '#1F4E66'}),
        'subtitle': book.add_format({'font_size': 11, 'font_color': '#555555'}),
        'section': book.add_format({'bold': True, 'font_size': 12, 'bg_color': '#1F4E66',
                                    'font_color': 'white', 'align': 'right',
                                    'valign': 'vcenter', 'indent': 1}),
        'head': book.add_format({'bold': True, 'bg_color': '#1F4E66', 'font_color': 'white',
                                 'border': 1, 'align': 'center', 'valign': 'vcenter',
                                 'text_wrap': True}),
        'label': book.add_format({'bold': True, 'bg_color': '#F2F6F8', 'border': 1,
                                  'valign': 'vcenter'}),
        'group': book.add_format({'bold': True, 'bg_color': '#F2F6F8', 'border': 1}),
        'cell': book.add_format({'border': 1, 'valign': 'top'}),
        'wrap': book.add_format({'border': 1, 'valign': 'top', 'text_wrap': True}),
        'hilite': book.add_format({'border': 1, 'bg_color': '#FFF2CC', 'valign': 'top',
                                   'text_wrap': True}),
        'hilite_b': book.add_format({'border': 1, 'bg_color': '#FFF2CC', 'bold': True,
                                     'valign': 'top', 'text_wrap': True}),
        'body': book.add_format({'text_wrap': True, 'valign': 'top'}),
        'bullet': book.add_format({'text_wrap': True, 'valign': 'top', 'indent': 1}),
    }


def section_bar(sheet, row, title, fmt, last_col):
    sheet.merge_range(row, 0, row, last_col, title, fmt['section'])
    sheet.set_row(row, 22)
    return row + 1


def sheet_change(book, fmt, count):
    """PDF sections 1, 2 and 5 — the change, its effect, and the notes."""
    s = book.add_worksheet('التغيير Change')
    s.right_to_left()
    s.set_column(0, 0, 24)
    s.set_column(1, 1, 34)
    s.set_column(2, 2, 30)
    s.set_column(3, 3, 30)
    s.set_column(4, 4, 46)

    s.write(0, 0, D.DOC_TITLE, fmt['title'])
    s.write(1, 0, D.DOC_SUBTITLE, fmt['subtitle'])
    s.write(2, 0, 'Chart of Accounts — Update', fmt['subtitle'])

    row = 4
    for label, value in D.meta_rows(count):
        s.write(row, 0, label, fmt['label'])
        s.merge_range(row, 1, row, 4, value, fmt['cell'])
        row += 1

    # --- 1. the change ----------------------------------------------------
    row += 1
    row = section_bar(s, row, D.SECTION_TITLES[0], fmt, 4)
    s.merge_range(row, 0, row + 2, 4, D.INTRO, fmt['body'])
    row += 4

    head = [D.CHANGE_COLUMNS[4], D.CHANGE_COLUMNS[3], 'Account Name',
            D.CHANGE_COLUMNS[2], D.CHANGE_COLUMNS[1], D.CHANGE_COLUMNS[0]]
    s.set_column(5, 5, 46)
    for col, label in enumerate(head):
        s.write(row, col, label, fmt['head'])
    row += 1
    values = [(D.CHANGE['code'], 'hilite'), (D.CHANGE['name'], 'hilite'),
              (CHANGE_EN['name'], 'hilite'), (D.CHANGE['was'], 'hilite'),
              (D.CHANGE['now'], 'hilite_b'), (D.CHANGE['reason'], 'hilite')]
    for col, (value, style) in enumerate(values):
        s.write(row, col, value, fmt[style])
    row += 1
    en = ['', '', '', CHANGE_EN['was'], CHANGE_EN['now'], CHANGE_EN['reason']]
    for col, value in enumerate(en):
        s.write(row, col, value, fmt['wrap'])
    s.set_row(row, 32)
    row += 2

    # --- 2. the effect ----------------------------------------------------
    row = section_bar(s, row, D.SECTION_TITLES[1], fmt, 5)
    for ar, english in zip(D.EFFECTS, EFFECTS_EN):
        s.merge_range(row, 0, row, 2, '•  ' + ar, fmt['bullet'])
        s.merge_range(row, 3, row, 5, english, fmt['bullet'])
        s.set_row(row, 30)
        row += 1

    # --- 5. notes ---------------------------------------------------------
    row += 1
    row = section_bar(s, row, D.SECTION_TITLES[4], fmt, 5)
    for ar, english in zip(D.NOTES, NOTES_EN):
        s.merge_range(row, 0, row, 2, '•  ' + ar, fmt['bullet'])
        s.merge_range(row, 3, row, 5, english, fmt['bullet'])
        s.set_row(row, 30)
        row += 1

    row += 1
    for line in D.CLOSING:
        s.write(row, 0, line, fmt['subtitle'])
        row += 1


def sheet_chart(book, fmt, rows):
    """PDF section 3 — the full chart."""
    s = book.add_worksheet('دليل الحسابات')
    s.right_to_left()
    s.write(0, 0, D.SECTION_TITLES[2], fmt['title'])
    s.write(1, 0, f"{len(rows)} حساباً | دينار كويتي", fmt['subtitle'])

    cols = [(D.CHART_COLUMNS[4], 10), (D.CHART_COLUMNS[3], 40),
            ('Account Name', 42), (D.CHART_COLUMNS[2], 18),
            (D.CHART_COLUMNS[1], 22), (D.CHART_COLUMNS[0], 10)]
    row = 3
    for col, (label, width) in enumerate(cols):
        s.write(row, col, label, fmt['head'])
        s.set_column(col, col, width)
    s.freeze_panes(row + 1, 0)

    current = None
    for entry in rows:
        head = entry['code'][0]
        if head != current:
            current = head
            row += 1
            s.merge_range(row, 0, row, 5,
                          f"{head} — {D.SECTIONS.get(head, '')} / "
                          f"{SECTIONS_EN.get(head, '')}", fmt['group'])
        row += 1
        style = fmt['hilite'] if entry['code'] == D.CHANGE['code'] else fmt['cell']
        s.write(row, 0, entry['code'], style)
        s.write(row, 1, entry.get('name@ar', ''), style)
        s.write(row, 2, entry['name'], style)
        s.write(row, 3, D.CLASSIFICATION_AR.get(entry['account_type'], ''), style)
        s.write(row, 4, entry['account_type'], style)
        s.write(row, 5, 'نعم' if entry.get('reconcile') == 'True' else '', style)


def sheet_mapping(book, fmt):
    """PDF section 4 — account to system setting."""
    s = book.add_worksheet('ربط الحسابات')
    s.right_to_left()
    s.write(0, 0, D.SECTION_TITLES[3], fmt['title'])
    s.write(1, 0, 'Account to system setting', fmt['subtitle'])

    cols = [(D.MAPPING_COLUMNS[0], 18), (D.MAPPING_COLUMNS[1], 48),
            ('System setting', 48)]
    row = 3
    for col, (label, width) in enumerate(cols):
        s.write(row, col, label, fmt['head'])
        s.set_column(col, col, width)

    for (label, code), english in zip(D.MAPPING, MAPPING_EN):
        row += 1
        style = fmt['hilite'] if code == D.CHANGE['code'] else fmt['cell']
        s.write(row, 0, code, style)
        s.write(row, 1, label, style)
        s.write(row, 2, english, style)


def build():
    rows = list(csv.DictReader(D.CHART.read_text().splitlines()))
    book = xlsxwriter.Workbook(str(OUT))
    fmt = formats(book)
    sheet_change(book, fmt, len(rows))
    sheet_chart(book, fmt, rows)
    sheet_mapping(book, fmt)
    book.close()
    print(f"written: {OUT}")
    print(f"  accounts: {len(rows)} | sections: {len(D.SECTION_TITLES)} "
          f"| mapping rows: {len(D.MAPPING)}")


if __name__ == '__main__':
    build()
