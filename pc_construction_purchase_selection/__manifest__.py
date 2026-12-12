{
    'name': "Construction - Purchase Selection",
    'summary': "Why a vendor's quotation was chosen, who chose it, and when",
    'description': """
Traceable vendor comparison
===========================

Odoo's purchase_alternative already compares quotations side by side and,
when one is chosen, zeroes the others' quantities without confirming or
cancelling anything. What it does not record is *why* that quotation was
chosen, by whom, against which need.

This module records exactly that, and nothing else:

* the reason for the choice, the person, and the moment
* the need the comparison answers, through the existing material request
* the payment and supply terms in the comparison, which sit on the order
  header and so were invisible in a line-by-line view

Choosing a quotation and approving a purchase order stay separate acts. No
approval ceiling is introduced and no existing permission is changed: those
wait on the company's decision.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Inventory/Purchase',
    'version': '20.0.2.1.0',
    'depends': ['purchase_alternative', 'pc_construction_requisition'],
    'data': [
        'views/purchase_order_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
