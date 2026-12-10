{
    'name': 'Subcontractor Payment Certificates (شهادات الدفع المرحلية لمقاولي الباطن)',
    'summary': 'Subcontracts with a bill of quantities, monthly interim payment '
               'certificates, retention, advance recovery and materials on site',
    'description': """
Subcontractor interim payment certificates
==========================================

The payable mirror of the customer-side certificate:

* **Subcontract** with its bill of quantities - item, unit, quantity and rate.
* **Monthly certificates** valued on *cumulative* quantities, so each
  certificate pays only the difference against everything certified before it.
* **Retention** withheld as a liability to the subcontractor, and released
  separately. It can never be released twice or beyond what is held.
* **Advance recovery** that closes the advance paid to the subcontractor
  instead of being lost in the cost.
* **Materials on site** valued separately from work done, and carried as an
  asset until they are built in.
* **Approval by three different people** - quantity surveyor, project manager,
  then finance. Nobody may hold two of those roles on the same certificate.
* **A vendor bill on certification**, so the amount lands in the payables
  ledger and the ageing rather than in a loose journal entry.
* **A bilingual PDF certificate.**

Amounts on a posted certificate are frozen: they are the document the
subcontractor was paid against.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.1.4.1',
    'depends': ['account', 'project', 'analytic'],
    'data': [
        'security/subcontract_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'report/subcontract_certificate_report.xml',
        'views/subcontract_views.xml',
        'views/subcontract_certificate_views.xml',
        'views/subcontract_payments_views.xml',
        'views/res_config_settings_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_hook',
    'installable': True,
}
