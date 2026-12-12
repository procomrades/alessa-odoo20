{
    'name': "Construction - Delivery Cycle Billing",
    'summary': "Payment stages raise payment certificates",
    'description': """
The bridge between the delivery cycle and contracting billing.

A delivery cycle plans the work the same way for every company. How the work
is billed is not the same: a contractor certifies value against a contract, a
kitchen fit-out invoices from the order. This module is what makes a payment
stage raise a payment certificate, and it installs by itself wherever both
sides are present.
    """,
    'version': '20.0.4.1.0',
    'author': "Pro Comrades",
    'category': 'Services/Project',
    'license': 'LGPL-3',
    'depends': ['pc_construction_delivery_cycle', 'pc_construction_billing'],
    'data': ['views/views.xml'],
    'installable': True,
    'auto_install': True,
}
