"""Seed demo data shaped to the company. Caller injects KIND.

KIND = 'aluminium'  -> curtain wall / facade fabrication and installation
KIND = 'kitchens'   -> kitchen manufacture and fit-out
Idempotent.
"""
from datetime import timedelta

company = env.company
today = env.cr.now().date()
A = env['account.account']
acc = lambda c: A.search([('code', '=', c)], limit=1)
ref = env.ref


def goc(model, domain, values):
    rec = env[model].search(domain, limit=1)
    return rec if rec else env[model].create(values)


PROFILES = {
    'aluminium': {
        'project': 'واجهة زجاجية — برج السالمية',
        'customer': 'شركة تطوير السالمية — تجريبي',
        'vendor': 'شركة الخليج لقطاعات الألمنيوم',
        'consultant': 'مكتب الفيحاء للاستشارات الهندسية',
        'contract_value': 58000.0,
        'estimated_cost': 43000.0,
        'products': [
            ('ALU-PROF', 'قطاع ألمنيوم 60 ملم', 'consu', True, 12.5, 9.0),
            ('ALU-GLASS', 'زجاج مزدوج 6+12+6', 'consu', True, 28.0, 20.0),
            ('ALU-ACC', 'إكسسوارات وكاوتش', 'consu', True, 3.0, 2.0),
            ('ALU-WORKS', 'توريد وتركيب واجهة زجاجية', 'service', False, 58000.0, 0.0),
        ],
        'drawings': [
            ('ALU-101', 'مخطط توزيع الواجهة — الواجهة الشمالية', 'discipline_arc', 'shop', -25),
            ('ALU-102', 'مخطط توزيع الواجهة — الواجهة الشرقية', 'discipline_arc', 'shop', -18),
            ('ALU-201', 'تفاصيل التثبيت والمرساة', 'discipline_str', 'shop', -10),
            ('ALU-202', 'تفاصيل الوصلات والتمدد', 'discipline_str', 'shop', 6),
            ('ALU-301', 'مخطط التزجيج والعزل', 'discipline_arc', 'shop', 15),
            ('ALU-901', 'مخططات ما بعد التنفيذ', 'discipline_arc', 'asbuilt', 70),
        ],
    },
    'kitchens': {
        'project': 'مطبخ فيلا — ضاحية مشرف',
        'customer': 'عميل فيلا خاصة — تجريبي',
        'vendor': 'مؤسسة الرميثية لألواح المطابخ',
        'consultant': 'مكتب كيفان للتصميم الداخلي',
        'contract_value': 14500.0,
        'estimated_cost': 9800.0,
        'products': [
            ('KIT-BOARD', 'لوح MDF مقاوم للرطوبة', 'consu', True, 22.0, 15.0),
            ('KIT-TOP', 'سطح كوارتز', 'consu', True, 95.0, 70.0),
            ('KIT-HW', 'مفصلات ومجاري هيدروليك', 'consu', True, 6.5, 4.0),
            ('KIT-WORKS', 'تصنيع وتركيب مطبخ متكامل', 'service', False, 14500.0, 0.0),
        ],
        'drawings': [
            ('KIT-101', 'مخطط توزيع الوحدات', 'discipline_arc', 'shop', -20),
            ('KIT-102', 'مساقط الواجهات الأمامية', 'discipline_arc', 'shop', -12),
            ('KIT-201', 'تفاصيل أسطح العمل والقواطع', 'discipline_arc', 'shop', -4),
            ('KIT-301', 'مخطط التمديدات الكهربائية للأجهزة', 'discipline_ele', 'shop', 8),
            ('KIT-901', 'مخطط ما بعد التركيب', 'discipline_arc', 'asbuilt', 45),
        ],
    },
}
P = PROFILES[KIND]

customer = goc('res.partner', [('name', '=', P['customer'])], {'name': P['customer']})
customer.with_company(company).property_account_receivable_id = acc('110301')
vendor = goc('res.partner', [('name', '=', P['vendor'])],
             {'name': P['vendor'], 'supplier_rank': 1})
vendor.with_company(company).property_account_payable_id = acc('210101')
consultant = goc('res.partner', [('name', '=', P['consultant'])], {'name': P['consultant']})

products = {}
for code, name, ptype, storable, sale, cost in P['products']:
    p = goc('product.product', [('default_code', '=', code)], {
        'name': name, 'default_code': code, 'type': ptype,
        'is_storable': storable, 'list_price': sale, 'standard_price': cost,
    })
    tmpl = p.product_tmpl_id.with_company(company)
    tmpl.property_account_income_id = acc('410101')
    tmpl.property_account_expense_id = acc('510201')
    products[code] = p

plan = env['account.analytic.plan'].search([], limit=1) or \
    env['account.analytic.plan'].create({'name': 'Projects'})
project = env['project.project'].search([('name', '=', P['project'])], limit=1)
if not project:
    an = env['account.analytic.account'].create(
        {'name': P['project'], 'plan_id': plan.id})
    project = env['project.project'].create(
        {'name': P['project'], 'account_id': an.id})

works = [c for c in products if c.endswith('WORKS')][0]
so = env['sale.order'].search(
    [('partner_id', '=', customer.id), ('origin', '=', 'DEMO')], limit=1)
if not so:
    so = env['sale.order'].create({
        'partner_id': customer.id, 'origin': 'DEMO',
        'order_line': [(0, 0, {'product_id': products[works].id, 'product_uom_qty': 1,
                               'price_unit': P['contract_value']})],
    })
if so.state in ('draft', 'sent'):
    so.action_confirm()

po = env['purchase.order'].search(
    [('partner_id', '=', vendor.id), ('origin', '=', 'DEMO')], limit=1)
if not po:
    mats = [c for c in products if not c.endswith('WORKS')]
    po = env['purchase.order'].create({
        'partner_id': vendor.id, 'origin': 'DEMO',
        'order_line': [(0, 0, {
            'product_id': products[c].id, 'product_qty': 100,
            'price_unit': products[c].standard_price, 'name': products[c].name,
            'date_planned': str(today)}) for c in mats],
    })
if po.state in ('draft', 'sent'):
    po.button_confirm()

# ---------------------------------------------------------------- drawings
D, R = env['construction.drawing'], env['construction.drawing.revision']
for code, title, disc, dtype, offset in P['drawings']:
    if D.search([('project_id', '=', project.id), ('code', '=', code)], limit=1):
        continue
    D.create({'code': code, 'name': title, 'project_id': project.id,
              'discipline_id': ref(f'pc_construction_drawings.{disc}').id,
              'drawing_type': dtype,
              'planned_submission_date': today + timedelta(days=offset)})

# one sheet deliberately left unsubmitted past its date, so the overdue
# chase has something to show in the demo
overdue_code = P['drawings'][0][0].split('-')[0] + '-990'
if not D.search([('project_id', '=', project.id), ('code', '=', overdue_code)], limit=1):
    D.create({'code': overdue_code, 'name': 'مخطط تنسيق متأخر التسليم',
              'project_id': project.id,
              'discipline_id': ref('pc_construction_drawings.discipline_arc').id,
              'drawing_type': 'shop',
              'planned_submission_date': today - timedelta(days=9)})

drawings = {d.code: d for d in D.search([('project_id', '=', project.id)])}


def revise(code, desc, days_ago, outcome=None, comments=None, review_days=14):
    d = drawings.get(code)
    if not d or d.revision_ids:
        return
    rev = R.create({'drawing_id': d.id, 'description': desc,
                    'review_days': review_days,
                    'submitted_date': today - timedelta(days=days_ago)})
    rev.attachment_ids = env['ir.attachment'].create(
        {'name': f'{code}.pdf', 'raw': b'%PDF-1.4 demo drawing'})
    rev.action_submit()
    if outcome:
        rev.reviewer_id = consultant.id
        rev.returned_date = today - timedelta(days=max(days_ago - 9, 0))
        if comments:
            rev.comments = comments
        getattr(rev, outcome)()


codes = [c for c, *_ in P['drawings']]
revise(codes[0], 'الإصدار الأول', days_ago=23, outcome='action_approve')
revise(codes[1], 'الإصدار الأول', days_ago=16, outcome='action_approve_with_comments',
       comments='يرجى توضيح تفاصيل الربط مع الخرسانة.')
revise(codes[2], 'الإصدار الأول', days_ago=25, review_days=7)   # consultant late

T = env['construction.transmittal']
if not T.search([('project_id', '=', project.id)], limit=1):
    revs = R.search([('project_id', '=', project.id), ('state', '=', 'submitted')])
    if revs:
        trn = T.create({
            'project_id': project.id, 'partner_id': consultant.id,
            'purpose': 'approval',
            'line_ids': [(0, 0, {'revision_id': r.id, 'copies': 2}) for r in revs],
        })
        trn.action_send()

# ------------------------------------------------- contract (aluminium only)
contract_note = "not in this proposal's scope"
if 'construction.contract' in env:
    company.write({
        'contract_retention_receivable_account_id': acc('110303').id,
        'contract_advance_liability_account_id': acc('210201').id,
        'contract_asset_account_id': acc('110304').id,
        'contract_liability_account_id': acc('210202').id,
        'contract_revenue_account_id': acc('410101').id,
    })
    bank = env['account.journal'].search([('code', '=', 'BNK1')], limit=1)
    contract = env['construction.contract'].search(
        [('project_id', '=', project.id)], limit=1)
    if not contract:
        contract = env['construction.contract'].create({
            'name': f"عقد {P['project']}",
            'project_id': project.id, 'analytic_account_id': project.account_id.id,
            'partner_id': customer.id,
            'contract_value': P['contract_value'],
            'estimated_cost': P['estimated_cost'],
            'retention_percent': 10.0, 'advance_percent': 10.0,
        })
        contract.action_open()
        env['construction.customer.advance'].create({
            'contract_id': contract.id,
            'amount': P['contract_value'] * 0.10,
            'journal_id': bank.id}).action_post()
        env['account.analytic.line'].create({
            'name': 'تكاليف التصنيع والتركيب',
            'account_id': project.account_id.id,
            'amount': -P['estimated_cost'] * 0.30, 'date': today})
        contract.invalidate_recordset()
        cert = env['construction.payment.certificate'].create({
            'contract_id': contract.id,
            'cumulative_amount': P['contract_value'] * 0.30})
        cert.action_submit(); cert.action_approve(); cert.action_post()
        env['construction.revenue.recognition'].create(
            {'contract_id': contract.id}).action_post()
    contract.invalidate_recordset()
    contract_note = (f"{contract.progress_percent:.1f}% complete, certified "
                     f"{contract.certified_to_date:,.2f}, revenue "
                     f"{contract.revenue_recognised:,.2f}, retention "
                     f"{contract.retention_outstanding:,.2f}")

env.cr.commit()

all_d = D.search([('project_id', '=', project.id)])
print()
print(f"company   : {company.name}")
print(f"project   : {project.name}")
print(f"quotation : {so.name} — {so.amount_total:,.2f} د.ك ({so.state})")
print(f"purchase  : {po.name} — {po.amount_total:,.2f} د.ك ({po.state})")
print(f"drawings  : {len(all_d)} ({len(all_d.filtered('is_overdue'))} overdue) | "
      f"revisions {R.search_count([('project_id','=',project.id)])}")
print(f"contract  : {contract_note}")
