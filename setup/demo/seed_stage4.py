"""Stage 4: the cost side, so the margin is a figure somebody could believe.

Project one closed with a 95.4% margin, because the only cost on it was one
steel purchase. A contracting job's cost is materials, subcontractors and
labour, so those go on here - and the closure is reopened, costed, and
closed again, which also demonstrates the reopening trail.
"""

from datetime import timedelta
from odoo import Command, fields


def log(m):
    print(f"  {m}")


def run(env):
    U = {k: env['res.users'].search([('login', '=', f'demo.{k}')], limit=1)
         for k in ('pm', 'buyer', 'surveyor', 'accountant', 'director')}
    U['estimator'] = env['res.users'].search(
        [('login', '=', 'demo.estimator')], limit=1)
    # four roles, four people. The system refused one person walking all
    # four approvals, which is the control working: so the demo gives each
    # stage to the person whose job it is.
    for xid, who in (
        ('pc_construction_subcontract.group_subcontract_user', 'estimator'),
        ('pc_construction_subcontract.group_subcontract_qs', 'surveyor'),
        ('pc_construction_subcontract.group_subcontract_pm', 'pm'),
        ('pc_construction_subcontract.group_subcontract_finance', 'accountant'),
        ('pc_construction_subcontract.group_subcontract_user', 'director'),
    ):
        grp = env.ref(xid, raise_if_not_found=False)
        if grp:
            grp.sudo().write({'user_ids': [Command.link(U[who].id)]})
            log(f"{xid.split('.')[-1]:32} -> {U[who].name}")

    c1 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/001')], limit=1)
    p1 = c1.project_id
    key = str(p1.account_id.id)
    sub_partner = env['res.partner'].search(
        [('name', 'like', 'بدر الفهد')], limit=1)
    closure = c1.closure_ids[:1]

    print("=" * 110)
    print("STAGE 4 - the cost side")
    print("=" * 110)

    # reopen, because a closed project is not quietly edited
    if closure and closure.state == 'closed':
        closure.with_user(U['director']).write({
            'reopen_reason': "إضافة تكاليف المواد والباطن التي لم تُسجَّل "
                             "قبل الإقفال (بيانات عرض)."})
        closure.with_user(U['director']).action_reopen()
        log(f"{closure.name} reopened, with the reason on the record")

    # ------------------------------------------------- vendor bills for cost
    print("\n--- material and labour cost, billed to the project ---")
    expense = env['account.account'].search(
        [('account_type', '=', 'expense_direct_cost')], limit=1) \
        or env['account.account'].search([('account_type', '=', 'expense')],
                                         limit=1)
    journal = env['account.journal'].search([('type', '=', 'purchase')], limit=1)
    # scaled to the template's contract value: a 443,345 villa that cost
    # 151,005 would show a 66% margin, which nobody would believe
    costs = [
        ("مصنع بنيان للخرسانة الجاهزة",
         "خرسانة جاهزة C35 - اللبشة والحوائط والأسقف", 95000.000, 330),
        ("مؤسسة شدادية لمواد البناء",
         "طابوق أسود وأبيض وقواطع داخلية", 38000.000, 300),
        ("شركة الوفرة للحديد والصلب",
         "حديد تسليح - توريدات المراحل", 72000.000, 290),
        ("مقاولات بدر الفهد للأعمال الكهربائية",
         "عمالة وتنفيذ - دفعات على الحساب", 88000.000, 260),
        ("مكتب نورة كريم للاستشارات الهندسية",
         "مصروفات موقع، معدات، عزل وتشطيبات", 72000.000, 240),
    ]
    total = 0.0
    for vendor_name, label, amount, days_ago in costs:
        vendor = env['res.partner'].search([('name', '=', vendor_name)], limit=1)
        ref = f"DEMO/BILL/{days_ago}"
        if env['account.move'].search_count(
                [('ref', '=', ref), ('move_type', '=', 'in_invoice')]):
            log(f"{ref} already posted, skipped")
            continue
        bill = env['account.move'].with_user(U['accountant']).create({
            'move_type': 'in_invoice',
            'partner_id': vendor.id,
            'invoice_date': fields.Date.today() - timedelta(days=days_ago),
            'date': fields.Date.today() - timedelta(days=days_ago),
            'journal_id': journal.id,
            'ref': ref,
            'invoice_line_ids': [Command.create({
                'name': label, 'quantity': 1.0, 'price_unit': amount,
                'account_id': expense.id,
                'analytic_distribution': {key: 100.0}})],
        })
        bill.action_post()
        total += amount
        log(f"{bill.name} {vendor_name[:28]:30} {amount:>11,.3f}")
    p1.invalidate_recordset()
    c1.invalidate_recordset()
    log(f"billed cost added {total:,.3f}")
    log(f"recognised cost now {p1.recognised_cost:,.3f}")
    env.cr.commit()

    # ------------------------------------------------ a subcontract, posted
    print("\n--- a subcontractor, certified and billed ---")
    sub = env['construction.subcontract'].search(
        [('name', 'like', 'DEMO/SUB')], limit=1)
    if not sub:
        sub = env['construction.subcontract'].with_user(U['pm']).create({
            'name': 'DEMO/SUB/001',
            'title': "الأعمال الكهربائية - فيلا الخيران",
            'project_id': p1.id,
            'partner_id': sub_partner.id,
            'contract_value': 25000.000,
            'boq_line_ids': [Command.create({
                'name': "تمديدات وتوصيل لوحات التوزيع",
                'quantity': 1.0, 'rate': 25000.000})],
        })
        sub.with_user(U['pm']).action_open()
    log(f"{sub.name}: {sub.title} = {sub.contract_value:,.3f}")
    cert = env['construction.subcontract.certificate'].search(
        [('subcontract_id', '=', sub.id)], limit=1)
    if not cert:
        cert = env['construction.subcontract.certificate'].with_user(
            U['estimator']).create({
                'subcontract_id': sub.id,
                'date': fields.Date.today() - timedelta(days=250)})
        cert.with_user(U['estimator']).action_load_boq()
        for line in cert.line_ids:
            line.cumulative_qty = 1.0
    try:
        if cert.state == 'draft':
            cert.with_user(U['estimator']).action_submit()
        cert.with_user(U['surveyor']).action_approve_qs()
        cert.with_user(U['pm']).action_approve_pm()
        cert.with_user(U['accountant']).action_approve_finance()
        cert.with_user(U['accountant']).action_post()
        cert.invalidate_recordset()
        log(f"{cert.name} posted by four different people: "
            f"gross {cert.gross_amount:,.3f}, net {cert.net_payable:,.3f}, "
            f"bill {cert.move_id.name or '-'}")
    except Exception as exc:                                # noqa: BLE001
        log(f"subcontract certificate stopped at {cert.state}: {exc}")
    env.cr.commit()

    # ----------------------------------------------------- close again
    print("\n--- closing again, now that the cost is on ---")
    c1.invalidate_recordset()
    p1.invalidate_recordset()
    closure.invalidate_recordset()
    blockers = closure._closure_blockers()
    for b in blockers:
        log(f"  open: {b}")
    if not blockers:
        closure.with_user(U['director']).write({'state': 'draft'})
        closure.with_user(U['director']).action_close()
        closure.invalidate_recordset()
    log(f"{closure.name}: {closure.state}")
    log(f"  original   {closure.original_value:>12,.3f}")
    log(f"  variations {closure.variations_value:>12,.3f}")
    log(f"  final      {closure.final_value:>12,.3f}")
    log(f"  certified  {closure.certified_to_date:>12,.3f}")
    log(f"  cost       {closure.actual_cost:>12,.3f}")
    log(f"  margin     {closure.margin:>12,.3f} "
        f"({closure.margin_percent:.1f}%)")
    env.cr.commit()
    print("\nstage 4 committed.")


run(env)
