"""Stage 1: reference data, and the second project's contract.

Project two is the one left mid-flight, so it needs an open contract rather
than a quotation. Its schedule is the without-basement template's, read
from the template rather than retyped.
"""

from datetime import timedelta
from odoo import Command, fields

ASSUMPTION = (
    "<p><b>DEMO ASSUMPTION - not approved company policy.</b> "
    "Retention 10%, advance 10% recovered at 10%, a 12-month defects "
    "liability period. Real values come from each contract.</p>")
TEMPLATE = 'alessa_kw_villa_templates.template_without_basement'


def log(m):
    print(f"  {m}")


def reference_data(env):
    def partner(name, **vals):
        rec = env['res.partner'].search([('name', '=', name)], limit=1)
        return rec or env['res.partner'].create(
            dict(name=name, country_id=env.ref('base.kw').id, **vals))

    def product(name, price, storable=True, method='receive'):
        rec = env['product.product'].search([('name', '=', name)], limit=1)
        return rec or env['product.product'].create({
            'name': name, 'type': 'consu' if storable else 'service',
            'is_storable': storable, 'standard_price': price,
            'list_price': price * 1.25, 'purchase_method': method})

    data = {
        'client': partner("شركة مشاريع الخيران العقارية", customer_rank=1),
        'consultant': partner("مكتب نورة كريم للاستشارات الهندسية"),
        'steel_vendor': partner("شركة الوفرة للحديد والصلب", supplier_rank=1),
        'concrete_vendor': partner("مصنع بنيان للخرسانة الجاهزة",
                                   supplier_rank=1),
        'block_vendor': partner("مؤسسة شدادية لمواد البناء", supplier_rank=1),
        'subcontractor': partner("مقاولات بدر الفهد للأعمال الكهربائية",
                                 supplier_rank=1),
        'steel': product("حديد تسليح 16مم - عرض", 97.500),
        'marble': product("رخام المالك - عرض", 0.0),
    }
    log(f"reference data: {len(data)} records in place")
    return data


def run(env):
    print("=" * 110)
    print("STAGE 1 - reference data and the second project")
    print("=" * 110)
    d = reference_data(env)
    template = env.ref(TEMPLATE)

    project = env['project.project'].search(
        [('name', '=', "DEMO فيلا الرميثية - جارية")], limit=1)
    if not project:
        project = env['project.project'].create({
            'name': "DEMO فيلا الرميثية - جارية",
            'partner_id': d['client'].id, 'allow_billable': True})
    if not project.account_id:
        plan = env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        project.account_id = env['account.analytic.account'].create({
            'name': project.name, 'plan_id': plan.id,
            'company_id': env.company.id}).id

    contract = env['construction.contract'].search(
        [('project_id', '=', project.id)], limit=1)
    if not contract:
        # the schedule is the template's, read from it rather than retyped
        items = template.sale_order_template_line_ids.filtered(
            lambda l: not l.display_type)
        boq = []
        for i, line in enumerate(items, start=1):
            boq.append(Command.create({
                'sequence': i * 10,
                'code': line.product_id.default_code or '',
                'name': line.name or line.product_id.name,
                'uom_id': line.product_uom_id.id,
                'quantity': line.product_uom_qty,
                'rate': line.product_id.list_price,
            }))
        value = sum(l.product_uom_qty * l.product_id.list_price
                    for l in items)
        contract = env['construction.contract'].create({
            'name': 'DEMO/CON/002',
            'project_id': project.id,
            'partner_id': d['client'].id,
            'contract_value': value,
            'estimated_cost': value * 0.85,
            'date_start': fields.Date.today() - timedelta(days=150),
            'date_end': fields.Date.today() + timedelta(days=210),
            'retention_percent': 10.0, 'advance_percent': 10.0,
            'recovery_percent': 10.0,
            'terms': ASSUMPTION + "<p>عقد مقطوع، مقاول رئيسي.</p>",
            'boq_line_ids': boq,
        })
        contract.action_open()
        contract.message_post(body=ASSUMPTION)
    log(f"contract {contract.name} on {template.name}")
    log(f"  {len(contract.boq_line_ids)} BoQ items, "
        f"{contract.contract_value:,.3f}, BoQ total "
        f"{contract.boq_total:,.3f}")
    env.cr.commit()
    print("\nstage 1 committed.")


run(env)
