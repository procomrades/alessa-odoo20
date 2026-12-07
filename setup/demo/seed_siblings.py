"""Fill out the aluminium and kitchens demos the way contracting was filled.

Both companies had one lump-sum order of a single service line, raised
before the delivery cycle existed: no cycle on it, no project, no board,
no bill of quantities. Everything built since - the cycle chooser, the
item board, measuring, certifying what was measured - was invisible on
the only job each company had. So each gets a priced schedule of works,
a cycle that is the default and knows its template, an opportunity to
raise it from, and one job carried through to a posted certificate.
"""

from datetime import timedelta
from odoo import Command, SUPERUSER_ID, fields

ALUMINIUM = {
    'cycle': "دورة تنفيذ واجهات الألمنيوم",
    'template': "عرض سعر واجهات ألمنيوم وزجاج - عرض تجريبي",
    'customer': "شركة الصفوة العقارية",
    'lead': "واجهات ألمنيوم - برج الشرق، شرق",
    'order_ref': "DEMO/ALU/2026/014",
    'sections': [
        ("رفع المقاسات والمخططات التنفيذية", [
            ('ALU-101', "رفع مقاسات الفتحات بالليزر", 'Units', 86, 12.000),
            ('ALU-102', "إعداد مخططات التصنيع والتفاصيل", 'm²', 1250, 1.500),
            ('ALU-103', "عينات معتمدة: قطاع وزجاج وبودرة", 'Units', 4, 185.000),
        ]),
        ("توريد القطاعات والزجاج", [
            ('ALU-201', "قطاعات ألمنيوم 60 ملم مع الدهان", 'kg', 7400, 2.950),
            ('ALU-202', "زجاج مزدوج 6+12+6 منخفض الانبعاث", 'm²', 1250, 28.000),
            ('ALU-203', "إكسسوارات وكاوتش ومواد عزل", 'm', 2100, 3.000),
        ]),
        ("التصنيع بالورشة", [
            ('ALU-301', "تصنيع وتجميع الإطارات الثابتة", 'm²', 820, 9.500),
            ('ALU-302', "تصنيع وحدات الفتح: شبابيك وأبواب", 'Units', 64, 145.000),
            ('ALU-303', "تركيب الزجاج بالورشة وختم الحواف", 'm²', 1250, 4.250),
        ]),
        ("التركيب بالموقع", [
            ('ALU-401', "تثبيت المراسي والقواعد الحاملة", 'Units', 420, 7.500),
            ('ALU-402', "تركيب الإطارات على الواجهة", 'm²', 1250, 11.000),
            ('ALU-403', "أعمال السيليكون والعزل المائي", 'm', 2100, 4.500),
        ]),
        ("الاختبار والتسليم", [
            ('ALU-501', "اختبار تسرب المياه والهواء", 'Units', 12, 325.000),
            ('ALU-502', "تنظيف نهائي ومخططات ما بعد التنفيذ", 'Units', 1, 1850.000),
        ]),
    ],
}

KITCHENS = {
    'cycle': "دورة تنفيذ المطابخ",
    'template': "عرض سعر مطبخ متكامل - عرض تجريبي",
    'customer': "نوال كريم",
    'lead': "مطبخ متكامل - فيلا ضاحية صباح السالم",
    'order_ref': "DEMO/KIT/2026/031",
    'sections': [
        ("المعاينة والتصميم", [
            ('KIT-101', "معاينة الموقع ورفع المقاسات", 'Units', 1, 180.000),
            ('KIT-102', "تصميم ثلاثي الأبعاد ومخطط التوزيع", 'Units', 1, 420.000),
            ('KIT-103', "عينات الأسطح والواجهات", 'Units', 3, 65.000),
        ]),
        ("التصنيع", [
            ('KIT-201', "هياكل MDF مقاوم للرطوبة", 'm', 24, 165.000),
            ('KIT-202', "واجهات أكريليك عالية اللمعان", 'm²', 38, 95.000),
            ('KIT-203', "أسطح كوارتز بسماكة 20 ملم", 'm²', 14.5, 185.000),
            ('KIT-204', "مفصلات ومجاري هيدروليك", 'Units', 86, 6.500),
        ]),
        ("التركيب", [
            ('KIT-301', "تركيب الوحدات السفلية والعلوية", 'm', 24, 42.000),
            ('KIT-302', "قص وتركيب الأسطح والحوض", 'Units', 1, 650.000),
            ('KIT-303', "توصيل الأجهزة والتمديدات", 'Units', 6, 85.000),
        ]),
        ("التشغيل والتسليم", [
            ('KIT-401', "تشغيل تجريبي وضبط الأبواب", 'Units', 1, 150.000),
            ('KIT-402', "تنظيف وتسليم ووثائق الضمان", 'Units', 1, 240.000),
        ]),
    ],
}


def log(m):
    print(f"  {m}")


def run(env):
    cycle = env['construction.cycle'].search([], limit=1)
    conf = ALUMINIUM if 'ألمنيوم' in (cycle.name or '') else KITCHENS
    company = env.company
    print("=" * 96)
    print(f"{company.name}  /  {conf['cycle']}")
    print("=" * 96)

    # ------------------------------------------------- 0. the ledger accounts
    # The billing module was installed after the chart on one company, so
    # its five contracting accounts existed but nothing pointed at them:
    # posting a certificate stopped on "no Retention Receivable account".
    wanted = {
        'contract_retention_receivable_account_id': '110303',
        'contract_advance_liability_account_id': '210201',
        'contract_asset_account_id': '110304',
        'contract_liability_account_id': '210202',
        'contract_revenue_account_id': '410101',
    }
    missing = {f: code for f, code in wanted.items() if not company[f]}
    if missing:
        values = {}
        for field, code in missing.items():
            account = env['account.account'].search([('code', '=', code)], limit=1)
            if account:
                values[field] = account.id
        company.sudo().write(values)
        log(f"contracting accounts set on the company: "
            f"{', '.join(sorted(wanted[f] for f in values))}")

    # ---------------------------------------------------------- 1. the people
    qs = env['res.users'].search([('login', '=', 'demo.qs')], limit=1)
    if not qs:
        qs = env['res.users'].create({
            'name': "مهندس الكميات - عرض", 'login': 'demo.qs',
            'password': 'demo.qs',
            'company_id': company.id, 'company_ids': [company.id],
            'group_ids': [Command.link(env.ref('base.group_user').id),
                          Command.link(env.ref('sales_team.group_sale_salesman').id),
                          Command.link(env.ref('project.group_project_manager').id)],
        })
        log(f"user {qs.login} created")
    customer = env['res.partner'].search(
        [('name', '=', conf['customer'])], limit=1)
    if not customer:
        customer = env['res.partner'].create({
            'name': conf['customer'],
            'is_company': conf is ALUMINIUM,
            'country_id': env.ref('base.kw').id})
        log(f"customer {customer.name} created")

    # -------------------------------------------------------- 2. the products
    uoms = {u.name: u for u in env['uom.uom'].search([])}
    products = {}
    for _section, items in conf['sections']:
        for code, name, uom, _qty, price in items:
            product = env['product.product'].search(
                [('default_code', '=', code)], limit=1)
            if not product:
                product = env['product.product'].create({
                    'name': name, 'default_code': code, 'type': 'service',
                    'list_price': price, 'uom_id': uoms[uom].id,
                    'invoice_policy': 'order',
                })
            products[code] = product
    log(f"{len(products)} priced items on the schedule")

    # -------------------------------------------------------- 3. the template
    template = env['sale.order.template'].search(
        [('name', '=', conf['template'])], limit=1)
    if not template:
        lines, sequence = [], 0
        for section, items in conf['sections']:
            sequence += 10
            lines.append(Command.create({
                'display_type': 'line_section', 'name': section,
                'sequence': sequence}))
            for code, name, _uom, qty, _price in items:
                sequence += 10
                lines.append(Command.create({
                    'product_id': products[code].id, 'name': name,
                    'product_uom_qty': qty, 'sequence': sequence}))
        template = env['sale.order.template'].create({
            'name': conf['template'], 'company_id': company.id,
            'sale_order_template_line_ids': lines})
        log(f"template {template.name}: {len(template.sale_order_template_line_ids)} lines")

    if cycle.sale_order_template_id != template:
        cycle.sale_order_template_id = template.id
    if not cycle.is_default:
        cycle.action_make_default()
    log(f"cycle is default={cycle.is_default}, priced from its own template")

    # ----------------------------------------------------- 4. the opportunity
    lead = env['crm.lead'].search([('name', '=', conf['lead'])], limit=1)
    if not lead:
        lead = env['crm.lead'].with_user(qs).create({
            'name': conf['lead'], 'type': 'opportunity',
            'partner_id': customer.id,
            'expected_revenue': sum(
                q * p for _s, items in conf['sections']
                for _c, _n, _u, q, p in items),
        })
        log(f"opportunity {lead.name}: cycle={lead.cycle_id.name or '-'}")

    # -------------------------------------------------------- 5. the quotation
    order = env['sale.order'].search(
        [('client_order_ref', '=', conf['order_ref'])], limit=1)
    if not order:
        lines, sequence = [], 0
        for section, items in conf['sections']:
            sequence += 10
            lines.append(Command.create({
                'display_type': 'line_section', 'name': section,
                'sequence': sequence}))
            for code, name, _uom, qty, price in items:
                sequence += 10
                lines.append(Command.create({
                    'product_id': products[code].id, 'name': name,
                    'boq_code': code, 'product_uom_qty': qty,
                    'price_unit': price, 'sequence': sequence}))
        order = env['sale.order'].with_user(qs).create({
            'partner_id': customer.id,
            'client_order_ref': conf['order_ref'],
            'opportunity_id': lead.id,
            'cycle_id': cycle.id,
            'date_order': fields.Datetime.now() - timedelta(days=45),
            'order_line': lines,
        })
        log(f"quotation {order.name}: {order.amount_untaxed:,.3f} over "
            f"{len(order.order_line.filtered(lambda l: not l.display_type))} items")
        order.with_user(qs).write({
            'acceptance_mode': 'document',
            'acceptance_reference': f"{conf['order_ref']}/LOA",
            'acceptance_date': fields.Date.today() - timedelta(days=40)})
        order.with_user(qs).action_record_acceptance()
        order.with_user(qs).action_confirm()
        order.invalidate_recordset()
        log(f"confirmed: project={order.project_id.name or '-'}")
        order.with_user(qs).action_build_payment_schedule()

    project = order.project_id or order.order_line.mapped('project_id')[:1]
    tasks = env['project.task'].search(
        [('project_id', '=', project.id), ('qty_agreed', '>', 0)])
    log(f"board: {len(tasks)} item cards, "
        f"{sum(len(t.check_ids) for t in tasks)} checks on them")

    # ------------------------------------------------------ 6. a month's work
    done = 0
    for task in tasks:
        if task.qty_executed:
            continue
        stage = task.cycle_stage_id
        share = {1: 1.0, 2: 0.8, 3: 0.55}.get(
            list(cycle.stage_ids).index(stage) + 1 if stage else 9, 0.0)
        if not share:
            continue
        task.with_user(qs).qty_executed = round(task.qty_agreed * share, 3)
        done += 1
    log(f"measured {done} items across the first three stages")

    # ------------------------------------------------------ 7. a certificate
    contract = env['construction.contract'].search(
        [('project_id', '=', project.id)], limit=1)
    if not contract:
        log("no contract: the billing module is not installed here")
    elif not contract.certificate_ids:
        cert = env['construction.payment.certificate'].with_user(qs).create({
            'contract_id': contract.id,
            'date': fields.Date.today() - timedelta(days=5)})
        cert.with_user(qs).action_measure_from_board()
        cert.invalidate_recordset()
        cert.with_user(qs).action_submit()
        admin = env['res.users'].browse(SUPERUSER_ID)
        cert.with_user(admin).action_approve()
        cert.with_user(admin).action_post()
        cert.invalidate_recordset()
        log(f"{cert.name}: {len(cert.line_ids)} items, "
            f"gross {cert.gross_amount:,.3f}, net {cert.net_payable:,.3f}, "
            f"state {cert.state}")
        log(f"contract {contract.name}: value {contract.contract_value:,.3f}, "
            f"certified {contract.certified_to_date:,.3f}")

    env.cr.commit()
    print("\ncommitted.")


run(env)
