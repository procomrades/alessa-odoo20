{
    'name': "Alessa Construction — One App",
    'summary': "The Construction app's menus open the governed records",
    'description': """
One place per job, not four
===========================

The Construction app kept its own Contracts, Quality Checks, Subcontracts
and Budgets, and this suite kept its own beside them in a separate
Contracting app. Four pairs doing the same work from two menus, which is
how a figure ends up recorded twice and reconciled never.

This module makes the Construction app the single entry point:

* its **Budgets** menu opens the governed budget versions - the ones that
  are approved, superseded and never overwritten
* its **Quality Checks** gains Work Inspections, which hold a measured
  quantity rather than a resource line
* its **Contracts** gains the main contract with the client, the payment
  certificates, variations, handovers and closure
* its **Subcontracts** gains the subcontractor agreements and their
  four-stage certificates

Nothing is copied and no record moves: the menus point at the models that
already hold the data. The separate Contracting and Subcontractors roots
are retired, so there is one way in rather than two.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.2.1.0',
    'depends': [
        'tk_construction_management',
        'alessa_contracting_billing',
        'alessa_work_inspection',
        'alessa_project_lifecycle',
        'alessa_subcontractor_ipc',
        'alessa_cost_hierarchy',
    ],
    'data': ['views/menus.xml'],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
}
