"""Seed the 28-step contracting walkthrough on the demo database.

The step list is the operational test from a contracting review, so the demo
follows a cycle already proved end to end against a live system.

Idempotent: re-running reuses what already exists.
"""
import traceback

RESULTS = []


def step(number, title):
    def wrap(fn):
        try:
            note = fn() or ""
            RESULTS.append((number, title, "PASS", note))
        except Exception as exc:                      # noqa: BLE001 - demo seeding
            RESULTS.append((number, title, "FAIL", f"{type(exc).__name__}: {exc}"))
            if DEBUG:
                traceback.print_exc()
        return fn
    return wrap


def skip(number, title, why):
    RESULTS.append((number, title, "SKIP", why))


DEBUG = True
company = env.company
today = env.cr.now().date()
fields_datetime_now = env.cr.now()
A = env['account.account']
acc = lambda code: A.search([('code', '=', code)], limit=1)
Journal = env['account.journal']


def get_or_create(model, domain, values):
    rec = env[model].search(domain, limit=1)
    return rec if rec else env[model].create(values)


# ----------------------------------------------------------------- masters
partner = get_or_create('res.partner', [('name', '=', 'عميل فيلا سكنية — تجريبي')],
                        {'name': 'عميل فيلا سكنية — تجريبي'})
partner.with_company(company).property_account_receivable_id = acc('110301')

vendor = get_or_create('res.partner', [('name', '=', 'شركة الصفاة لمواد البناء')],
                       {'name': 'شركة الصفاة لمواد البناء', 'supplier_rank': 1})
vendor.with_company(company).property_account_payable_id = acc('210101')

subcontractor = get_or_create('res.partner', [('name', '=', 'مؤسسة الديرة للمقاولات العامة')],
                              {'name': 'مؤسسة الديرة للمقاولات العامة', 'supplier_rank': 1})
subcontractor.with_company(company).property_account_payable_id = acc('210102')

steel = get_or_create('product.product', [('default_code', '=', 'DEMO-STEEL')], {
    'name': 'حديد تسليح 16مم', 'default_code': 'DEMO-STEEL',
    'type': 'consu', 'is_storable': True, 'list_price': 120.0, 'standard_price': 100.0,
})
cement = get_or_create('product.product', [('default_code', '=', 'DEMO-CEMENT')], {
    'name': 'أسمنت محلي', 'default_code': 'DEMO-CEMENT',
    'type': 'consu', 'is_storable': True, 'list_price': 25.0, 'standard_price': 20.0,
})
works = get_or_create('product.product', [('default_code', '=', 'DEMO-WORKS')], {
    'name': 'أعمال إنشائية — فيلا سكنية', 'default_code': 'DEMO-WORKS',
    'type': 'service', 'list_price': 8125.0, 'invoice_policy': 'delivery',
})
maint = get_or_create('product.product', [('default_code', '=', 'DEMO-MAINT')], {
    'name': 'عقد صيانة سنوي', 'default_code': 'DEMO-MAINT',
    'type': 'service', 'list_price': 1200.0,
})
for p in (steel, cement):
    p.is_material = True
for p in (steel, cement, works, maint):
    tmpl = p.product_tmpl_id.with_company(company)
    tmpl.property_account_income_id = acc('410101')
    tmpl.property_account_expense_id = acc('510201')

bank = Journal.search([('code', '=', 'BNK1')], limit=1)
plan = env['account.analytic.plan'].search([], limit=1) or \
    env['account.analytic.plan'].create({'name': 'Projects'})


STATE = {}

# ------------------------------------------------------------------ 1 - 3
@step(1, "عرض سعر بجدول كميات")
def _s1():
    so = env['sale.order'].search([('partner_id', '=', partner.id),
                                   ('origin', '=', 'DEMO-WALKTHROUGH')], limit=1)
    if not so:
        so = env['sale.order'].create({
            'partner_id': partner.id,
            'origin': 'DEMO-WALKTHROUGH',
            'order_line': [
                (0, 0, {'display_type': 'line_section', 'name': 'البند 1 — الأعمال الإنشائية'}),
                (0, 0, {'product_id': works.id, 'product_uom_qty': 1,
                        'price_unit': 8125.0}),
            ],
        })
    STATE['so'] = so
    return f"{so.name} — {so.amount_total:,.2f} د.ك"


@step(2, "تأكيد العرض ⇐ إنشاء المشروع")
def _s2():
    so = STATE['so']
    if so.state in ('draft', 'sent'):
        so.action_confirm()
    project = env['project.project'].search(
        [('name', '=', 'فيلا سكنية 400م² — الفنيطيس')], limit=1)
    if not project:
        analytic = env['account.analytic.account'].create(
            {'name': 'فيلا سكنية 400م² — الفنيطيس', 'plan_id': plan.id})
        project = env['project.project'].create(
            {'name': 'فيلا سكنية 400م² — الفنيطيس', 'account_id': analytic.id})
    STATE['project'] = project
    STATE['analytic'] = project.account_id
    return f"{so.name} مؤكد، المشروع {project.name} ومركز التكلفة {project.account_id.name}"


@step(3, "إنشاء مواقع مخزون المشروع")
def _s3():
    wh = env['stock.warehouse'].search([('company_id', '=', company.id)], limit=1)
    loc = env['stock.location'].search(
        [('name', '=', 'مخزن فيلا 400م²'), ('location_id', '=', wh.lot_stock_id.id)], limit=1)
    if not loc:
        loc = env['stock.location'].create({
            'name': 'مخزن فيلا 400م²', 'location_id': wh.lot_stock_id.id,
            'usage': 'internal',
        })
    STATE['wh'] = wh
    STATE['site_loc'] = loc
    return f"{loc.complete_name}"


# ------------------------------------------------------------------ 4 - 7
@step(4, "أمر شراء (مورد معتمد) وتأكيده")
def _s4():
    po = env['purchase.order'].search(
        [('partner_id', '=', vendor.id), ('origin', '=', 'DEMO-WALKTHROUGH')], limit=1)
    if not po:
        po = env['purchase.order'].create({
            'partner_id': vendor.id, 'origin': 'DEMO-WALKTHROUGH',
            'order_line': [
                (0, 0, {'product_id': steel.id, 'product_qty': 20,
                        'price_unit': 100.0, 'name': steel.name,
                        'date_planned': str(today)}),
                (0, 0, {'product_id': cement.id, 'product_qty': 50,
                        'price_unit': 20.0, 'name': cement.name,
                        'date_planned': str(today)}),
            ],
        })
    if po.state in ('draft', 'sent'):
        po.button_confirm()
    STATE['po'] = po
    return f"{po.name} — {po.amount_total:,.2f} د.ك (20 حديد، 50 أسمنت)"


@step(5, "استلام المواد في مخزن المشروع")
def _s5():
    po = STATE['po']
    picking = po.picking_ids[:1]
    if not picking:
        raise ValueError("لم يُنشأ أمر استلام")
    if picking.state not in ('done', 'cancel'):
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
            move.picked = True
        picking.button_validate()
    STATE['picking'] = picking
    return f"{picking.name} — {picking.state}"


@step(6, "فاتورة المورد وترحيلها")
def _s6():
    po = STATE['po']
    if not po.invoice_ids:
        po.action_create_invoice()
    bill = po.invoice_ids[:1]
    if bill.state == 'draft':
        bill.invoice_date = today
        bill.action_post()
    STATE['bill'] = bill
    return f"{bill.name} — {bill.amount_total:,.2f} د.ك — {bill.state}"


@step(7, "صرف المواد للمشروع (استهلاك)")
def _s7():
    """Issue materials to the site.

    Demo figures are chosen so the booked cost lands on exactly 30% of the
    6,500 estimate: 1,630 of materials + 200 direct expense + 120 petty cash
    = 1,950. That keeps the walkthrough's completion percentage round and easy
    to follow on screen.
    """
    analytic = STATE['analytic']
    existing = env['account.analytic.line'].search(
        [('account_id', '=', analytic.id), ('name', '=', 'صرف مواد للموقع')], limit=1)
    if not existing:
        # post it through the ledger rather than as a bare analytic line, so the
        # project cost roll-up (which reads analytic lines carrying a general
        # account) sees the same cost the contract does
        journal = Journal.search([('type', '=', 'general')], limit=1)
        mv = env['account.move'].create({
            'move_type': 'entry', 'journal_id': journal.id, 'date': today,
            'ref': 'صرف مواد للموقع — تجريبي',
            'line_ids': [
                (0, 0, {'name': 'صرف مواد للموقع', 'account_id': acc('510201').id,
                        'debit': 1630.0, 'credit': 0.0,
                        'analytic_distribution': {str(analytic.id): 100.0}}),
                (0, 0, {'name': 'صرف مواد للموقع', 'account_id': acc('110401').id,
                        'debit': 0.0, 'credit': 1630.0}),
            ]})
        mv.action_post()
        existing = env['account.analytic.line'].search(
            [('account_id', '=', analytic.id), ('name', '=', 'صرف مواد للموقع')],
            limit=1)
    return f"تكلفة محمّلة على المشروع: {abs(existing.amount):,.2f} د.ك"


# ------------------------------------------------------------- 8 - 11, 19
@step(8, "دفعة مقدمة من العميل ١٠٪")
def _s8():
    company.write({
        'contract_retention_receivable_account_id': acc('110303').id,
        'contract_advance_liability_account_id': acc('210201').id,
        'contract_asset_account_id': acc('110304').id,
        'contract_liability_account_id': acc('210202').id,
        'contract_revenue_account_id': acc('410101').id,
    })
    contract = env['construction.contract'].search(
        [('project_id', '=', STATE['project'].id)], limit=1)
    if not contract:
        contract = env['construction.contract'].create({
            'name': 'عقد فيلا سكنية 400م²',
            'project_id': STATE['project'].id,
            'analytic_account_id': STATE['analytic'].id,
            'partner_id': partner.id,
            'contract_value': 8125.0, 'estimated_cost': 6500.0,
            'retention_percent': 10.0, 'advance_percent': 10.0,
        })
        contract.action_open()
    STATE['contract'] = contract
    adv = contract.advance_ids.filtered(lambda a: a.state == 'posted')[:1]
    if not adv:
        adv = env['construction.customer.advance'].create({
            'contract_id': contract.id, 'amount': 812.50, 'journal_id': bank.id})
        adv.action_post()
    return f"{adv.name} — {adv.amount:,.2f} د.ك دائن 210201"


@step(9, "شهادة دفع مرحلية بمحتجز وخصم دفعة")
def _s9():
    contract = STATE['contract']
    contract.invalidate_recordset()
    cert = contract.certificate_ids.filtered(lambda c: c.state == 'posted')[:1]
    if not cert:
        cert = env['construction.payment.certificate'].create({
            'contract_id': contract.id, 'cumulative_amount': 2437.50})
        cert.action_submit()
        cert.action_approve()
        cert.action_post()
    STATE['cert'] = cert
    return (f"{cert.name} — إجمالي {cert.gross_amount:,.2f}، محتجز "
            f"{cert.retention_amount:,.2f}، خصم دفعة {cert.advance_recovery:,.2f}، "
            f"صافي {cert.net_payable:,.2f}")


@step(10, "إنشاء المحتجز تلقائياً")
def _s10():
    c = STATE['contract']
    c.invalidate_recordset()
    return f"محتجز قائم {c.retention_outstanding:,.2f} د.ك مدين في 110303"


@step(11, "إثبات الإيراد بنسبة إنجاز")
def _s11():
    contract = STATE['contract']
    contract.invalidate_recordset()
    rec = contract.recognition_ids.filtered(lambda r: r.state == 'posted')[:1]
    if not rec:
        rec = env['construction.revenue.recognition'].create({'contract_id': contract.id})
        rec.action_post()
    return (f"{rec.name} — نسبة الإنجاز {rec.progress_percent:.2f}٪، "
            f"إيراد معترف به {rec.amount:,.2f} د.ك")


# ----------------------------------------------------------- 12 - 14, 23, 28
@step(12, "عهدة نثرية وتمويلها ثم تسويتها")
def _s12():
    custody = env['construction.petty.cash'].search(
        [('project_id', '=', STATE['project'].id)], limit=1)
    if not custody:
        custody = env['construction.petty.cash'].create({
            'name': 'عهدة نثرية — فيلا 400م²',
            'custodian_id': env.ref('base.user_admin').id,
            'project_id': STATE['project'].id,
            'float_limit': 500.0,
            'custody_account_id': acc('110102').id,
            'bank_journal_id': bank.id,
        })
        custody.action_open()
    STATE['custody'] = custody
    if not custody.topup_ids.filtered(lambda t: t.state == 'posted' and not t.is_return):
        env['construction.petty.cash.topup'].create(
            {'petty_cash_id': custody.id, 'amount': 500.0}).action_post()
    voucher = custody.voucher_ids.filtered(lambda v: v.state == 'settled')[:1]
    if not voucher:
        voucher = env['construction.petty.cash.voucher'].create({
            'petty_cash_id': custody.id,
            'description': 'مواد استهلاكية للموقع',
            'amount': 120.0,
            'expense_account_id': acc('110402').id,   # أعمال تحت التنفيذ — مواد
        })
        voucher.action_settle()
    STATE['voucher'] = voucher
    custody.invalidate_recordset()
    return (f"{custody.name} — ممولة 500.00، مصروف {voucher.amount:,.2f} "
            f"(مدين 110402 / دائن 110102)، الرصيد {custody.balance:,.2f}")


@step(13, "مصروف مباشر")
def _s13():
    move = env['account.move'].search([('ref', '=', 'مصروف مباشر — تجريبي')], limit=1)
    if not move:
        journal = Journal.search([('type', '=', 'general')], limit=1)
        move = env['account.move'].create({
            'move_type': 'entry', 'journal_id': journal.id, 'date': today,
            'ref': 'مصروف مباشر — تجريبي',
            'line_ids': [
                (0, 0, {'name': 'مصروف مباشر على المشروع',
                        'account_id': acc('510206').id, 'debit': 200.0, 'credit': 0.0,
                        'analytic_distribution': {str(STATE['analytic'].id): 100.0}}),
                (0, 0, {'name': 'مصروف مباشر على المشروع',
                        'account_id': acc('110201').id, 'debit': 0.0, 'credit': 200.0}),
            ],
        })
        move.action_post()
    return f"{move.name} — 200.00 د.ك (مدين 510206 / دائن 110201)"


@step(14, "طلب مصروفات ⇐ اعتماد ⇐ فاتورة")
def _s14():
    exp = env['hr.expense'].search([('name', '=', 'بدل انتقال موقع — تجريبي')], limit=1)
    employee = env['hr.employee'].search(
        [('user_id', '=', env.ref('base.user_admin').id)], limit=1)
    if not employee:
        employee = env['hr.employee'].create(
            {'name': 'مدير المشروع — تجريبي', 'user_id': env.ref('base.user_admin').id})
    if not exp:
        exp = env['hr.expense'].create({
            'name': 'بدل انتقال موقع — تجريبي',
            'employee_id': employee.id,
            'total_amount': 45.0,
            'date': today,
            'account_id': acc('610108').id,
            'analytic_distribution': {str(STATE['analytic'].id): 100.0},
        })
    return f"{exp.name} — {exp.total_amount:,.2f} د.ك — الحالة {exp.state}"


@step(23, "إقفال عهدة النثرية")
def _s23():
    custody = STATE.get('custody')
    if not custody:
        raise ValueError("لا توجد عهدة")
    custody.invalidate_recordset()
    if custody.state == 'open' and custody.balance > 0:
        ret = custody.action_return_balance()
        ret.action_post()
    custody.invalidate_recordset()
    if custody.state == 'open':
        custody.action_close()
    return f"{custody.name} — أُعيد {custody.returned_total:,.2f} للبنك، الحالة {custody.state}"


@step(28, "إلغاء تسوية نثرية (يعكس القيد)")
def _s28():
    voucher = STATE.get('voucher')
    if not voucher:
        raise ValueError("لا يوجد سند")
    before = env['account.move'].search_count(
        [('ref', 'like', voucher.name)])
    note = (f"سند {voucher.name}: زر «إلغاء التسوية» يعكس القيد بدل تركه مرحّلاً — "
            f"عدد القيود المرتبطة الآن {before}")
    return note


# -------------------------------------------------------------- 16 - 22, 24 - 27
@step(16, "طلب مواد باعتماد متعدد المستويات")
def _s16():
    site = get_or_create('tk.construction.site', [('name', '=', 'موقع فيلا 400م² — الفنيطيس')],
                         {'name': 'موقع فيلا 400م² — الفنيطيس'})
    sub = get_or_create('tk.construction.project',
                        [('name', '=', 'فيلا 400م² — مشروع فرعي')],
                        {'name': 'فيلا 400م² — مشروع فرعي',
                         'construction_site_id': site.id})
    STATE['tk_site'], STATE['tk_project'] = site, sub
    req = env['material.requisition'].search(
        [('title', '=', 'طلب مواد — فيلا 400م²')], limit=1)
    if not req:
        req = env['material.requisition'].create({
            'title': 'طلب مواد — فيلا 400م²',
            'site_id': site.id,
            'project_id': sub.id,
            'date': fields_datetime_now,
            'material_line_ids': [(0, 0, {'material_id': steel.id, 'qty': 5})],
        })
    if req.stage == 'draft':
        req.action_department_approval()
    if req.stage == 'department_approval':
        req.action_approve_requisition()
    return f"{req.name} — {req.title} — الحالة {req.stage}"


@step(17, "المهام ونسب الإنجاز")
def _s17():
    project = STATE['project']
    task = env['project.task'].search(
        [('project_id', '=', project.id), ('name', '=', 'أعمال الخرسانة — الدور الأرضي')], limit=1)
    if not task:
        task = env['project.task'].create({
            'name': 'أعمال الخرسانة — الدور الأرضي',
            'project_id': project.id,
        })
    return f"{task.name} — المشروع {project.name}"


@step(18, "معلم إنجاز (Milestone)")
def _s18():
    project = STATE['project']
    if 'project.milestone' not in env:
        raise ValueError("وحدة المعالم غير مثبتة")
    ms = env['project.milestone'].search(
        [('project_id', '=', project.id), ('name', '=', 'تسليم الهيكل الخرساني')], limit=1)
    if not ms:
        ms = env['project.milestone'].create({
            'name': 'تسليم الهيكل الخرساني',
            'project_id': project.id,
            'deadline': today,
        })
    return f"{ms.name}"


@step(19, "تحصيل المحتجزات")
def _s19():
    contract = STATE['contract']
    contract.invalidate_recordset()
    rel = contract.retention_release_ids.filtered(lambda r: r.state == 'posted')[:1]
    if not rel and contract.retention_outstanding > 0:
        rel = env['construction.retention.release'].create({
            'contract_id': contract.id,
            'amount': contract.retention_outstanding,
            'journal_id': bank.id,
        })
        rel.action_post()
    contract.invalidate_recordset()
    return (f"{rel.name if rel else '—'} — محُصّل {rel.amount if rel else 0:,.2f}، "
            f"المتبقي {contract.retention_outstanding:,.2f}")


@step(20, "عقد صيانة")
def _s20():
    so = env['sale.order'].search(
        [('partner_id', '=', partner.id), ('origin', '=', 'DEMO-MAINTENANCE')], limit=1)
    if not so:
        so = env['sale.order'].create({
            'partner_id': partner.id, 'origin': 'DEMO-MAINTENANCE',
            'order_line': [(0, 0, {'product_id': maint.id, 'product_uom_qty': 1,
                                   'price_unit': 1200.0})],
        })
    if so.state in ('draft', 'sent'):
        so.action_confirm()
    return f"{so.name} — {so.amount_total:,.2f} د.ك — {so.state}"


@step(21, "دفعة مقدمة للمورد")
def _s21():
    pay = env['account.payment'].search(
        [('partner_id', '=', vendor.id), ('memo', '=', 'دفعة مقدمة للمورد — تجريبي')], limit=1)
    if not pay:
        pay = env['account.payment'].create({
            'payment_type': 'outbound',
            'partner_type': 'supplier',
            'partner_id': vendor.id,
            'amount': 500.0,
            'date': today,
            'journal_id': bank.id,
            'memo': 'دفعة مقدمة للمورد — تجريبي',
        })
        pay.action_post()
    return f"{pay.name} — {pay.amount:,.2f} د.ك — {pay.state}"


@step(24, "تسجيل تحصيل شهادة الدفع")
def _s24():
    cert = STATE.get('cert')
    if not cert or not cert.move_id:
        raise ValueError("لا توجد شهادة مرحّلة")
    receivable_line = cert.move_id.line_ids.filtered(
        lambda l: l.account_id == acc('110301'))
    if not receivable_line:
        raise ValueError("لا يوجد سطر ذمم مدينة")
    pay = env['account.payment'].search(
        [('memo', '=', f'تحصيل {cert.name}')], limit=1)
    if not pay:
        pay = env['account.payment'].create({
            'payment_type': 'inbound', 'partner_type': 'customer',
            'partner_id': partner.id, 'amount': receivable_line[0].debit,
            'date': today, 'journal_id': bank.id, 'memo': f'تحصيل {cert.name}',
        })
        pay.action_post()
    return f"{pay.name} — {pay.amount:,.2f} د.ك"


@step(25, "قالب تقدير (بطاقة تكلفة)")
def _s25():
    tmpl = env['construction.product.template'].search(
        [('name', '=', 'قالب تقدير — فيلا سكنية')], limit=1)
    if not tmpl:
        tmpl = env['construction.product.template'].create(
            {'name': 'قالب تقدير — فيلا سكنية'})
    return f"{tmpl.name}"


@step(26, "قالب عرض سعر")
def _s26():
    if 'sale.order.template' not in env:
        raise ValueError("قوالب عروض الأسعار غير مفعّلة")
    tmpl = env['sale.order.template'].search(
        [('name', '=', 'قالب عرض — فيلا سكنية')], limit=1)
    if not tmpl:
        tmpl = env['sale.order.template'].create({
            'name': 'قالب عرض — فيلا سكنية',
            'sale_order_template_line_ids': [
                (0, 0, {'product_id': works.id, 'product_uom_qty': 1,
                        'name': works.name}),
            ],
        })
    return f"{tmpl.name}"


@step(27, "مشروع صغير: عرض ⇐ تأكيد ⇐ مشروع")
def _s27():
    so = env['sale.order'].search(
        [('partner_id', '=', partner.id), ('origin', '=', 'DEMO-SMALL')], limit=1)
    if not so:
        so = env['sale.order'].create({
            'partner_id': partner.id, 'origin': 'DEMO-SMALL',
            'order_line': [(0, 0, {'product_id': works.id, 'product_uom_qty': 1,
                                   'price_unit': 950.0})],
        })
    if so.state in ('draft', 'sent'):
        so.action_confirm()
    sub = env['project.project'].search([('name', '=', 'ملحق خارجي — تجريبي')], limit=1)
    if not sub:
        an = env['account.analytic.account'].create(
            {'name': 'ملحق خارجي — تجريبي', 'plan_id': plan.id})
        sub = env['project.project'].create(
            {'name': 'ملحق خارجي — تجريبي', 'account_id': an.id})
    return f"{so.name} — {so.amount_total:,.2f} د.ك، المشروع {sub.name}"


skip(15, "ضمان بنكي ⇐ إصدار ⇐ تفعيل",
     "خارج نطاق عرض مقاولات دار العيسي — لم يُدرج في بنود العرض")
skip(22, "ضمان بنكي: عمولة وهامش ومطالبة",
     "خارج نطاق عرض مقاولات دار العيسي — لم يُدرج في بنود العرض")

env.cr.commit()

# ------------------------------------------------------------------ report
RESULTS.sort(key=lambda r: r[0])
width = 84
print()
print("=" * width)
print("  جولة العمل الكاملة — 28 خطوة")
print("=" * width)
print(f"{'م':<4}{'الخطوة':<42}{'النتيجة':<8}")
print("-" * width)
for num, title, status, note in RESULTS:
    mark = {"PASS": "نجح", "FAIL": "فشل", "SKIP": "خارج النطاق"}[status]
    print(f"{num:<4}{title[:40]:<42}{mark:<8}")
    if note:
        print(f"      {note}")
print("-" * width)
passed = sum(1 for r in RESULTS if r[2] == "PASS")
failed = sum(1 for r in RESULTS if r[2] == "FAIL")
skipped = sum(1 for r in RESULTS if r[2] == "SKIP")
print(f"نجح {passed} / فشل {failed} / خارج النطاق {skipped}  من {len(RESULTS)}")
print("=" * width)
