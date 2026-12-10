{
    'name': 'Material Requests (مسار طلب المواد قبل أمر الشراء)',
    'summary': 'Site material requests with engineer, project manager and procurement '
               'approval, converted into linked purchase orders with quantity tracking',
    'description': """
Material requests
=================

The route a material request takes from the site to a purchase order:

    site engineer  ->  project manager  ->  procurement  ->  RFQ / purchase order

Two things it is built to prevent, both observed in operational testing of a
comparable implementation:

1. **An approved request that goes nowhere.** There, approval ended in a dead
   end: no button, no purchase order, no link, and the buyer re-keyed everything
   by hand. Here, approval produces a purchase order whose lines are linked back
   to the request lines, so requested, ordered and received quantities are
   tracked against each other and a partially served request stays visible.

2. **One person clearing every level.** There, an ordinary employee raised a
   request and approved it through all three levels himself. Here, each level
   must be a different person, and none of them may be the requester.

Also included: urgency, the requesting site and project, the destination
location so goods are received where the request came from, a status board,
and a daily check that chases requests past their required date.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Inventory/Purchase',
    'version': '20.0.1.0.2',
    # purchase_stock owns _get_destination_location, which this module
    # overrides to route receipts to the requesting site
    'depends': ['purchase', 'stock', 'purchase_stock', 'project', 'analytic'],
    'data': [
        'security/material_request_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'data/cron.xml',
        'wizard/material_request_rfq_views.xml',
        'views/material_request_views.xml',
        'views/purchase_order_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
}
