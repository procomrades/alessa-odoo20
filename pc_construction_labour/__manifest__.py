{
    'name': 'Construction - Site Labour Costing',
    'summary': "Site hours reach the cost node they were worked on",
    'description': """
Labour, on the node it was spent on
===================================
A contracting job's cost is materials, subcontractors and labour. Two of
those already reach the cost hierarchy: a purchase line and a journal line
both carry a cost node, and the node's actual cost reads every analytic line
on its account. Labour did not arrive at all. Hours were recorded against
the project, which is one axis, and the question the site asks - what did
the north elevation's steel fixing cost - had no answer.

What this adds is deliberately small, because the machinery already exists:

* the **site rate** on the employee, and his **trade**, so a day's hours can
  be priced the way the site prices them rather than at a head-office
  average;
* the **cost node** on the timesheet line, written into the Buildings and
  Zones column that the node's own rollup already reads;
* a **daily crew sheet** - كشف عمالة الموقع اليومي - so a timekeeper enters
  one crew, one node, one day in one screen instead of a timesheet at a
  time.

It introduces no second way of carrying cost. Odoo values a timesheet as
`-unit_amount * _hourly_cost()`, and `_hourly_cost()` is overridden to read
the site rate; everything downstream - the analytic line, the node's actual,
the project's cost - is Odoo's own and unchanged. The node needed no new
rollup. What it gained is a labour figure of its own, so labour reads beside
materials rather than inside one undivided total.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.1.3.0',
    'depends': ['hr_timesheet', 'pc_construction_cost_hierarchy'],
    'data': [
        'security/labour_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'views/hr_employee_views.xml',
        'views/daily_labour_views.xml',
        'views/account_analytic_line_views.xml',
        'views/cost_node_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
