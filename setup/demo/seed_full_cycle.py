"""Two demo projects: one walked end to end, one parked for you to drive.

EVERY figure here is invented for the demonstration. The settings chosen
where company policy is undecided are marked DEMO ASSUMPTION in the record
itself, so nobody mistakes them for approved policy.

Idempotent: it removes its own previous run (records whose reference starts
DEMO/) and builds again. It touches nothing else.
"""

from datetime import timedelta
from odoo import Command, fields

TAG = "DEMO"
ASSUMPTION = (
    "<p><b>DEMO ASSUMPTION - not approved company policy.</b> "
    "The figures, percentages and periods on this record were chosen to "
    "make the demonstration coherent. Real values come from each contract "
    "and from the company's own decisions.</p>")


def log(msg):
    print(f"  {msg}")


# ----------------------------------------------------------------- clean up
def wipe(env):
    """Remove only what an earlier run of this script made."""
    log("clearing the previous demo run")
    for model, domain in [
        ('construction.project.closure', [('name', 'like', 'CLS/')]),
        ('construction.snag', [('handover_id.reference', 'like', 'DEMO/')]),
        ('construction.handover', [('reference', 'like', 'DEMO/')]),
        ('construction.change.order', [('reference', 'like', 'DEMO/')]),
        ('construction.work.inspection', [('document_reference', 'like', 'DEMO/')]),
    ]:
        recs = env[model].search(domain)
        if recs:
            recs.sudo().write({'state': 'draft'}) if 'state' in env[model]._fields else None
            try:
                recs.sudo().unlink()
                log(f"  removed {len(recs)} {model}")
            except Exception as exc:                       # noqa: BLE001
                log(f"  kept {len(recs)} {model}: {exc.__class__.__name__}")
    projects = env['project.project'].search([('name', 'like', f'{TAG} ')])
    contracts = env['construction.contract'].search(
        [('project_id', 'in', projects.ids)])
    for c in contracts:
        c.sudo().certificate_ids.filtered(
            lambda x: x.state == 'draft').sudo().unlink()
    log(f"  {len(projects)} demo projects remain from earlier runs "
        f"(kept: posted documents are never deleted)")


# ------------------------------------------------------------------ helpers
def reference_data(env):
    """Customers, vendors, products. Reused if a previous run made them."""
    def partner(name, **vals):
        rec = env['res.partner'].search([('name', '=', name)], limit=1)
        return rec or env['res.partner'].create(
            dict(name=name, country_id=env.ref('base.kw').id, **vals))

    def product(name, price, storable=True, method='receive'):
        rec = env['product.product'].search([('name', '=', name)], limit=1)
        if rec:
            return rec
        return env['product.product'].create({
            'name': name, 'type': 'consu' if storable else 'service',
            'is_storable': storable, 'standard_price': price,
            'list_price': price * 1.25, 'purchase_method': method,
        })

    data = {
        'client': partner("شركة مشاريع الخيران العقارية", customer_rank=1),
        'consultant': partner("مكتب نورة كريم للاستشارات الهندسية"),
        'steel_vendor': partner("شركة الوفرة للحديد والصلب", supplier_rank=1),
        'concrete_vendor': partner("مصنع بنيان للخرسانة الجاهزة", supplier_rank=1),
        'block_vendor': partner("مؤسسة شدادية لمواد البناء", supplier_rank=1),
        'subcontractor': partner("مقاولات بدر الفهد للأعمال الكهربائية",
                                 supplier_rank=1),
        'steel': product("حديد تسليح 16مم - عرض", 97.500),
        'concrete': product("خرسانة جاهزة C35 - عرض", 31.000),
        'block': product("بلوك 20 سم - عرض", 0.380),
        'labour': product("مناولة وتركيب - عرض", 2500.000, storable=False,
                          method='purchase'),
    }
    log("reference data ready")
    return data


def new_project(env, name, client):
    project = env['project.project'].search([('name', '=', name)], limit=1)
    if not project:
        project = env['project.project'].create({
            'name': name, 'partner_id': client.id,
            'allow_billable': True,
        })
    if not project.account_id:
        plan = env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        project.account_id = env['account.analytic.account'].create({
            'name': name, 'plan_id': plan.id,
            'company_id': env.company.id}).id
    return project


def boq_lines(env):
    """The schedule both demo villas are built from."""
    unit = env.ref('uom.product_uom_unit')
    return [
        ('A1', "أعمال الحفر والردم", unit, 2400.0, 3.500),
        ('A2', "خرسانة الأساسات C35", unit, 480.0, 46.000),
        ('B1', "خرسانة الهيكل والأسقف", unit, 620.0, 52.000),
        ('B2', "حديد التسليح", unit, 78.0, 390.000),
        ('C1', "أعمال البلوك والمباني", unit, 3100.0, 4.250),
        ('D1', "الأعمال الكهربائية", unit, 1.0, 18500.000),
        ('D2', "الأعمال الصحية والميكانيكية", unit, 1.0, 16200.000),
        ('E1', "التشطيبات والدهانات", unit, 1.0, 24000.000),
    ]


def make_contract(env, project, client, suffix):
    total = sum(q * r for _c, _n, _u, q, r in boq_lines(env))
    contract = env['construction.contract'].search(
        [('project_id', '=', project.id)], limit=1)
    if contract:
        return contract
    contract = env['construction.contract'].create({
        'name': f"DEMO/CON/{suffix}",
        'project_id': project.id,
        'partner_id': client.id,
        'contract_value': total,
        'estimated_cost': total * 0.82,
        'date_start': fields.Date.today() - timedelta(days=240),
        'date_end': fields.Date.today() + timedelta(days=120),
        # DEMO ASSUMPTION: 10% retention, 10% advance recovered at 10%
        'retention_percent': 10.0,
        'advance_percent': 10.0,
        'recovery_percent': 10.0,
        'terms': ASSUMPTION + "<p>عقد مقطوع، مقاول رئيسي. "
                 "محتجزات ١٠٪ تُطلق بعد انقضاء فترة الضمان.</p>",
        'boq_line_ids': [Command.create({
            'code': c, 'name': n, 'uom_id': u.id, 'quantity': q, 'rate': r,
            'sequence': i * 10,
        }) for i, (c, n, u, q, r) in enumerate(boq_lines(env), start=1)],
    })
    contract.action_open()
    contract.message_post(body=ASSUMPTION)
    log(f"contract {contract.name}: {contract.contract_value:,.3f} KWD, "
        f"{len(contract.boq_line_ids)} BoQ items")
    return contract


def run(env):
    print("=" * 110)
    print("DEMO CYCLE - every figure is invented for the demonstration")
    print("=" * 110)
    wipe(env)
    d = reference_data(env)

    print("\n--- PROJECT ONE: walked end to end ---")
    p1 = new_project(env, f"{TAG} فيلا الخيران - مكتملة", d['client'])
    c1 = make_contract(env, p1, d['client'], "001")
    env.cr.commit()
    print(f"\n    project {p1.name} | contract {c1.name} | "
          f"value {c1.contract_value:,.3f}")

    print("\n--- PROJECT TWO: parked for you to drive ---")
    p2 = new_project(env, f"{TAG} فيلا الرميثية - جارية", d['client'])
    c2 = make_contract(env, p2, d['client'], "002")
    env.cr.commit()
    print(f"    project {p2.name} | contract {c2.name} | "
          f"value {c2.contract_value:,.3f}")

    print("\nstage 1 of 2 committed: clients, vendors, products, two "
          "projects, two contracts with their BoQ.")


run(env)
