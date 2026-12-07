"""Stage 0: opportunity to contract, priced from the real villa template.

The quotation is raised from the Kuwait villa template - 6 phases, 38 items
coded SRV-101 to SRV-608 - so the bill of quantities the customer signs,
the contract's schedule and every later measurement all speak about the
same items. Nothing is retyped.

Run after demo_reset.py and seed_users.py.
"""

from datetime import timedelta
from odoo import Command, fields

ASSUMPTION = "<p><b>DEMO ASSUMPTION - not approved company policy.</b></p>"
TEMPLATE = 'alessa_kw_villa_templates.template_with_basement'


VILLA_STAGES = [
    (10, "التجهيز والحفر والأساسات", 15.0, "تسليم الموقع واستلام نقاط الإحداثيات والمنسوب الصفري\nتقرير فحص التربة وقدرة التحمل المعتمدة\nتدعيم جوانب الحفر ومتابعة أي هبوط\nسحب المياه الجوفية وتسجيل منسوبها يوميّاً\nفحص أبعاد الحفر ومنسوبه قبل الصب\nتسليح اللبشة: الأقطار والمسافات وطبقة التغطية\nصب اللبشة وأخذ مكعبات الخرسانة بشهادة مختبر"),
    (20, "الهيكل الإنشائي", 35.0, "تسليح حوائط السرداب واعتماده قبل الصب\nصب الحوائط وفحص المكعبات عند 7 و28 يوماً\nعزل الحوائط الخارجية وفحص سلامته قبل الدفان\nالدفان والدك على طبقات مع فحص الكثافة\nتسليح الأعمدة والأسقف واعتماد الاستشاري قبل كل صبّة\nفحص القوالب والشدّات والمناسيب قبل الصب\nبناء الطابوق وفحص الرأسية وفواصل التمدد"),
    (30, "التأسيسات الكهروميكانيكية", 15.0, "تمديد الصرف بالميول المعتمدة واختبار التصريف\nتمديد التغذية واختبار الضغط للمدة المعتمدة\nتمديد مواسير الكهرباء وصناديق التوصيل حسب المخطط\nتأسيس التكييف ومسارات الدكتات ونقاط التصريف\nتصوير التأسيسات بتاريخها قبل إغلاق الجدران\nمطابقة النقاط المنفَّذة لمخطط التوزيع\nاعتماد الاستشاري على التأسيسات قبل اللياسة"),
    (40, "العزل واللياسة", 10.0, "عزل الحمامات واختبار التغرق 24 ساعة\nعزل السطح وطربال الحماية وفحص اللحامات\nميول السطح نحو المصارف وتجربة تصريف المياه\nطرطشة الجدران وفحص التصاقها\nاللياسة الداخلية وفحص الاستواء والرأسية بالمسطرة\nاللياسة الخارجية والزوايا والفواصل\nمعالجة اللياسة بالماء وفحصها من التشققات"),
    (50, "التشطيبات المعمارية", 20.0, "اعتماد عينات السيراميك والرخام والصبغ قبل التوريد\nتركيب السيراميك وفحص الاستواء والميول والفواصل\nأعمال الجبس وفحص الاستواء والحواف\nتركيب الألمنيوم والزجاج واختبار تسرب المياه\nالدهانات: المعجون وطبقة الأساس وطبقتا التشطيب\nتركيب الأدوات الصحية والخلاطات وتجربتها\nتركيب مفاتيح الكهرباء والأفياش واختبار الدوائر"),
    (60, "التشطيبات النهائية والتسليم", 5.0, "تركيب المصعد واختباره وشهادة تشغيله\nتركيب الأبواب وضبط الإغلاق والأقفال\nأعمال الواجهة والحجر وتنظيفها\nتشغيل التكييف وقياس التوازن الهوائي\nالتنظيف النهائي ومعالجة قائمة الملاحظات\nتسليم مخططات ما بعد التنفيذ وملف الضمانات\nتوقيع العميل على محضر التسليم الابتدائي"),
]

def log(m):
    print(f"  {m}")


def _stamp_codes(order):
    """The item reference the customer reads is the product's own code.

    One code from the quotation line through the contract's schedule to the
    measured certificate, so nobody has to map between three numbering
    systems that drift apart.
    """
    for line in order.order_line:
        if line.display_type:
            continue
        code = line.product_id.default_code
        if code:
            line.boq_code = code


def _cycle(env):
    """The six stages the villa with a basement is delivered in.

    The checklist is what a stage puts on every one of its task cards, and
    the card refuses to close while any line is unticked. So each line has
    to be a thing somebody can check and be wrong about: "اللبشة" was a
    noun, and ticking it said only that the raft existed.
    """
    Cycle = env['construction.cycle']
    cycle = Cycle.search([('name', '=', "DEMO تسليم فيلا سكنية")], limit=1)
    if cycle:
        by_name = {s.name: s for s in cycle.stage_ids}
        changed = 0
        for _seq, name, _pct, checklist in VILLA_STAGES:
            stage = by_name.get(name)
            if stage and (stage.checklist or '') != checklist:
                stage.checklist = checklist
                changed += 1
        if changed:
            log(f"refreshed the checklist of {changed} villa stage(s)")
        return cycle
    # the six stages mirror the template's own six phases, so the task board
    # and the bill of quantities tell the same story
    return Cycle.create({
        'name': "DEMO تسليم فيلا سكنية",
        'stage_ids': [
            Command.create({
                'sequence': seq, 'name': name, 'checklist': checklist,
                'is_payment_stage': True, 'payment_percent': pct})
            for seq, name, pct, checklist in VILLA_STAGES
        ],

    })


def run(env):
    print("=" * 110)
    print("STAGE 0 - opportunity to contract, on the villa template")
    print("=" * 110)

    estimator = env['res.users'].search([('login', '=', 'demo.estimator')],
                                        limit=1)
    director = env['res.users'].search([('login', '=', 'demo.director')],
                                       limit=1)
    client = env['res.partner'].search(
        [('name', '=', "شركة مشاريع الخيران العقارية")], limit=1)
    if not client:
        client = env['res.partner'].create({
            'name': "شركة مشاريع الخيران العقارية", 'customer_rank': 1,
            'country_id': env.ref('base.kw').id})
    template = env.ref(TEMPLATE)
    log(f"template: {template.name}")
    log(f"  {len(template.sale_order_template_line_ids)} lines, validity "
        f"{template.number_of_days} days")

    cycle = _cycle(env)
    log(f"cycle: {len(cycle.stage_ids)} stages, payment percentages total "
        f"{sum(cycle.stage_ids.mapped('payment_percent')):.0f}%")

    lead = env['crm.lead'].search(
        [('name', 'like', 'DEMO فيلا الخيران')], limit=1)
    if not lead:
        lead = env['crm.lead'].with_user(estimator or env.user).create({
            'name': "DEMO فيلا الخيران - سرداب و3 أدوار",
            'type': 'opportunity', 'partner_id': client.id,
            'cycle_id': cycle.id, 'expected_revenue': 460000.0,
            'probability': 60.0,
            'date_deadline': fields.Date.today() - timedelta(days=600),
            'description': ASSUMPTION + "<p>قسيمة ٤٠٠ م٢، سرداب وثلاثة "
                           "أدوار، دعوة خاصة من المالك.</p>"})
    log(f"opportunity: {lead.name} | expected {lead.expected_revenue:,.3f}")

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

    # ---------------------------------------- quotation from the template
    rev1 = env['sale.order'].with_user(estimator or env.user).with_context(
        **lead.action_new_quotation().get('context', {})).create({
            'partner_id': client.id,
            'project_id': project.id,
            'sale_order_template_id': template.id,
            'date_order': fields.Datetime.now() - timedelta(days=640),
            'note': ASSUMPTION + "<p>عقد مقطوع، مقاول رئيسي. محتجزات ١٠٪ "
                    "تُطلق بعد انقضاء فترة الضمان. دفعة مقدمة ١٠٪ تُستردّ "
                    "بنسبة ١٠٪ من كل مستخلص.</p>"})
    rev1._onchange_sale_order_template_id()
    _stamp_codes(rev1)
    log(f"\nquotation {rev1.name} from the template")
    log(f"  cycle inherited: {rev1.cycle_id.name or '-'}")
    log(f"  {len(rev1.order_line)} lines: "
        f"{len(rev1.order_line.filtered('boq_code'))} priced items, "
        f"{len(rev1.order_line.filtered('display_type'))} section headings")
    log(f"  value {rev1.amount_untaxed:,.3f}")

    rev1.with_user(director or env.user).action_internal_approval()
    log(f"  internally approved by {rev1.internal_approval_uid.name} - which "
        f"is not the customer accepting")

    # -------------------------------------------- revision 1: client pushback
    rev2 = env['sale.order'].browse(
        rev1.with_user(estimator or env.user).action_new_revision()['res_id'])
    rev2.with_user(estimator or env.user).write({
        'revision_reason': "المالك طلب تخفيض بند الصبغ الداخلي والشتر "
                           "الكهربائي، وتثبيت سعر الحديد.",
        'date_order': fields.Datetime.now() - timedelta(days=630)})
    for code, rate in (('SRV-507', 3.900), ('SRV-506', 46.000)):
        rev2.order_line.filtered(
            lambda l, c=code: l.boq_code == c).price_unit = rate
    log(f"\nrevision {rev2.name} (#{rev2.revision_number}): "
        f"{rev2.amount_untaxed:,.3f}")
    log(f"  {rev1.name} is {rev1.state}, its figures frozen at "
        f"{rev1.amount_untaxed:,.3f}")

    # ---------------------------------------- revision 2: the agreed one
    rev3 = env['sale.order'].browse(
        rev2.with_user(estimator or env.user).action_new_revision()['res_id'])
    rev3.with_user(estimator or env.user).write({
        'revision_reason': "إعادة الصبغ لمواصفته الأصلية، وحذف الشتر "
                           "الكهربائي من النطاق مقابل تثبيت سعر الحديد "
                           "لمدة ٦ أشهر.",
        'date_order': fields.Datetime.now() - timedelta(days=625)})
    rev3.order_line.filtered(lambda l: l.boq_code == 'SRV-507').price_unit = 4.5
    dropped = rev3.order_line.filtered(lambda l: l.boq_code == 'SRV-506')
    dropped_value = sum(dropped.mapped('price_subtotal'))
    dropped.unlink()
    rev3.with_user(director or env.user).action_internal_approval()
    log(f"revision {rev3.name} (#{rev3.revision_number}): "
        f"{rev3.amount_untaxed:,.3f}")
    log(f"  the electric shutters ({dropped_value:,.3f}) were taken out of "
        f"scope, so the item leaves the schedule entirely")
    log(f"  chain of {len(rev3._revision_chain())}, reachable from any")

    # ---------------------------------------- the customer actually accepts
    rev3.with_user(estimator or env.user).write({
        'acceptance_mode': 'document',
        'acceptance_reference': 'DEMO/LOA/2025/118',
        'acceptance_date': fields.Date.today() - timedelta(days=622)})
    rev3.with_user(estimator or env.user).action_record_acceptance()
    log(f"\nacceptance recorded: "
        f"{dict(rev3._fields['acceptance_mode'].selection)[rev3.acceptance_mode]}"
        f", reference {rev3.acceptance_reference}, by {rev3.acceptance_uid.name}")

    if not rev3.project_id:
        rev3.sudo().project_id = project.id
        log("  project re-attached: a revision is a copy, and project_id "
            "does not copy")

    rev3.with_user(estimator or env.user).action_confirm()
    rev3.invalidate_recordset()
    contract = rev3.construction_contract_id
    contract.sudo().write({
        'name': 'DEMO/CON/001',
        'retention_percent': 10.0, 'advance_percent': 10.0,
        'recovery_percent': 10.0,
        'date_start': fields.Date.today() - timedelta(days=620),
        'date_end': fields.Date.today() - timedelta(days=200),
        'estimated_cost': contract.contract_value * 0.85})
    contract.sudo().message_post(body=ASSUMPTION)
    log("\nconfirmed. The system wrote:")
    log(f"  project  {rev3.project_id.name}")
    log(f"  tasks    "
        f"{env['project.task'].search_count([('project_id', '=', project.id)])}"
        f" from the cycle's six stages")
    log(f"  contract {contract.name} at {contract.contract_value:,.3f}, "
        f"{len(contract.boq_line_ids)} BoQ items, terms "
        f"{'copied' if contract.terms else 'missing'}")
    log(f"  BoQ total {contract.boq_total:,.3f} - it has to agree with the "
        f"contract value or the contract refuses to open")

    lead.with_user(estimator or env.user).action_set_won()
    lead.invalidate_recordset()
    log(f"  opportunity now {lead.stage_id.name}, "
        f"probability {lead.probability:.0f}%")

    # ------------------------------------------------------------------
    # a third project, left one click short of confirmation
    # ------------------------------------------------------------------
    print("\n--- a third opportunity, accepted and awaiting confirmation ---")
    other = env.ref('alessa_kw_villa_templates.template_without_basement')
    p3 = env['project.project'].search(
        [('name', '=', "DEMO فيلا الفنطاس - عرض مقبول")], limit=1)
    if not p3:
        p3 = env['project.project'].create({
            'name': "DEMO فيلا الفنطاس - عرض مقبول",
            'partner_id': client.id, 'allow_billable': True})
    if not p3.account_id:
        plan = env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        p3.account_id = env['account.analytic.account'].create({
            'name': p3.name, 'plan_id': plan.id,
            'company_id': env.company.id}).id
    lead3 = env['crm.lead'].search(
        [('name', 'like', 'DEMO فيلا الفنطاس')], limit=1)
    if not lead3:
        lead3 = env['crm.lead'].with_user(estimator or env.user).create({
            'name': "DEMO فيلا الفنطاس - 3 أدوار بدون سرداب",
            'type': 'opportunity', 'partner_id': client.id,
            'cycle_id': cycle.id, 'expected_revenue': 360000.0,
            'probability': 80.0,
            'description': ASSUMPTION + "<p>قسيمة ٤٠٠ م٢ بدون سرداب.</p>"})
    q3 = env['sale.order'].search(
        [('opportunity_id', '=', lead3.id), ('state', '!=', 'cancel')], limit=1)
    if not q3:
        q3 = env['sale.order'].with_user(estimator or env.user).with_context(
            **lead3.action_new_quotation().get('context', {})).create({
                'partner_id': client.id, 'project_id': p3.id,
                'sale_order_template_id': other.id,
                'note': ASSUMPTION + "<p>عقد مقطوع، مقاول رئيسي.</p>"})
        q3._onchange_sale_order_template_id()
        _stamp_codes(q3)
        q3.with_user(director or env.user).action_internal_approval()
        q3.with_user(estimator or env.user).write({
            'acceptance_mode': 'document',
            'acceptance_reference': 'DEMO/LOA/2026/204',
            'acceptance_date': fields.Date.today()})
        q3.with_user(estimator or env.user).action_record_acceptance()
    log(f"{q3.name} on {other.name}")
    log(f"  {len(q3.order_line)} lines, {q3.amount_untaxed:,.3f}, "
        f"state {q3.state}")
    log(f"  accepted: {q3.is_customer_accepted} "
        f"({q3.acceptance_reference}), approved internally by "
        f"{q3.internal_approval_uid.name}")
    log("  PRESS CONFIRM ON IT YOURSELF: the project, its task board and the "
        "contract with this BoQ are written by that one click")
    env.cr.commit()
    print("\nstage 0 committed.")

# Re-running the whole stage against a database that already holds it stops
# further down, where a later step expects a single contract. Deepening a
# checklist should not wait on that, so there is a front door that applies
# the stages and nothing else - one source of truth for the text, two ways
# in:
#
#   (echo 'ONLY_CHECKLISTS=True'; cat seed_stage0_crm.py) | odoo shell -d <db>
#
if globals().get('ONLY_CHECKLISTS'):
    _cycle(env)
    env.cr.commit()
    print("villa checklists committed.")
else:
    run(env)
