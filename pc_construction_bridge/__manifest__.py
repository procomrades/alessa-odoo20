{
    'name': "Construction - Vendor App Bridge",
    'summary': "One confirmation fills the Construction app too",
    'description': """
The Construction app and the delivery cycle, joined
===================================================

The Construction app has its own Projects, Sub Projects, WBS phases and
Work Orders, and its dashboard counts them. Nothing was writing any of
them: a villa confirmed from a quotation wrote a project, a task board and
a contract, and the Construction dashboard still read one project and two
work orders that somebody had typed in by hand months earlier.

So confirming an accepted quotation now also writes, from the same data:

* a Construction Project against the project.project the plan went on
* a Sub Project (site) for it
* a WBS phase per delivery stage, which is what those stages already are
* a Work Order per phase, with its tasks pointed at it

Nothing is typed twice and nothing is duplicated: each record is created
once and found again afterwards, so re-confirming or re-running a demo
seed does not grow a second set.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.3.0.5',
    'depends': ['pc_construction_delivery_cycle', 'tk_construction_management'],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
}
