{
    'name': "Construction - Owner Materials",
    'summary': "Free-issued client material, kept out of our books and off other jobs",
    'description': """
Client material, separated properly
===================================

Verified in Odoo 20's own code and measured on the test database: setting
`owner_id` to a partner other than the company's own excludes the quant and
the move line from valuation (`stock_account._should_exclude_for_valuation`).
40 units owned by a client valued 0.000 beside 10 of ours at 2,500.000.

Two things that measurement also showed, which this module answers:

* `product.qty_available` does **not** separate ownership - it read 50. So
  availability alone will happily hand a client's material to another job.
* `owner_id` is one partner, so it cannot tell two of the same client's
  projects apart. Separation is by **location per project**, under the
  client's ownership.

A move that would take one project's client material onto another is
refused, and overriding it needs its own right and a reason.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Inventory/Inventory',
    'version': '20.0.1.0.1',
    'depends': ['stock_account', 'project'],
    'data': [
        'security/owner_material_groups.xml',
        'views/project_views.xml',
        'views/stock_picking_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
