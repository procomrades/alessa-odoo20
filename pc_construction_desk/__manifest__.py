{
    'name': "Construction - Project Desk",
    'summary': "One screen per job, and menus that follow the cycle",
    'description': """
The job is the screen
=====================

Fourteen menus organised by record type meant that following one villa took
six of them and a filter each time, and nothing anywhere answered the only
question a manager actually asks: what is waiting for me.

This module adds the job screen - contract, board, certificates, drawings,
inspections, variations, handover and closure for one project, with its
figures above them - and a "what is waiting" panel written as sentences
rather than counters. "3 certificates" tells nobody anything; "IPC/2026/1277
is approved and not posted, so the customer has not been billed" tells them
where to go.

The menus are also regrouped to read as the job runs: tendering, contract,
planning, execution, billing, handover. And the module's own features that
nothing connects - rate analysis, job costing, the operations group - are
hidden rather than left to look like part of the cycle.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.3.0.3',
    'depends': ['pc_construction_menus', 'pc_construction_drawing_cycle',
                'pc_construction_subcontract', 'purchase'],
    'data': ['views/project_desk_views.xml', 'views/menus.xml'],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
}
