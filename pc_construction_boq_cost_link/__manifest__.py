{
    'name': "Construction - BoQ to Cost Node",
    'summary': "Say where a contract item's cost is collected",
    'description': """
The bridge between what is sold and where its cost lands.

A bill of quantities item is a selling line: a description, a quantity, a
rate, and what the customer agreed to pay. A cost node is where cost is
collected: a building, a floor, a phase, a section. They are not the same
tree and are not assumed to be - the link only says which part of the works
an item belongs to, so that what was sold for an item can be read beside what
it cost.

The link records; it never creates. Approving an item or posting a
certificate still produces exactly the entries it produced before.

It installs by itself wherever both sides are present, and nowhere else: a
company that bills contracts without keeping a cost hierarchy is unaffected.
    """,
    'version': '20.0.1.0.1',
    'author': "Pro Comrades",
    'category': 'Accounting/Accounting',
    'license': 'LGPL-3',
    'depends': ['pc_construction_billing', 'pc_construction_cost_hierarchy'],
    'data': ['views/views.xml'],
    'installable': True,
    'auto_install': True,
}
