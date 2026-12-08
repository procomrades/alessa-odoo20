{
    'name': 'Contracting - Retention, Payment Certificates & Revenue Recognition',
    'summary': 'IFRS 15 percentage-of-completion, interim payment certificates, '
               'retention and customer advances for Kuwaiti contracting',
    'description': """
Contracting billing and revenue recognition
===========================================

Built so that the three accounting defects proven by operational testing of a
comparable Kuwaiti contracting implementation cannot occur:

1. **Revenue is never recognised twice.** Progress billing does not touch the
   revenue account at all. A payment certificate credits the *contract
   liability* account; revenue is recognised only by the percentage-of-completion
   entry. The revenue balance therefore always equals
   ``percentage complete x contract value``.

2. **Retention is an asset, not a deduction from revenue.** Amounts withheld by
   the customer are debited to *retention receivable*, because the customer
   still owes them.

3. **Advance recovery closes the advance liability.** Recovering an advance on a
   certificate debits *customer advances*, so the liability is extinguished
   rather than left open forever.

It also caps what the earlier system left uncapped: retention cannot be
collected twice, an advance cannot be recovered beyond what was received, and
cumulative certified value cannot exceed the contract value.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.2.1.4',
    'depends': ['account', 'project', 'analytic'],
    'data': [
        'security/ir.access.csv',
        'data/sequences.xml',
        'views/construction_contract_views.xml',
        'views/construction_payment_certificate_views.xml',
        'views/construction_revenue_recognition_views.xml',
        'views/construction_retention_views.xml',
        'views/res_config_settings_views.xml',
        'views/menus.xml',
        'report/payment_certificate_report.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
