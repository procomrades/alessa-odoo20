"""Stage 2: a variation, inspections, and certificates measured by phase.

The certificates follow the template's own six phases, because that is how
a villa is actually measured: a month's work closes a phase, not a slice of
every item at once. The item codes are read from the contract rather than
written here, so this stage does not care which template the job came from.
"""

from datetime import timedelta
from odoo import Command, fields


def log(m):
    print(f"  {m}")


def g(env, xid):
    rec = env.ref(xid, raise_if_not_found=False)
    return rec.id if rec else None


def demo_users(env):
    """Six roles, each holding only the rights its job needs."""
    base = g(env, 'base.group_user')
    roles = {
        # DEMO ROLE DECISION: the estimator also holds project manager,
        # because confirming an accepted quotation writes the project and
        # its task board, and Odoo checks write access on the project for
        # that. Splitting it would mean nobody could close the step.
        'estimator': ("بدر الحربي - مقدِّر", 'demo.estimator', [
            'sales_team.group_sale_salesman',
            'project.group_project_manager']),
        'pm': ("نوف الدويسان - مدير مشروع", 'demo.pm', [
            'project.group_project_manager',
            'pc_construction_cost_hierarchy.group_cost_node_manager']),
        'buyer': ("يوسف العيدان - مشتريات", 'demo.buyer', [
            'purchase.group_purchase_manager', 'stock.group_stock_user']),
        'surveyor': ("مريم الفيلكاوي - مساحة", 'demo.surveyor', [
            'project.group_project_user', 'account.group_account_invoice']),
        'accountant': ("سعود المطيري - مالية", 'demo.accountant', [
            'account.group_account_manager']),
        'director': ("هيا الجاسم - إدارة", 'demo.director', [
            'account.group_account_manager',
            'purchase.group_purchase_manager',
            'project.group_project_manager',
            'pc_construction_cost_hierarchy.group_budget_approver',
            'pc_construction_inspection.group_inspection_waiver',
            'pc_construction_lifecycle.group_change_order_approver',
            'pc_construction_lifecycle.group_project_closer',
            'pc_construction_owner_materials.group_owner_material_authoriser',
            'stock.group_tracking_owner', 'stock.group_stock_manager']),
    }
    users = {}
    for key, (name, login, groups) in roles.items():
        user = env['res.users'].search([('login', '=', login)], limit=1)
        ids = [i for i in [base] + [g(env, x) for x in groups] if i]
        if user:
            user.group_ids = [Command.set(ids)]
        else:
            user = env['res.users'].create({
                'name': name, 'login': login,
                'group_ids': [Command.set(ids)]})
        users[key] = user
    return users


def phase_of(code):
    """SRV-204 belongs to phase 2. The template numbers them that way."""
    digits = ''.join(ch for ch in (code or '') if ch.isdigit())
    return int(digits[0]) if digits else 0


def run(env):
    print("=" * 110)
    print("STAGE 2 - variation, inspections, certificates by phase")
    print("=" * 110)
    u = demo_users(env)
    c1 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/001')], limit=1)
    by_code = {b.code: b for b in c1.boq_line_ids}
    log(f"{c1.name}: {len(by_code)} items, {c1.contract_value:,.3f}")

    # ---------------------------------------------------- 1. the variation
    print("\n--- 1. an approved variation moves the contract ---")
    block = by_code.get('SRV-206')
    vo = env['construction.change.order'].with_user(u['pm']).create({
        'contract_id': c1.id,
        'date': fields.Date.today() - timedelta(days=420),
        'origin': 'client', 'reference': 'DEMO/SI/014',
        'reason': "تعليمات المالك: إضافة غرفة خدم ومخزن بالسرداب، "
                  "بزيادة ٢٢٠ م٢ قواطع داخلية ومدة ٣٠ يومًا.",
        'time_extension_days': 30,
        'line_ids': [Command.create({
            'boq_line_id': block.id,
            'name': "قواطع غرفة الخدم والمخزن",
            'uom_id': block.uom_id.id,
            'quantity': 220.0, 'rate': block.rate})],
    })
    before = c1.contract_value
    vo.with_user(u['pm']).action_submit()
    vo.with_user(u['director']).action_approve()
    c1.invalidate_recordset()
    log(f"{vo.name}: {before:,.3f} -> {c1.contract_value:,.3f} "
        f"(+{vo.amount:,.3f}); original kept at {c1.original_value:,.3f}")
    log(f"  {block.code} ceiling now {block.quantity:,.3f} "
        f"{block.uom_id.name}, completion moved to {c1.date_end}")
    env.cr.commit()

    # -------------------------------------------------- 2. the inspections
    print("\n--- 2. inspection holds only the quantity it covers ---")
    conc = by_code.get('SRV-204')
    good = env['construction.work.inspection'].with_user(u['surveyor']).create({
        'contract_id': c1.id, 'boq_line_id': conc.id,
        'quantity': conc.quantity - 18.0, 'is_mandatory': True,
        'batch_reference': 'صبّات 1-22',
        'document_reference': 'DEMO/INSP/REQ/31',
        'date': fields.Date.today() - timedelta(days=400)})
    good.with_user(u['surveyor']).action_pass()
    bad = env['construction.work.inspection'].with_user(u['surveyor']).create({
        'contract_id': c1.id, 'boq_line_id': conc.id,
        'quantity': 18.0, 'is_mandatory': True,
        'batch_reference': 'صبّة 23',
        'document_reference': 'DEMO/INSP/REQ/32',
        'finding': "تعشيش في وجه الجسر الرئيسي، يحتاج معالجة وإعادة فحص.",
        'date': fields.Date.today() - timedelta(days=398)})
    bad.with_user(u['surveyor']).action_fail()
    log(f"{good.name} passed {good.quantity:,.3f} m³, "
        f"{bad.name} rejected {bad.quantity:,.3f} m³ of {conc.quantity:,.3f}")
    again = env['construction.work.inspection'].browse(
        bad.with_user(u['surveyor']).action_reinspect()['res_id'])
    again.with_user(u['surveyor']).write({
        'date': fields.Date.today() - timedelta(days=380),
        'document_reference': 'DEMO/INSP/REQ/38'})
    again.with_user(u['surveyor']).action_pass()
    log(f"{again.name} re-inspected the same {again.quantity:,.3f} and "
        f"passed; {bad.name} stays on file as rejected")
    env.cr.commit()

    # ------------------------------------------------- 3. the certificates
    print("\n--- 3. certificates, one per phase, each billing the difference ---")
    # a cumulative certificate carries every item measured to date, not only
    # the ones new this period: measuring only the new items makes the period
    # value negative, because the previous figure covers them all
    phases = {}
    for code, item in by_code.items():
        phases.setdefault(phase_of(code), []).append(item)
    to_date = {}
    days = 400
    for phase in sorted(phases):
        for item in phases[phase]:
            to_date[item.id] = item.quantity
        days -= 55
        cert = env['construction.payment.certificate'].with_user(
            u['surveyor']).create({
                'contract_id': c1.id,
                'date': fields.Date.today() - timedelta(days=days),
                'line_ids': [Command.create({
                    'boq_line_id': bid, 'cumulative_qty': qty})
                    for bid, qty in to_date.items()]})
        cert.with_user(u['surveyor']).action_submit()
        cert.with_user(u['accountant']).action_approve()
        cert.with_user(u['accountant']).action_post()
        cert.invalidate_recordset()
        log(f"{cert.name} phase {phase} {cert.date}: "
            f"gross {cert.gross_amount:>12,.3f} "
            f"retention {cert.retention_amount:>10,.3f} "
            f"net {cert.net_payable:>12,.3f} -> {cert.move_id.name}")
        env.cr.commit()

    c1.invalidate_recordset()
    log(f"certified to date {c1.certified_to_date:,.3f} of "
        f"{c1.contract_value:,.3f}; retention held "
        f"{c1.retention_outstanding:,.3f}")
    print("\nstage 2 committed.")


run(env)
