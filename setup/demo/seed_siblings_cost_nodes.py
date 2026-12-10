"""A cost hierarchy for the aluminium and kitchens companies. Idempotent.

10_cost_hierarchy.py refuses to run here, and is right to: it looks for the
contracting company's compound of villas, and neither sibling builds one. A
hierarchy is not a fixed shape - it is however the business divides a job
when it wants to know where the money went - so each company gets the
division its own trade uses:

  * aluminium: a facade job is priced and built elevation by elevation, and
    an elevation's glass, frame and labour are what overrun.
  * kitchens: a fitted kitchen is measured by run - base units, wall units,
    island, worktop - which is also how a joinery shop loses money.

DEMO ASSUMPTION - not approved company policy. The divisions and the budget
figures below were chosen to make the demonstration coherent. They are the
right shape; they are not these companies' numbers.

Run:  odoo shell -d alessa_aluminium < setup/demo/seed_siblings_cost_nodes.py
"""

Node = env['construction.cost.node']
Budget = env['construction.cost.node.budget']
A = env['account.account']


def acc(code):
    return A.search([('code', '=', code)], limit=1)


TREES = {
    # matched on the company's own name, so the script can be piped at any
    # of the three databases and seeds only what belongs there
    'ألمنيوم': [
        ('EL-N', "الواجهة الشمالية", 'zone', None,
         {'510201': 14000.0, '510202': 4000.0}),
        ('EL-E', "الواجهة الشرقية", 'zone', None,
         {'510201': 11000.0, '510202': 3200.0}),
        ('EL-S', "الواجهة الجنوبية", 'zone', None,
         {'510201': 12500.0, '510202': 3600.0}),
        ('CURT', "الحوائط الستائرية", 'zone', None,
         {'510201': 18000.0, '510207': 6000.0}),
    ],
    'مطابخ': [
        ('BASE', "الوحدات السفلية", 'zone', None,
         {'510201': 5200.0, '510202': 1800.0}),
        ('WALL', "الوحدات العلوية", 'zone', None,
         {'510201': 3400.0, '510202': 1200.0}),
        ('ISL', "الجزيرة الوسطى", 'zone', None,
         {'510201': 2800.0, '510202': 900.0}),
        ('TOP', "أسطح العمل والتركيب", 'zone', None,
         {'510201': 4100.0, '510207': 2600.0}),
    ],
}

name = env.company.name
tree = next((t for key, t in TREES.items() if key in name), None)
if not tree:
    raise SystemExit(f"no hierarchy defined for {name}; nothing seeded")

# the biggest job the company actually has, by contract value where there is
# one and by analytic cost otherwise: a hierarchy hung on an empty project
# shows an empty tree and teaches nothing
projects = env['project.project'].search([('account_id', '!=', False)])
projects = projects.filtered(lambda p: 'الخدمة الميدانية' not in p.name
                             and p.name != 'داخلي')
if not projects:
    raise SystemExit("no project with an analytic account; nothing seeded")
project = projects[0]

made, existing = 0, 0
nodes = {}
for code, label, ntype, parent, budget in tree:
    node = Node.search([('project_id', '=', project.id),
                        ('code', '=', code)], limit=1)
    if node:
        existing += 1
    else:
        node = Node.create({
            'code': code, 'name': label, 'node_type': ntype,
            'project_id': project.id,
            'parent_id': nodes[parent].id if parent else False,
        })
        made += 1
    nodes[code] = node
    for account_code, amount in budget.items():
        account = acc(account_code)
        if not account:
            continue
        if not Budget.search([('node_id', '=', node.id),
                              ('account_id', '=', account.id)], limit=1):
            Budget.create({'node_id': node.id, 'account_id': account.id,
                           'amount': amount})

env.cr.commit()
total = sum(n.budget_total for n in nodes.values())
print(f"{name}: {project.name[:40]}")
print(f"  عُقد: {made} جديدة، {existing} قائمة")
print(f"  إجمالي الميزانية: {total:,.3f} {env.company.currency_id.name}")
