{
    'name': 'Overhead Allocation (توزيع المصاريف غير المباشرة على المشاريع)',
    'summary': 'Allocate head-office cost pools onto projects at period end, '
               'with a review step and a direct/indirect cost roll-up',
    'description': """
Overhead allocation
===================

Head-office costs that no single project pays for directly - administration,
general and administrative, premises, plant - sit in **cost pools**. At the end
of a period an allocation run spreads each pool across the projects that were
live, using a driver you choose:

* **share of direct cost** - the projects that consumed the most bear the most;
* **share of revenue**;
* **equal split** across live projects;
* **headcount**, taken from the people who booked time to each project;
* **manual weights**, when the split is a management judgement.

The entry moves the cost rather than inventing it: each project is debited to
*project indirect costs*, and the pool's own expense accounts are credited in
proportion to what each contributed. No new accounts, and the profit and loss
is unchanged in total.

A run must be reviewed by someone other than whoever prepared it, and a period
cannot be allocated twice for the same pool.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.1.0.4',
    'depends': ['account', 'project', 'analytic'],
    'data': [
        'security/overhead_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'views/overhead_pool_views.xml',
        'views/overhead_allocation_views.xml',
        'views/project_cost_rollup_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_hook',
    'installable': True,
}
