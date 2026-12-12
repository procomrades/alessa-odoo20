{
    'name': "Construction - Work Inspection",
    'summary': "Inspection holds the quantity it covers, not the whole item",
    'description': """
Quality control on measured work
================================

An inspection covers a quantity of an item of work, so a rejection holds
that quantity and no more: the part that passed is certified while the part
that failed is held. Re-inspection and an approved waiver are both recorded,
and the original finding stays on file.

The rule is enforced on approving and on posting a payment certificate, in
the model, so an import or a server action cannot walk past it.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.2.1.0',
    'depends': ['pc_construction_billing'],
    'data': [
        'security/inspection_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'views/work_inspection_views.xml',
        'views/boq_inspection_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
