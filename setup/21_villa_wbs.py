"""Load the Kuwait villa WBS from the workbook. Idempotent.

The sheet is a real work breakdown: six stages, the WBS items under them,
their sub-items, planned hours, allocated budget in KWD, durations and tags.

It lands in two places at once, because a WBS is two things:

  the plan     project stages as the board's columns, a task per WBS item
               with its sub-items beneath it, hours, dates worked out from
               the durations in sequence, tags and the scope in the
               description
  the budget   a cost node per stage and per WBS item, each carrying its
               allocated budget, so actual cost posted to the project rolls
               up against the budget it was meant to meet

Putting the money on cost nodes rather than on tasks is deliberate: a task
says what is to be done, a cost node says what it may cost, and the hierarchy
already knows how to compare the two.

Run:  odoo shell -d alessa_contracting < 21_villa_wbs.py
"""
import datetime
from pathlib import Path

import openpyxl

from odoo import Command, _
from odoo.modules.module import get_module_path

# The workbook travels with the loader, so the project can be rebuilt on any
# machine; a copy in Downloads still wins, for working on a newer sheet.
# The repo copy is found through the addons path rather than __file__, which
# does not exist when a script is piped into odoo shell.
NAME = 'Odoo_Kuwait_Villa_WBS_Budget.xlsx'
DOWNLOADED = Path.home() / 'Downloads' / NAME
REPO = Path(get_module_path('alessa_kw_base')).parent / 'setup' / 'data' / NAME
BOOK = DOWNLOADED if DOWNLOADED.exists() else REPO
SHEET = 'Odoo Tasks Import'
START = datetime.date(2026, 1, 11)   # the villa starts after the demo's others

if not BOOK.exists():
    raise SystemExit(f"workbook not found: {BOOK}")

rows = []
for row in openpyxl.load_workbook(BOOK, data_only=True)[SHEET].iter_rows(
        min_row=2, values_only=True):
    project, stage, parent, title, hours, budget, days, tags, desc = row[:9]
    # the sheet's own instructions say to drop its totals row
    if not title or not stage:
        continue
    rows.append({
        'project': project, 'stage': stage, 'parent': parent, 'title': title,
        'hours': hours or 0.0, 'budget': budget or 0.0,
        'days': int(days or 0), 'tags': tags or '', 'desc': desc or '',
    })

project_name = rows[0]['project']
company = env.company

# ------------------------------------------------------------------ project
Project = env['project.project']
project = Project.search([('name', '=', project_name)], limit=1)
if not project:
    plan = env['account.analytic.plan'].search([('parent_id', '=', False)], limit=1)
    analytic = env['account.analytic.account'].create(
        {'name': project_name, 'plan_id': plan.id})
    project = Project.create({'name': project_name, 'account_id': analytic.id})

# ------------------------------------------------------------------- stages
# the WBS owns the board, the way a delivery cycle does
Stage = env['project.task.type']
stage_names = []
for row in rows:
    if row['stage'] not in stage_names:
        stage_names.append(row['stage'])
stages = {}
for index, name in enumerate(stage_names):
    existing = Stage.search([('name', '=', name),
                             ('project_ids', 'in', project.id)], limit=1)
    stages[name] = existing or Stage.create({
        'name': name, 'sequence': (index + 1) * 10,
        'project_ids': [Command.link(project.id)],
    })
project.type_ids = [Command.set([s.id for s in stages.values()])]

# --------------------------------------------------------------------- tags
Tag = env['project.tags']
tag_cache = {}


def tags_for(value):
    ids = []
    for label in (t.strip() for t in value.split(',') if t.strip()):
        if label not in tag_cache:
            tag_cache[label] = Tag.search([('name', '=', label)], limit=1) or \
                Tag.create({'name': label})
        ids.append(tag_cache[label].id)
    return ids


# -------------------------------------------------------------------- tasks
Task = env['project.task']
cursor = START
parents, made = {}, 0
for row in rows:
    if row['parent']:
        continue                      # children are placed in the pass below
    existing = Task.search([('project_id', '=', project.id),
                            ('name', '=', row['title'])], limit=1)
    end = cursor + datetime.timedelta(days=max(row['days'], 1))
    values = {
        'name': row['title'], 'project_id': project.id,
        'stage_id': stages[row['stage']].id,
        'allocated_hours': row['hours'],
        'date_assign': cursor, 'date_deadline': end,
        'description': row['desc'],
        'tag_ids': [Command.set(tags_for(row['tags']))],
    }
    task = existing or Task.create(values)
    if existing:
        task.write(values)
    else:
        made += 1
    parents[row['title']] = task
    cursor = end                      # the stages run in sequence, not at once

for row in rows:
    if not row['parent']:
        continue
    parent = parents.get(row['parent'])
    if not parent:
        continue
    existing = Task.search([('project_id', '=', project.id),
                            ('name', '=', row['title'])], limit=1)
    values = {
        'name': row['title'], 'project_id': project.id,
        'stage_id': parent.stage_id.id,
        'parent_id': parent.id,
        'allocated_hours': row['hours'],
        'description': row['desc'],
        'tag_ids': [Command.set(tags_for(row['tags']))],
    }
    if existing:
        existing.write(values)
    else:
        Task.create(values)
        made += 1

# ----------------------------------------------------------- cost hierarchy
Node = env['construction.cost.node']
Budget = env['construction.cost.node.budget']
cost_account = env['account.account'].search([('code', '=', '510101')], limit=1)

stage_nodes = {}
for index, name in enumerate(stage_names):
    node = Node.search([('project_id', '=', project.id),
                        ('name', '=', name)], limit=1)
    stage_nodes[name] = node or Node.create({
        'name': name, 'code': name.split('.')[0],
        'node_type': 'phase', 'project_id': project.id,
        'sequence': (index + 1) * 10,
    })

budgeted = 0
for row in rows:
    if row['parent'] or not row['budget']:
        continue                      # the parent carries the WBS item's budget
    parent_node = stage_nodes[row['stage']]
    node = Node.search([('project_id', '=', project.id),
                        ('name', '=', row['title'])], limit=1)
    if not node:
        node = Node.create({
            'name': row['title'],
            'code': row['title'].split(' ')[0],
            'node_type': 'section',
            'project_id': project.id,
            'parent_id': parent_node.id,
        })
    if not node.budget_line_ids:
        Budget.create({
            'node_id': node.id, 'amount': row['budget'],
            'account_id': cost_account.id if cost_account else False,
            'name': _("Allocated budget from the villa WBS"),
        })
        budgeted += row['budget']

env.cr.commit()

# ------------------------------------------------------------------ summary
tasks = Task.search([('project_id', '=', project.id)])
print(f"\n{project.name}")
print(f"  stages {len(project.type_ids)} | tasks {len(tasks)} "
      f"({len(tasks.filtered('parent_id'))} sub-tasks) | created this run {made}")
print(f"  planned hours {sum(tasks.mapped('allocated_hours')):,.0f}")
# sub-tasks carry no dates of their own, so only the WBS items are dated
dated = tasks.filtered('date_assign')
deadlines = tasks.filtered('date_deadline')
if dated and deadlines:
    print(f"  schedule {min(dated.mapped('date_assign')).date()} "
          f"-> {max(deadlines.mapped('date_deadline'))}")
print()
print(f"  {'stage':<42}{'budget':>12}{'tasks':>7}{'hours':>8}")
print("  " + "-" * 69)
for name in stage_names:
    node = stage_nodes[name]
    in_stage = tasks.filtered(lambda t: t.stage_id.name == name)
    print(f"  {name[:40]:<42}{node.budget_total:>12,.0f}{len(in_stage):>7}"
          f"{sum(in_stage.mapped('allocated_hours')):>8,.0f}")
print("  " + "-" * 69)
print(f"  {'TOTAL':<42}{sum(n.budget_total for n in stage_nodes.values()):>12,.0f}"
      f"{len(tasks):>7}{sum(tasks.mapped('allocated_hours')):>8,.0f}")
