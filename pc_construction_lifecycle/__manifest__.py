{
    'name': "Construction - Project Lifecycle",
    'summary': "Variations, handover, defects liability and financial closure",
    'description': """
From variation to closed books
==============================

The governing rule: technical completion, handover and financial closure
are three separate states and none is derived from another.

* **Variations** move the contract value and the item ceilings together,
  and stamp the original agreed value once so a final account has something
  to be compared against. An omission cannot remove work already certified.
* **Handover** happens twice - provisionally, which starts the defects
  liability period, and finally, which ends it. Neither is accepted over an
  open snag.
* **Retention** is released when the defects period has elapsed and the
  snags are settled, not when somebody needs the cash.
* **Closure** refuses to close over anything still open: retention held, a
  certificate unposted, a purchase order with goods to come, a variation
  awaiting a decision. Reopening is allowed, with a reason, on the record.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.4.1.4',
    'depends': ['pc_construction_billing', 'pc_construction_subcontract',
                'purchase'],
    'data': [
        'security/lifecycle_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'views/change_order_views.xml',
        'views/handover_views.xml',
        'views/closure_views.xml',
        'views/construction_contract_views.xml',
        'views/project_control_views.xml',
        'views/menus.xml',
        'report/payment_certificate_variations.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
