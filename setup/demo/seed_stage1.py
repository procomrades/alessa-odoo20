"""Stage 1: reference data, and the second project - also from a quotation.

Its contract used to be created directly, which left it with no task board:
nothing had planned one. So it starts where the first one does, at an
opportunity, and is simply left mid-flight instead of being carried to
closure.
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
    print("STAGE 1 - reference data, and the second project from a quotation")
    print("=" * 110)
    d = reference_data(env)
    template = env.ref(TEMPLATE)
    estimator = env['res.users'].search([('login', '=', 'demo.estimator')],
                                        limit=1)
    director = env['res.users'].search([('login', '=', 'demo.director')],
                                       limit=1)
    cycle = env['construction.cycle'].search(
        [('name', '=', "DEMO تسليم فيلا سكنية")], limit=1)

    contract = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/002')], limit=1)
    if contract:
        log(f"{contract.name} already built")
        env.cr.commit()
        return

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

    lead = env['crm.lead'].search(
        [('name', 'like', 'DEMO فيلا الرميثية')], limit=1)
    if not lead:
        lead = env['crm.lead'].with_user(estimator or env.user).create({
            'name': "DEMO فيلا الرميثية - 3 أدوار بدون سرداب",
            'type': 'opportunity', 'partner_id': d['client'].id,
            'cycle_id': cycle.id if cycle else False,
            'expected_revenue': 360000.0, 'probability': 70.0,
            'description': ASSUMPTION})

    order = env['sale.order'].with_user(estimator or env.user).with_context(
        **lead.action_new_quotation().get('context', {})).create({
            'partner_id': d['client'].id,
            'project_id': project.id,
            'sale_order_template_id': template.id,
            'date_order': fields.Datetime.now() - timedelta(days=170),
            'note': ASSUMPTION + "<p>عقد مقطوع، مقاول رئيسي.</p>"})
    order._onchange_sale_order_template_id()
    for line in order.order_line:
        if not line.display_type and line.product_id.default_code:
            line.boq_code = line.product_id.default_code
    order.with_user(director or env.user).action_internal_approval()
    order.with_user(estimator or env.user).write({
        'acceptance_mode': 'document',
        'acceptance_reference': 'DEMO/LOA/2026/091',
        'acceptance_date': fields.Date.today() - timedelta(days=165)})
    order.with_user(estimator or env.user).action_record_acceptance()
    if not order.project_id:
        order.sudo().project_id = project.id
    order.with_user(estimator or env.user).action_confirm()
    order.invalidate_recordset()
    contract = order.construction_contract_id
    contract.sudo().write({
        'name': 'DEMO/CON/002',
        'retention_percent': 10.0, 'advance_percent': 10.0,
        'recovery_percent': 10.0,
        'date_start': fields.Date.today() - timedelta(days=150),
        'date_end': fields.Date.today() + timedelta(days=210),
        'estimated_cost': contract.contract_value * 0.85})
    contract.sudo().message_post(body=ASSUMPTION)
    lead.with_user(estimator or env.user).action_set_won()

    tasks = env['project.task'].search_count([('project_id', '=', project.id)])
    log(f"contract {contract.name} from {order.name} on {template.name}")
    log(f"  {len(contract.boq_line_ids)} BoQ items, "
        f"{contract.contract_value:,.3f}, BoQ total {contract.boq_total:,.3f}")
    log(f"  board planned: {tasks} tasks")
    env.cr.commit()
    print("\nstage 1 committed.")


run(env)
