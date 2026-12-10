{
    'name': 'Field Service on Project & Maintenance (الخدمة الميدانية)',
    'summary': 'Site visits run as project tasks: scheduling and dispatch, '
               'worksheets, materials, time, customer signature and a service report',
    'description': """
Field service on Project and Maintenance
========================================

Odoo's Field Service app is not part of this installation. Rather than leave the
capability out, this builds the same working parts on **Project** and
**Maintenance**, which are:

* **Scheduling and dispatch** - a service task has a scheduled start, a duration
  and assigned technicians, and appears on the calendar and the Gantt view that
  Project already provides. Dispatching stamps who sent it and when.
* **Worksheet templates** - a checklist per kind of visit, copied onto the task
  when it is scheduled. A visit cannot be completed with checks outstanding.
* **Materials used on site**, costed to the project's analytic account.
* **Time on site** - from timesheets where they are installed, otherwise from
  the recorded start and end of the visit.
* **Customer signature** captured on the task, with the signatory's name and the
  time it was given. A visit cannot be completed unsigned.
* **A bilingual service report** to leave with the customer.
* **Maintenance** - a visit can raise a maintenance request against the
  equipment it touched, so recurring faults are visible.
* **Sales** - a confirmed order can raise its service visits in one step.

What this does **not** do, and should not be presented as doing: route
optimisation. A task links through to the site on a map, which is a navigation
aid, not GPS dispatching.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Services/Field Service',
    'version': '20.0.1.2.0',
    # sale_project owns project.task.sale_order_id; without it in depends
    # this module can load first and the field will not exist yet
    'depends': ['project', 'maintenance', 'sale_management',
                'sale_project', 'analytic'],
    'data': [
        'security/ir.access.csv',
        'data/fsm_data.xml',
        'report/fsm_service_report.xml',
        'views/fsm_worksheet_template_views.xml',
        'views/project_task_views.xml',
        'views/project_project_views.xml',
        'views/sale_order_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
}
