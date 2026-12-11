{
    'name': 'Building & Zone Cost Hierarchy (التسلسل التكلفي للمباني والمحاور)',
    'summary': 'A second cost axis under the project - building, zone, floor, '
               'section - with budgets, actuals and variance rolled up the tree',
    'description': """
Building and zone cost hierarchy
================================

A project is rarely one thing. A compound has buildings, a building has floors,
a floor has sections. This adds that axis **underneath** the project without
disturbing it:

    project  ->  building or zone  ->  floor, section or phase

Each node carries its own analytic account in a dedicated *Buildings & Zones*
plan, so a cost can be booked to the project **and** the building at the same
time: Odoo's analytic distribution already supports several plans at once, and
this uses that rather than working around it.

* Purchase order lines, vendor bill lines and journal items get a **Cost Node**
  field that writes the node into the analytic distribution for you.
* Timesheets and any other analytic entry can pick the building directly in the
  Buildings column.
* **Budget by node and account**, with actual and variance rolled **up** the
  tree: a floor's cost counts towards its building and its project.
* A pivot of budget against actual at any level of the hierarchy.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.1.2.0',
    'depends': ['account', 'project', 'analytic', 'purchase'],
    'data': [
        'security/cost_hierarchy_groups.xml',
        'security/ir.access.csv',
        'data/analytic_plan.xml',
        'data/budget_version_sequence.xml',
        'views/cost_element_views.xml',
        'views/cost_node_views.xml',
        'views/cost_node_budget_views.xml',
        'views/budget_version_views.xml',
        'views/cost_node_report_views.xml',
        'views/purchase_views.xml',
        'views/account_move_views.xml',
        # last: a menu can only point at an action that is already loaded.
        # This sat before cost_node_report_views.xml and the module could
        # not be installed on a new database at all - invisible on the
        # three that already had it, because the action existed there by
        # the time the menu was re-read.
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_hook',
    'installable': True,
}
