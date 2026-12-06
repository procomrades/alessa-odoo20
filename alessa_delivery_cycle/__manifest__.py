{
    'name': "Alessa - Contracting Delivery Cycle",
    'summary': "Confirming the contract writes the whole project plan",
    'description': """
Confirming a quotation writes the delivery plan by itself: the project's
stages, a task per stage carrying that stage's checklist, and the contract.
Nobody builds the plan by hand, so no two projects are planned differently.

Payment stages are what release billing. Reaching one raises the payment
certificate for its percentage of the contract, and only a project manager
may mark one reached, because marking it is what bills the customer.
    """,
    'version': '20.0.1.0.0',
    'author': "Pro Comrades",
    'category': 'Services/Project',
    'license': 'LGPL-3',
    'depends': ['alessa_contracting_billing', 'project', 'sale_project'],
    'data': [
        'security/ir.access.csv',
        'views/construction_cycle_views.xml',
        'views/sale_order_views.xml',
        'views/project_task_views.xml',
        'data/cycle_villa.xml',
    ],
    'installable': True,
    'application': False,
}
