{
    'name': 'MOCI Audit Pack (حزمة تقارير التدقيق — وزارة التجارة والصناعة)',
    'summary': 'One bilingual Excel workbook for the external auditor: statements, '
               'trial balance, ledger, ageing, assets and the audit trail',
    'description': """
MOCI audit pack
===============

External audit in Kuwait asks for the same set of schedules every year. This
produces them in one bilingual (Arabic / English) workbook for a chosen period:

* **Index** - what is in the pack, for which company and period, and who produced it.
* **Trial balance** - opening, movement and closing per account.
* **Statement of financial position** and **profit or loss**, classified from the
  chart of accounts.
* **Cash movement** - opening, receipts, payments and closing for every cash and
  bank account, with the counterpart analysis. This is a movement schedule read
  from the ledger, not an IAS 7 presentation: classifying between operating,
  investing and financing stays the accountant's judgement, and the sheet says so.
* **General ledger** and **journal entries** for the period.
* **Fixed assets** with cost, accumulated depreciation and net book value - read
  from the asset register when it is installed, otherwise from the asset and
  accumulated-depreciation accounts.
* **Receivables and payables ageing** in the usual buckets.
* **VAT summary**, included only when tax has actually been recorded.
* **Audit trail** - who posted what, and when.

Every figure is read from posted entries, so the pack can always be tied back
to the books.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.1.1.1',
    'depends': ['account'],
    'data': [
        'security/ir.access.csv',
        'report/moci_cover_report.xml',
        'views/moci_audit_pack_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
}
