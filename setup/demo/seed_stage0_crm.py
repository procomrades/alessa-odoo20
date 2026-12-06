"""Stage 0: the half of the cycle that comes before the contract.

Opportunity -> quotation -> three revisions -> internal price approval ->
the customer's recorded acceptance -> confirmation, which writes the
project, its task board, and the contract with the quotation's own bill of
quantities. Nothing is typed twice.

Run after demo_reset.py and before seed_full_cycle.py.
"""

from datetime import timedelta
from odoo import Command, fields

ASSUMPTION = "<p><b>DEMO ASSUMPTION - not approved company policy.</b></p>"


def log(m):
    print(f"  {m}")


def boq(env):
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


def run(env):
    print("=" * 110)
    print("STAGE 0 - opportunity to contract")
    print("=" * 110)

    estimator = env['res.users'].search([('login', '=', 'demo.estimator')],
                                        limit=1)
    director = env['res.users'].search([('login', '=', 'demo.director')],
                                       limit=1)
    if not estimator:
        print("  demo users are missing: run seed_stage2.py's user block "
              "first, or just run stage 2 after this one")
    client = env['res.partner'].search(
        [('name', '=', "شركة مشاريع الخيران العقارية")], limit=1)
    if not client:
        client = env['res.partner'].create({
            'name': "شركة مشاريع الخيران العقارية", 'customer_rank': 1,
            'country_id': env.ref('base.kw').id})

    # ------------------------------------------------- the delivery cycle
    cycle = env['construction.cycle'].search(
        [('name', '=', "DEMO تسليم فيلا سكنية")], limit=1)
    if not cycle:
        cycle = env['construction.cycle'].create({
            'name': "DEMO تسليم فيلا سكنية",
            'stage_ids': [
                Command.create({'sequence': 10, 'name': "التصميم والتراخيص",
                                'checklist': "اعتماد المخططات\nرخصة البناء"}),
                Command.create({'sequence': 20, 'name': "الحفر والأساسات",
                                'checklist': "حفر\nخرسانة عادية\nأساسات",
                                'is_payment_stage': True,
                                'payment_percent': 20.0}),
                Command.create({'sequence': 30, 'name': "الهيكل والأسقف",
                                'checklist': "أعمدة\nأسقف\nسلالم",
                                'is_payment_stage': True,
                                'payment_percent': 35.0}),
                Command.create({'sequence': 40, 'name': "المباني والتمديدات",
                                'checklist': "بلوك\nكهرباء\nصحي",
                                'is_payment_stage': True,
                                'payment_percent': 25.0}),
                Command.create({'sequence': 50, 'name': "التشطيبات",
                                'checklist': "دهانات\nأرضيات\nأبواب",
                                'is_payment_stage': True,
                                'payment_percent': 20.0}),
                Command.create({'sequence': 60, 'name': "التسليم والضمان",
                                'checklist': "محضر تسليم\nقائمة ملاحظات"}),
            ],
        })
    log(f"cycle {cycle.name}: {len(cycle.stage_ids)} stages, payment "
        f"percentages total {sum(cycle.stage_ids.mapped('payment_percent')):.0f}%")

    # ------------------------------------------------------ the opportunity
    lead = env['crm.lead'].search(
        [('name', 'like', 'DEMO فيلا الخيران')], limit=1)
    if not lead:
        lead = env['crm.lead'].with_user(estimator or env.user).create({
            'name': "DEMO فيلا الخيران - مناقصة خاصة",
            'type': 'opportunity',
            'partner_id': client.id,
            'cycle_id': cycle.id,
            'expected_revenue': 170000.0,
            'probability': 60.0,
            'date_deadline': fields.Date.today() - timedelta(days=600),
            'description': ASSUMPTION + "<p>فيلا سكنية بمساحة ٧٥٠ م٢، "
                           "دعوة خاصة من المالك بعد زيارة الموقع.</p>",
        })
    log(f"opportunity {lead.name}")
    log(f"  cycle on the opportunity: {lead.cycle_id.name}")
    log(f"  expected {lead.expected_revenue:,.3f}, "
        f"probability {lead.probability:.0f}%")

    # ------------------------------------------- the project the plan goes on
    project = env['project.project'].search(
        [('name', '=', "DEMO فيلا الخيران - مكتملة")], limit=1)
    if not project:
        project = env['project.project'].create({
            'name': "DEMO فيلا الخيران - مكتملة",
            'partner_id': client.id, 'allow_billable': True})
    if not project.account_id:
        plan = env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        project.account_id = env['account.analytic.account'].create({
            'name': project.name, 'plan_id': plan.id,
            'company_id': env.company.id}).id

    # ------------------------------------------------- quotation, revision 1
    ctx = lead.action_new_quotation().get('context', {})
    rev1 = env['sale.order'].with_user(estimator or env.user).with_context(
        **ctx).create({
            'partner_id': client.id,
            'project_id': project.id,
            'date_order': fields.Datetime.now() - timedelta(days=640),
            'note': ASSUMPTION + "<p>عقد مقطوع، مقاول رئيسي. محتجزات ١٠٪ "
                    "تُطلق بعد انقضاء فترة الضمان. دفعة مقدمة ١٠٪ تُستردّ "
                    "بنسبة ١٠٪ من كل مستخلص.</p>",
            'order_line': [Command.create({
                'name': name, 'boq_code': code,
                'product_uom_qty': qty, 'price_unit': rate,
            }) for code, name, _u, qty, rate in boq(env)],
        })
    log(f"\nquotation {rev1.name} raised from the opportunity")
    log(f"  cycle inherited: {rev1.cycle_id.name}")
    log(f"  opportunity link: {rev1.opportunity_id.name}")
    log(f"  {len(rev1.order_line)} BoQ items, {rev1.amount_untaxed:,.3f}")

    # ------------------------------------------------------ internal approval
    rev1.with_user(director or env.user).action_internal_approval()
    log(f"  internally approved by {rev1.internal_approval_uid.name} - "
        f"which is not the customer accepting")

    # -------------------------------------------- revision 2: client pushback
    rev2 = env['sale.order'].browse(
        rev1.with_user(estimator or env.user).action_new_revision()['res_id'])
    rev2.with_user(estimator or env.user).write({
        'revision_reason': "المالك طلب تخفيض بند التشطيبات وتثبيت "
                           "سعر الحديد.",
        'date_order': fields.Datetime.now() - timedelta(days=630)})
    finishes = rev2.order_line.filtered(lambda l: l.boq_code == 'E1')
    finishes.price_unit = 21500.0
    log(f"\nrevision {rev2.name} (#{rev2.revision_number}): "
        f"{rev2.amount_untaxed:,.3f}")
    log(f"  {rev1.name} is now {rev1.state}, and its figures are frozen at "
        f"{rev1.amount_untaxed:,.3f}")

    # ------------------------------------------- revision 3: the agreed one
    rev3 = env['sale.order'].browse(
        rev2.with_user(estimator or env.user).action_new_revision()['res_id'])
    rev3.with_user(estimator or env.user).write({
        'revision_reason': "إعادة التشطيبات لمواصفتها الأصلية مقابل "
                           "تثبيت سعر الحديد لمدة ٦ أشهر.",
        'date_order': fields.Datetime.now() - timedelta(days=625)})
    rev3.order_line.filtered(lambda l: l.boq_code == 'E1').price_unit = 24000.0
    rev3.with_user(director or env.user).action_internal_approval()
    log(f"revision {rev3.name} (#{rev3.revision_number}): "
        f"{rev3.amount_untaxed:,.3f}, approved internally")
    log(f"  the chain is {len(rev3._revision_chain())} revisions, reachable "
        f"from any of them")

    # ---------------------------------------- the customer actually accepts
    rev3.with_user(estimator or env.user).write({
        'acceptance_mode': 'document',
        'acceptance_reference': 'DEMO/LOA/2025/118',
        'acceptance_date': fields.Date.today() - timedelta(days=622)})
    rev3.with_user(estimator or env.user).action_record_acceptance()
    log(f"\ncustomer acceptance recorded: "
        f"{dict(rev3._fields['acceptance_mode'].selection)[rev3.acceptance_mode]}"
        f", reference {rev3.acceptance_reference}, "
        f"by {rev3.acceptance_uid.name}")
    log(f"  is_customer_accepted = {rev3.is_customer_accepted}")

    # ------------------------------------------------ confirm: the plan lands
    # project_id does not survive the copy a revision is made by, so the
    # accepted revision is pointed at the project before it is confirmed
    if not rev3.project_id:
        rev3.sudo().project_id = project.id
        log("  project re-attached: a revision is a copy, and project_id "
            "does not copy")

    # the salesperson confirms, because the customer accepted: that is
    # whose job it is, and the contract is written by the system
    rev3.with_user(estimator or env.user).action_confirm()
    rev3.invalidate_recordset()
    contract = rev3.construction_contract_id
    contract.sudo().write({'name': 'DEMO/CON/001'})
    log(f"\nconfirmed. The system wrote:")
    log(f"  project  {rev3.project_id.name}")
    log(f"  tasks    {env['project.task'].search_count([('project_id', '=', project.id)])} "
        f"from the cycle's stages")
    log(f"  contract {contract.name}, value {contract.contract_value:,.3f}, "
        f"{len(contract.boq_line_ids)} BoQ items")
    log(f"  terms copied onto the contract: "
        f"{'yes' if contract.terms else 'no'}")
    contract.sudo().write({
        'retention_percent': 10.0, 'advance_percent': 10.0,
        'recovery_percent': 10.0,
        'date_start': fields.Date.today() - timedelta(days=620),
        'date_end': fields.Date.today() - timedelta(days=200),
        'estimated_cost': contract.contract_value * 0.85})
    contract.message_post(body=ASSUMPTION)
    log(f"  lifecycle stage: {contract.lifecycle_stage}")
    # the opportunity is won once the customer has accepted and the order is
    # confirmed. Odoo does not mark it won on its own, so a demo that leaves
    # it open would show a funnel that never closes.
    lead.with_user(estimator or env.user).action_set_won()
    lead.invalidate_recordset()
    log(f"  opportunity now {lead.stage_id.name}, won={lead.stage_id.is_won}, "
        f"probability {lead.probability:.0f}%")

    env.cr.commit()
    print("\nstage 0 committed: opportunity -> 3 revisions -> recorded "
          "acceptance -> project, task board and contract.")


run(env)
