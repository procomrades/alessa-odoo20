"""Seed a building/floor hierarchy on the compound and attribute its costs.

Idempotent: re-running reuses the nodes and skips cost already attributed.
"""
from odoo import Command

company = env.company
A = env['account.account']
acc = lambda c: A.search([('code', '=', c)], limit=1)
Node = env['construction.cost.node']
Budget = env['construction.cost.node.budget']

project = env['project.project'].search([('name', 'like', 'مجمع فلل')], limit=1)
if not project:
    raise SystemExit("compound project not found; run 09_major_project.py first")

TREE = [
    # code, name, type, parent code, budget {account: amount}
    ('B1', 'المبنى الأول — فلل 1-4', 'building', None, {}),
    ('B1-G', 'الدور الأرضي', 'floor', 'B1',
     {'510201': 9000.0, '510202': 5000.0, '510207': 4000.0}),
    ('B1-1', 'الدور الأول', 'floor', 'B1',
     {'510201': 7500.0, '510202': 4200.0, '510207': 3000.0}),
    ('B2', 'المبنى الثاني — فلل 5-8', 'building', None, {}),
    ('B2-G', 'الدور الأرضي', 'floor', 'B2',
     {'510201': 9000.0, '510202': 5000.0, '510207': 4000.0}),
    ('B2-1', 'الدور الأول', 'floor', 'B2',
     {'510201': 7500.0, '510202': 4200.0, '510207': 3000.0}),
    ('EXT', 'الأعمال الخارجية والتنسيق', 'zone', None,
     {'510201': 6000.0, '510203': 3500.0}),
]

nodes = {}
for code, name, ntype, parent_code, budget in TREE:
    node = Node.search([('project_id', '=', project.id), ('code', '=', code)], limit=1)
    if not node:
        node = Node.create({
            'code': code, 'name': name, 'node_type': ntype,
            'project_id': project.id,
            'parent_id': nodes[parent_code].id if parent_code else False,
        })
    nodes[code] = node
    for account_code, amount in budget.items():
        if not Budget.search([('node_id', '=', node.id),
                              ('account_id', '=', acc(account_code).id)], limit=1):
            Budget.create({'node_id': node.id,
                           'account_id': acc(account_code).id,
                           'amount': amount})

# ---- attribute the compound's existing cost to the buildings --------------
# Spread each posted cost line across the nodes, so the hierarchy shows real
# figures rather than an empty tree.
SPLIT = {
    'مواد خرسانة وحديد': [('B1-G', 0.30), ('B1-1', 0.22),
                           ('B2-G', 0.28), ('B2-1', 0.20)],
    'عمالة التنفيذ': [('B1-G', 0.28), ('B1-1', 0.24),
                       ('B2-G', 0.26), ('B2-1', 0.22)],
    'إيجار معدات وونش': [('EXT', 1.0)],
    'خدمات مساحة واختبارات': [('EXT', 1.0)],
}
AML = env['account.move.line']
column = Node._analytic_column()
attributed = 0
for label, split in SPLIT.items():
    lines = AML.search([('name', '=', label), ('parent_state', '=', 'posted'),
                        ('debit', '>', 0)])
    for line in lines:
        distribution = dict(line.analytic_distribution or {})
        already = any(
            str(nodes[c].analytic_account_id.id) in distribution for c, _ in split)
        if already:
            continue
        for code, share in split:
            distribution[str(nodes[code].analytic_account_id.id)] = share * 100.0
        line.analytic_distribution = distribution
        attributed += 1

env.cr.commit()
for n in nodes.values():
    n.invalidate_recordset()

print()
print(f"attributed {attributed} cost lines to buildings")
print(f"{'cost node':<44}{'budget':>12}{'actual':>12}{'variance':>12}{'used%':>8}")
print("-" * 90)
for code, *_ in TREE:
    n = nodes[code]
    indent = "    " if n.parent_id else ""
    print(f"{indent}{n.complete_name.split(' / ')[-1][:40]:<{44-len(indent)}}"
          f"{n.budget_total:>12,.2f}{n.actual_total:>12,.2f}"
          f"{n.variance:>12,.2f}{n.consumed_percent:>8.1f}")
print("-" * 90)
roots = [nodes[c] for c, *_ in TREE if not nodes[c].parent_id]
print(f"{'project total':<44}{sum(n.budget_total for n in roots):>12,.2f}"
      f"{sum(n.actual_total for n in roots):>12,.2f}")
