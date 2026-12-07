"""Give the aluminium and kitchens jobs the cost their progress is measured by.

Both sibling demos read 0% complete, and the field was right to say so:
completion on these contracts is cost to cost, the budgeted cost was zero,
and not one dinar had been recorded against either job. A percentage with
no denominator is zero, and a job with no spend has nothing to divide.

So nothing here is typed into the bar. The budget is built item by item
from the schedule of works, each group of items carrying the cost ratio
that trade actually runs at - bought-in material thin, design and
commissioning fat - and the spend is raised as real documents against the
job's analytic account: the supplier's bill for what was delivered and the
subcontractor's for what was worked, each priced at the same ratios and
quantified by what the board says was executed. The bar then reads the
cost of the work that is really done, and the margin left is the margin
the job was sold with.

Run per company:
    odoo shell -d alessa_aluminium  < seed_siblings_cost.py
    odoo shell -d alessa_kitchens   < seed_siblings_cost.py
"""

from datetime import timedelta
from odoo import Command, fields

# What each group of items costs to deliver, as a share of what it sells
# for. Aluminium buys most of its contract in: profile, glass and gaskets
# leave little between the invoice and the rate. Design, testing and
# handover are the company's own hours, so they keep most of their value.
ALUMINIUM = {
    'marker': 'ALU-',
    'supplier': "شركة الخليج لقطاعات الألمنيوم",
    'subcontractor': "ورشة سالم الفهد للألمنيوم",
    'factors': {'1': 0.55, '2': 0.78, '3': 0.62, '4': 0.68, '5': 0.50},
    # BoQ item -> the stocked material it is delivered as, and its unit
    'materials': {
        'ALU-201': ('ALU-PROF', "كجم"),
        'ALU-202': ('ALU-GLASS', "م²"),
        'ALU-203': ('ALU-ACC', "م"),
    },
    'labour': {
        '1': "رفع مقاسات وإعداد مخططات تنفيذية",
        '3': "تصنيع وتجميع بالورشة",
        '4': "تركيب بالموقع: مراسي وإطارات وسيليكون",
        '5': "اختبارات التسرب والتسليم",
    },
    'service': "أعمال باطن - ألمنيوم",
}

KITCHENS = {
    'marker': 'KIT-',
    'supplier': "مؤسسة الرميثية لألواح المطابخ",
    'subcontractor': "ورشة سالم كريم للنجارة",
    'factors': {'1': 0.45, '2': 0.70, '3': 0.60, '4': 0.45},
    'materials': {
        'KIT-201': ('KIT-BOARD', "م"),
        'KIT-203': ('KIT-TOP', "م²"),
        'KIT-204': ('KIT-HW', "حبة"),
    },
    'labour': {
        '1': "معاينة وتصميم ثلاثي الأبعاد",
        '2': "تصنيع الواجهات الأكريليك",
        '3': "تركيب الوحدات والأسطح والتوصيلات",
        '4': "تشغيل تجريبي وتسليم",
    },
    'service': "أعمال باطن - مطابخ",
}


def log(m):
    print(f"  {m}")


def _partner(env, name, **extra):
    partner = env['res.partner'].search([('name', '=', name)], limit=1)
    if not partner:
        values = {'name': name, 'country_id': env.ref('base.kw').id}
        values.update(extra)
        partner = env['res.partner'].create(values)
        log(f"partner created: {name}")
    return partner


def _service(env, name):
    product = env['product.product'].search(
        [('name', '=', name)], limit=1)
    if not product:
        product = env['product.product'].create({
            'name': name, 'type': 'service',
            'purchase_ok': True, 'sale_ok': False,
            'uom_id': env.ref('uom.product_uom_unit').id})
        log(f"service item created: {name}")
    return product


def _executed(env, project, code):
    """What the board says has been executed against one BoQ item."""
    task = env['project.task'].search(
        [('project_id', '=', project.id), ('name', 'like', code)], limit=1)
    return task.qty_executed if task else 0.0


def run(env):
    cycle = env['construction.cycle'].search([], limit=1)
    conf = ALUMINIUM if 'ألمنيوم' in (cycle.name or '') else KITCHENS
    company = env.company
    print("=" * 96)
    print(f"{company.name}  /  cost on the job")
    print("=" * 96)

    contracts = env['construction.contract'].search([]).filtered(
        lambda c: any((b.code or '').startswith(conf['marker'])
                      for b in c.boq_line_ids))
    if not contracts:
        log("no contract here carries a coded schedule of works; nothing to do")
        return

    supplier = _partner(env, conf['supplier'], is_company=True,
                        supplier_rank=1)
    subcontractor = _partner(env, conf['subcontractor'], is_company=True,
                             supplier_rank=1)
    service = _service(env, conf['service'])
    today = fields.Date.today()

    for contract in contracts:
        project = contract.project_id
        account = contract.analytic_account_id or project.account_id
        if not account:
            log(f"{contract.name}: no analytic account, skipped")
            continue
        key = str(account.id)

        # ------------------------------------------- 1. the budget, built up
        budget = 0.0
        for line in contract.boq_line_ids:
            group = (line.code or ' ')[len(conf['marker'])]
            budget += line.amount * conf['factors'].get(group, 0.65)
        budget = round(budget, 3)
        if not contract.estimated_cost:
            contract.estimated_cost = budget
            log(f"{contract.name}: budgeted cost {budget:,.3f} built from "
                f"{len(contract.boq_line_ids)} items against a contract of "
                f"{contract.contract_value:,.3f} "
                f"({(1 - budget / contract.contract_value) * 100:.1f}% margin)")
        else:
            log(f"{contract.name}: budget already set at "
                f"{contract.estimated_cost:,.3f}")

        # A job that already carries recorded cost is left alone: raising
        # the same spend twice is exactly the error this is meant to avoid.
        existing = env['account.analytic.line'].search_count(
            [('account_id', '=', account.id), ('amount', '<', 0)])
        if existing:
            log(f"{contract.name}: {existing} cost line(s) already on the "
                f"job, nothing raised")
            continue

        # ------------------------------------- 2. what the supplier delivered
        material_lines = []
        for code, (default_code, unit) in conf['materials'].items():
            item = contract.boq_line_ids.filtered(lambda b: b.code == code)[:1]
            if not item:
                continue
            done = _executed(env, project, code)
            if not done:
                continue
            product = env['product.product'].search(
                [('default_code', '=', default_code)], limit=1)
            if not product:
                continue
            group = code[len(conf['marker'])]
            rate = round(item.rate * conf['factors'][group], 3)
            material_lines.append(Command.create({
                'product_id': product.id,
                'name': f"{item.name} - {done:,.0f} {unit}",
                'quantity': done, 'price_unit': rate,
                'analytic_distribution': {key: 100.0}}))

        if material_lines:
            bill = env['account.move'].create({
                'move_type': 'in_invoice',
                'partner_id': supplier.id,
                'invoice_date': today - timedelta(days=24),
                'ref': f"DEMO/MAT/{contract.name[-4:]}",
                'invoice_line_ids': material_lines})
            bill.action_post()
            log(f"{contract.name}: material billed {bill.amount_untaxed:,.3f} "
                f"on {len(material_lines)} line(s)")

        # ------------------------------------ 3. what the subcontractor worked
        labour_lines = []
        for group, label in conf['labour'].items():
            amount = 0.0
            for line in contract.boq_line_ids:
                code = line.code or ''
                if not code.startswith(conf['marker']):
                    continue
                if code[len(conf['marker'])] != group:
                    continue
                if code in conf['materials']:
                    continue
                done = _executed(env, project, code)
                if not done or not line.quantity:
                    continue
                amount += done * line.rate * conf['factors'][group]
            amount = round(amount, 3)
            if amount <= 0:
                continue
            labour_lines.append(Command.create({
                'product_id': service.id, 'name': label,
                'quantity': 1.0, 'price_unit': amount,
                'analytic_distribution': {key: 100.0}}))

        if labour_lines:
            bill = env['account.move'].create({
                'move_type': 'in_invoice',
                'partner_id': subcontractor.id,
                'invoice_date': today - timedelta(days=12),
                'ref': f"DEMO/SUB/{contract.name[-4:]}",
                'invoice_line_ids': labour_lines})
            bill.action_post()
            log(f"{contract.name}: labour billed {bill.amount_untaxed:,.3f} "
                f"on {len(labour_lines)} line(s)")

        contract.invalidate_recordset()
        log(f"{contract.name}: spent {contract.actual_cost:,.3f} of "
            f"{contract.estimated_cost:,.3f} -> {contract.progress_percent:.1f}% "
            f"complete, earning {contract.revenue_earned:,.3f} against "
            f"{contract.certified_to_date:,.3f} certified")

    env.cr.commit()
    print("\ncost committed.")


run(env)
