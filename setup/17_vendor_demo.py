"""Seed the vendor construction module end to end. Idempotent.

The Alessa modules were seeded first, so tk_construction_management was left
almost empty: one site and one sub project, neither finished, no work types,
no departments, no budget, no phases, no work orders. This walks the module's
own chain in the order its menus present it:

    Configurations -> Projects (site) -> Sub Projects -> Budgets
    -> Rate Analysis -> Executions (phases) -> Operations (work orders,
    requisitions)

Every stage is advanced with the module's own action methods rather than by
writing the state field, so the demo follows the same path a user does.

Run:  odoo shell -d <db> < 17_vendor_demo.py
"""
from odoo import Command

company = env.company
today = env.cr.now().date()
day = lambda n: today + __import__('datetime').timedelta(days=n)
user = env.user


def one(model, domain, values):
    """Find by domain or create, so the script can be re-run."""
    record = env[model].search(domain, limit=1)
    if record:
        record.write(values)
        return record
    return env[model].create(values)


# ---------------------------------------------------------------- configuration
WORK_TYPES = {
    'أعمال الحفر والردم': ['حفر', 'ردم ودك'],
    'الأعمال الخرسانية': ['قواعد', 'أعمدة', 'سقف'],
    'أعمال البلوك واللياسة': ['بناء بلوك', 'لياسة داخلية', 'لياسة خارجية'],
    'الأعمال الكهربائية': ['تمديدات', 'تأسيس لوحات'],
    'أعمال التشطيبات': ['دهانات', 'أرضيات', 'أبواب ونوافذ'],
}
types = {}
for title, subs in WORK_TYPES.items():
    sub_ids = [one('job.sub.category', [('name', '=', s)], {'name': s}).id for s in subs]
    types[title] = one('job.type', [('name', '=', title)],
                       {'name': title, 'sub_category_ids': [Command.set(sub_ids)]})

DEPARTMENTS = ['إدارة المشاريع', 'المشتريات', 'ضبط الجودة']
departments = {d: one('construction.department', [('name', '=', d)],
                      {'name': d, 'manager_ids': [Command.set([user.id])],
                       'user_ids': [Command.set([user.id])]})
               for d in DEPARTMENTS}

for risk in ['حريق', 'إصابة عمل', 'تأخر التوريد']:
    one('insurance.risk', [('name', '=', risk)], {'name': risk})
for doc in ['إجازة بناء', 'شهادة إتمام', 'موافقة البلدية']:
    one('site.document.type', [('name', '=', doc)], {'name': doc})

# ------------------------------------------------------------------- products
uom_unit = env.ref('uom.product_uom_unit')
uom_hour = env.ref('uom.product_uom_hour')
uom_m3 = env.ref('uom.product_uom_cubic_meter', raise_if_not_found=False) or uom_unit
uom_m2 = env.ref('uom.product_uom_square_meter', raise_if_not_found=False) or uom_unit
MATERIALS = [
    ('حديد تسليح 12مم', 0.420), ('خرسانة جاهزة C30', 28.0),
    ('بلوك 20 سم', 0.350), ('أسمنت بورتلاندي', 1.900), ('رمل مغسول', 12.0),
]
EQUIPMENT = [('حفارة', 45.0), ('رافعة برجية', 65.0)]
LABOUR = [('عامل بناء', 2.250), ('كهربائي', 3.500)]
OVERHEAD = [('إيجار مكتب الموقع', 300.0)]


def product(name, price, flag, uom, storable):
    values = {
        'name': name, 'list_price': price, 'standard_price': price,
        'type': 'consu', 'is_storable': storable,
        'uom_id': uom.id, 'purchase_ok': True, flag: True,
    }
    return one('product.product', [('name', '=', name)], values)


materials = [product(n, p, 'is_material', uom_unit, True) for n, p in MATERIALS]
equipment = [product(n, p, 'is_equipment', uom_hour, False) for n, p in EQUIPMENT]
labour = [product(n, p, 'is_labour', uom_hour, False) for n, p in LABOUR]
overhead = [product(n, p, 'is_overhead', uom_unit, False) for n, p in OVERHEAD]

warehouse = env['stock.warehouse'].search([('company_id', '=', company.id)], limit=1)

# ----------------------------------------------------------------------- site
site = env['tk.construction.site'].search([], limit=1)
site.write({
    'warehouse_id': warehouse.id,
    'start_date': day(-120), 'end_date': day(240),
    'street': 'قطعة 3، شارع 12، قسيمة 15', 'city': 'الفنيطيس', 'zip': '47000',
    'country_id': env.ref('base.kw').id,
    'phone': '+965 2228 2999', 'email': 'projects@alessa-demo.test',
    'longitude': '48.0892', 'latitude': '29.2538',
})
if not site.site_dimension_ids:
    site.site_dimension_ids = [Command.create({
        'name': 'قطعة الفيلا', 'length': 25.0, 'width': 16.0})]
if not site.stakeholder_ids:
    owner = one('res.partner', [('name', '=', 'المالك — عبدالعزيز راشد')],
                {'name': 'المالك — عبدالعزيز راشد', 'stack_holder': True,
                 'phone': '+965 9900 1122'})
    consultant = one('res.partner', [('name', '=', 'مكتب الفيحاء للاستشارات الهندسية')],
                     {'name': 'مكتب الفيحاء للاستشارات الهندسية', 'stack_holder': True})
    site.stakeholder_ids = [
        Command.create({'stakeholder_id': owner.id, 'percentage': 100.0}),
        Command.create({'stakeholder_id': consultant.id, 'percentage': 0.0}),
    ]
if site.status == 'draft':
    site.status = 'in_progress'

# ---------------------------------------------------------------- sub project
sub = env['tk.construction.project'].search([('construction_site_id', '=', site.id)], limit=1)
employee = env['hr.employee'].search([], limit=1)
sub.write({
    'warehouse_id': warehouse.id,
    'start_date': day(-90), 'end_date': day(180),
    'code': 'ALS-VILLA-01',
    'department_id': departments['إدارة المشاريع'].id,
    'manager_ids': [Command.set([user.id])],
    'user_id': user.id,
    'engineer_ids': [Command.set(employee.ids)] if employee else False,
    'street': site.street, 'city': site.city,
    'country_id': site.country_id.id,
})

# BoQ lines on the sub project, one per work type
if not sub.boq_budget_ids:
    sub.boq_budget_ids = [Command.create({
        'activity_id': t.id, 'qty': qty,
        'sub_activity_ids': [Command.set(t.sub_category_ids.ids)],
    }) for t, qty in [
        (types['أعمال الحفر والردم'], 400.0),
        (types['الأعمال الخرسانية'], 320.0),
        (types['أعمال البلوك واللياسة'], 1800.0),
        (types['الأعمال الكهربائية'], 1.0),
        (types['أعمال التشطيبات'], 400.0),
    ]]

print("seeded configuration, products, site and sub project")
env.cr.commit()


# --------------------------------------------------------------- rate analysis
# The rate analysis is the spine of this module: project.budget.budget is
# computed as total_qty x rate_analysis.total_amount, so a budget line without
# one is worth nothing. Analysis line quantities are integers, so each rate is
# stated once per unit of work with the component cost in the price.
RATES = {
    # work type: (unit price per unit of work, material, equipment, labour, overhead)
    'أعمال الحفر والردم': (uom_m3, [], [(equipment[0], 2.500)], [(labour[0], 1.000)], []),
    'الأعمال الخرسانية': (uom_m3, [(materials[1], 28.0), (materials[0], 7.000)],
                          [(equipment[1], 4.000)], [(labour[0], 2.000)], [(overhead[0], 1.000)]),
    'أعمال البلوك واللياسة': (uom_m2, [(materials[2], 4.375), (materials[3], 0.475)],
                               [], [(labour[0], 1.350)], [(overhead[0], 0.050)]),
    'الأعمال الكهربائية': (uom_unit, [(materials[0], 700.0)], [], [(labour[1], 3500.0)], []),
    'أعمال التشطيبات': (uom_m2, [(materials[4], 18.0)], [], [(labour[0], 9.000)],
                        [(overhead[0], 1.000)]),
}
rates = {}
for title, (unit, mats, equips, labs, over) in RATES.items():
    name = f"تحليل سعر — {title}"
    rate = one('rate.analysis', [('name', '=', name)], {
        'name': name, 'site_id': site.id, 'project_id': sub.id,
        'activity_id': types[title].id, 'unit_id': unit.id, 'date': today,
    })
    for field, rows in (('material_analysis_ids', mats),
                        ('equipment_analysis_ids', equips),
                        ('labour_analysis_ids', labs),
                        ('overhead_analysis_ids', over)):
        if rows and not rate[field]:
            rate[field] = [Command.create({
                'product_id': p.id, 'qty': 1, 'price': price}) for p, price in rows]
    rates[title] = rate
    print(f"  rate {title[:26]:<28} {rate.total_amount:>10,.3f} / {unit.name}")

# --------------------------------------------------------------------- budget
BOQ = [
    ('أعمال الحفر والردم', 400.0),
    ('الأعمال الخرسانية', 320.0),
    ('أعمال البلوك واللياسة', 1800.0),
    ('الأعمال الكهربائية', 1.0),
    ('أعمال التشطيبات', 400.0),
]
budget = one('sub.project.budget', [('sub_project_id', '=', sub.id)], {
    'name': f"ميزانية {sub.name}",
    'site_id': site.id, 'sub_project_id': sub.id,
    'start_date': sub.start_date, 'end_date': sub.end_date,
})
if not budget.budget_line_ids:
    budget.budget_line_ids = [Command.create({
        'site_id': site.id, 'project_id': sub.id,
        'job_type_id': types[title].id,
        'sub_category_ids': [Command.set(types[title].sub_category_ids.ids)],
        'boq_qty': qty, 'rate_analysis_id': rates[title].id,
    }) for title, qty in BOQ]
sub.budget_id = budget.id

if budget.status == 'draft':
    budget.action_department_approval()
if budget.status == 'waiting_approval':
    budget.action_approve_budget()
print(f"\nbudget {budget.name} — {budget.status}, {len(budget.budget_line_ids)} lines")
for line in budget.budget_line_ids:
    print(f"  {line.job_type_id.name[:26]:<28} qty {line.boq_qty:>8,.0f} "
          f"x {line.price_per_qty:>9,.3f} = {line.budget:>12,.2f}")
print(f"  {'TOTAL':<28} {budget.total_budget_amount:>36,.2f}")

# ----------------------------------------------------- executions: cost phases
# each phase is costed below its budget line, so the demo shows work running to
# budget rather than over it
PHASES = [
    ('الأعمال الخرسانية', 'المرحلة الأولى — الهيكل الخرساني', -80, -20, 'complete',
     [(materials[1], 200, 28.0), (materials[0], 9000, 0.420)],
     [(equipment[1], 24, 65.0)], [(labour[0], 600, 2.250)], [(overhead[0], 2, 300.0)]),
    ('أعمال البلوك واللياسة', 'المرحلة الثانية — البلوك واللياسة', -30, 60, 'in_progress',
     [(materials[2], 12000, 0.350), (materials[3], 300, 1.900)],
     [], [(labour[0], 1200, 2.250)], [(overhead[0], 2, 300.0)]),
    ('الأعمال الكهربائية', 'المرحلة الثالثة — الأعمال الكهربائية', 45, 120, 'approved',
     [], [], [(labour[1], 160, 3.500)], []),
]
phases = []
for work_type, title, start, end, target, mats, equips, labs, over in PHASES:
    phase = one('job.costing', [('title', '=', title)], {
        'title': title, 'site_id': site.id, 'project_id': sub.id,
        'activity_id': types[work_type].id,
        'sub_work_type_ids': [Command.set(types[work_type].sub_category_ids.ids)],
        'department_id': departments['إدارة المشاريع'].id,
        'manager_ids': [Command.set([user.id])], 'user_id': user.id,
        'create_date': day(start), 'close_date': day(end),
    })
    if mats and not phase.cost_material_ids:
        phase.cost_material_ids = [Command.create({
            'material_id': p.id, 'qty': q, 'cost': c}) for p, q, c in mats]
    # the three cost line models do not share a shape: equipment keys its
    # product as equipment_id and measures qty, labour measures hours
    for field, rows, link, qty_field in (
            ('cost_equipment_ids', equips, 'equipment_id', 'qty'),
            ('cost_labour_ids', labs, 'product_id', 'hours'),
            ('cost_overhead_ids', over, 'product_id', 'qty')):
        if rows and not phase[field]:
            phase[field] = [Command.create({
                link: p.id, qty_field: q, 'cost': c}) for p, q, c in rows]
    # walk the module's own buttons up to the state this phase should sit in
    ladder = ['draft', 'waiting_approval', 'approved', 'in_progress', 'complete']
    steps = {'waiting_approval': phase.action_department_approval,
             'approved': phase.action_approve_phase,
             'in_progress': phase.action_in_progress,
             'complete': phase.action_complete_phase}
    while ladder.index(phase.status) < ladder.index(target):
        steps[ladder[ladder.index(phase.status) + 1]]()
    phases.append(phase)

print("\nphases")
for phase in phases:
    total = (phase.material_total_cost + phase.equipment_total_cost
             + phase.labour_total_cost + phase.overhead_total_cost)
    print(f"  {phase.name:<22}{phase.title[:30]:<32}{phase.status:<14}{total:>11,.2f}")

# ------------------------------------------------ operations: work orders, MRQ
vendor = one('res.partner', [('name', '=', 'شركة الصفاة لمواد البناء')], {
    'name': 'شركة الصفاة لمواد البناء', 'supplier_rank': 1,
    'phone': '+965 2233 4455',
})
ORDERS = [
    (1, 'تنفيذ بناء البلوك — الدور الأرضي', [(materials[2], 9000, 0.350),
                                              (materials[3], 180, 1.900)]),
    (1, 'لياسة داخلية — الدور الأرضي', [(materials[3], 120, 1.900),
                                         (materials[4], 40, 12.0)]),
]
orders = []
for phase_index, title, mats in ORDERS:
    phase = phases[phase_index]
    order = one('job.order', [('title', '=', title)], {
        'title': title, 'site_id': site.id, 'project_id': sub.id,
        'job_sheet_id': phase.id, 'work_type_id': phase.activity_id.id,
        'warehouse_id': warehouse.id,
        'department_id': departments['إدارة المشاريع'].id,
        'manager_ids': [Command.set([user.id])], 'user_id': user.id,
        'start_date': day(-20), 'end_date': day(40),
        'task_name': title, 'task_desc': f"أمر عمل ضمن {phase.title}",
    })
    if not order.material_order_ids:
        order.material_order_ids = [Command.create({
            'material_id': p.id, 'qty': q, 'remain_qty': q, 'price': c})
            for p, q, c in mats]
    orders.append(order)

# the first work order requests its material through the module's own button
first = orders[0]
mrq = env['material.requisition'].search([('work_order_id', '=', first.id)], limit=1)
if not mrq:
    first.action_request_material()
    mrq = env['material.requisition'].search([('work_order_id', '=', first.id)], limit=1)
if mrq.stage == 'draft':
    mrq.action_department_approval()

# approval refuses while the material is not covered, and asks for the purchase
# order first: that is the module's control, so the demo follows it
if mrq.stage == 'department_approval' and not mrq.material_purchase_ids:
    mrq.material_purchase_ids = [Command.create({
        'product_id': line.material_id.id, 'qty': line.qty,
        'price': line.material_id.standard_price,
        'vendor_id': vendor.id, 'purchase_warehouse_id': warehouse.id,
    }) for line in mrq.material_line_ids]
if mrq.material_purchase_ids and not mrq.material_purchase_ids[0].purchase_order_id:
    mrq.action_create_purchase_order()
pos = mrq.material_purchase_ids.mapped('purchase_order_id')
for po in pos:
    if po.state in ('draft', 'sent'):
        po.button_confirm()

print("\noperations")
for order in orders:
    print(f"  work order {order.name:<22}{order.title[:30]:<32}{order.state}")
print(f"  requisition {mrq.name:<21}stage {mrq.stage:<22}"
      f"lines {len(mrq.material_line_ids)}")
for po in pos:
    print(f"  purchase order {po.name:<18}{po.state:<12}{po.amount_total:>10,.3f} "
          f"{po.currency_id.name}")

env.cr.commit()
print("\nvendor demo seeded")

# receiving the goods is what lets the requisition approve: it only approves
# once forecast quantity covers what was asked for
for po in pos:
    for picking in po.picking_ids.filtered(lambda p: p.state not in ('done', 'cancel')):
        picking.action_confirm()
        picking.action_assign()
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
        picking.button_validate()
if mrq.stage == 'department_approval':
    mrq.action_approve_requisition()

print(f"\n  receipts: "
      f"{', '.join(p.name + ' ' + p.state for po in pos for p in po.picking_ids) or '-'}")
print(f"  requisition {mrq.name} now at stage {mrq.stage}")
print(f"  work order {orders[0].name} now at state {orders[0].state}")
env.cr.commit()

# --------------------------------------------------- close the loop on spend
# budget utilisation counts work order lines only once the work order is
# complete, so the first order is taken all the way through
if orders[0].state == 'material_arrive':
    orders[0].action_in_progress()
if orders[0].state == 'in_progress':
    orders[0].action_complete_work_order()

# the sub project walks its own stages
for stage in ('Planning', 'Procurement', 'Construction'):
    if sub.stage != stage:
        sub.stage = stage

budget.invalidate_recordset()
print(f"\n  sub project stage {sub.stage} | progress {sub.project_progress:.1f}%")
print(f"  budget {budget.total_budget_amount:,.2f} | used "
      f"{budget.utilization_amount:,.2f} ({budget.progress:.1f}%)")
print(f"  work order {orders[0].name} state {orders[0].state}")
env.cr.commit()
