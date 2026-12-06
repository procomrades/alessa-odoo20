"""Stage 2: demo users with real role separation, then walk project one.

Every approval is made by somebody who is allowed to make it and who is not
the person who raised it, because that segregation is one of the things the
system enforces - driving it with a superuser would demonstrate nothing.
"""

from datetime import timedelta
from odoo import Command, fields

PWD_NOTE = "password set from the environment, not printed"
ASSUMPTION = (
    "<p><b>DEMO ASSUMPTION - not approved company policy.</b> "
    "Figures and periods on this record were chosen to make the "
    "demonstration coherent.</p>")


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
        # that. Splitting it would mean nobody could close the step: the
        # salesperson has the CRM rights, the project manager has the
        # project rights, and confirmation needs both.
        'estimator': ("بدر الحربي - مقدِّر", 'demo.estimator', [
            'sales_team.group_sale_salesman',
            'project.group_project_manager']),
        'pm': ("نوف الدويسان - مدير مشروع", 'demo.pm', [
            'project.group_project_manager',
            'alessa_cost_hierarchy.group_cost_node_manager']),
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
            'alessa_cost_hierarchy.group_budget_approver',
            'alessa_work_inspection.group_inspection_waiver',
            'alessa_project_lifecycle.group_change_order_approver',
            'alessa_project_lifecycle.group_project_closer',
            'alessa_owner_materials.group_owner_material_authoriser',
            'stock.group_tracking_owner',
            'stock.group_stock_manager']),
    }
    users = {}
    for key, (name, login, groups) in roles.items():
        user = env['res.users'].search([('login', '=', login)], limit=1)
        ids = [base] + [g(env, x) for x in groups]
        ids = [i for i in ids if i]
        if user:
            user.group_ids = [Command.set(ids)]
        else:
            user = env['res.users'].create({
                'name': name, 'login': login,
                'group_ids': [Command.set(ids)]})
        users[key] = user
        log(f"{key:11} {name:32} ({login}) - {len(ids)} groups")
    return users


def run(env):
    print("=" * 110)
    print("STAGE 2 - demo users, then project one end to end")
    print("=" * 110)
    print("\n--- demo users (passwords not set here; " + PWD_NOTE + ") ---")
    u = demo_users(env)
    env.cr.commit()

    client = env['res.partner'].search(
        [('name', '=', "شركة مشاريع الخيران العقارية")], limit=1)
    consultant = env['res.partner'].search(
        [('name', 'like', "نورة كريم")], limit=1)
    c1 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/001')], limit=1)
    c2 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/002')], limit=1)
    p1, p2 = c1.project_id, c2.project_id

    # project one started long enough ago that its defects period can end
    c1.write({'date_start': fields.Date.today() - timedelta(days=620),
              'date_end': fields.Date.today() - timedelta(days=200)})
    log(f"project one back-dated: {c1.date_start} to {c1.date_end}")

    # ---------------------------------------------------- 1. the variation
    print("\n--- 1. an approved variation moves the contract ---")
    boq_block = c1.boq_line_ids.filtered(lambda b: b.code == 'C1')
    vo = env['construction.change.order'].with_user(u['pm']).create({
        'contract_id': c1.id,
        'date': fields.Date.today() - timedelta(days=420),
        'origin': 'client',
        'reference': 'DEMO/SI/014',
        'reason': "تعليمات المالك: إضافة سور خارجي ومظلة سيارات، "
                  "بزيادة ٤٠٠ م٢ بلوك ومدة ٣٠ يومًا.",
        'time_extension_days': 30,
        'line_ids': [Command.create({
            'boq_line_id': boq_block.id,
            'name': "بلوك السور الخارجي والمظلة",
            'uom_id': boq_block.uom_id.id,
            'quantity': 400.0, 'rate': boq_block.rate})],
    })
    before = c1.contract_value
    vo.with_user(u['pm']).action_submit()
    vo.with_user(u['director']).action_approve()
    c1.invalidate_recordset()
    log(f"{vo.name}: {before:,.3f} -> {c1.contract_value:,.3f} "
        f"(+{vo.amount:,.3f}); original kept at {c1.original_value:,.3f}")
    log(f"item C1 ceiling now {boq_block.quantity:,.3f}, "
        f"completion moved to {c1.date_end}")
    env.cr.commit()

    # ---------------------------------------------------- 2. inspections
    print("\n--- 2. inspection holds only the quantity it covers ---")
    boq_struct = c1.boq_line_ids.filtered(lambda b: b.code == 'B1')
    passed = env['construction.work.inspection'].with_user(u['surveyor']).create({
        'contract_id': c1.id, 'boq_line_id': boq_struct.id,
        'quantity': 600.0, 'is_mandatory': True,
        'batch_reference': 'صبّات 1-14',
        'document_reference': 'DEMO/INSP/REQ/31',
        'date': fields.Date.today() - timedelta(days=400)})
    passed.with_user(u['surveyor']).action_pass()
    rejected = env['construction.work.inspection'].with_user(u['surveyor']).create({
        'contract_id': c1.id, 'boq_line_id': boq_struct.id,
        'quantity': 20.0, 'is_mandatory': True,
        'batch_reference': 'صبّة 15',
        'document_reference': 'DEMO/INSP/REQ/32',
        'finding': "تعشيش في وجه الكمرة، يحتاج معالجة وإعادة فحص.",
        'date': fields.Date.today() - timedelta(days=398)})
    rejected.with_user(u['surveyor']).action_fail()
    log(f"{passed.name} passed 600.000, {rejected.name} rejected 20.000 "
        f"of a 620.000 item")
    again = env['construction.work.inspection'].browse(
        rejected.with_user(u['surveyor']).action_reinspect()['res_id'])
    again.with_user(u['surveyor']).write({
        'date': fields.Date.today() - timedelta(days=380),
        'document_reference': 'DEMO/INSP/REQ/38'})
    again.with_user(u['surveyor']).action_pass()
    log(f"{again.name} re-inspected the same 20.000 and passed; "
        f"{rejected.name} stays on file as rejected")
    env.cr.commit()

    # ---------------------------------------------------- 3. certificates
    print("\n--- 3. certificates, cumulative, each billing the difference ---")
    full = {b.code: b.quantity for b in c1.boq_line_ids}
    schedule = [
        (380, {'A1': 2400.0, 'A2': 480.0}),
        (330, {'B1': 620.0, 'B2': 78.0}),
        (280, {'C1': full['C1'], 'D1': 1.0}),
        (230, {'D2': 1.0, 'E1': 1.0}),
    ]
    # a cumulative certificate carries EVERY item measured to date, not
    # only the ones new this period: measuring only the new items makes the
    # period value negative, because the previous figure covers them all
    to_date = {}
    for days_ago, measures in schedule:
        to_date.update(measures)
        cert = env['construction.payment.certificate'].with_user(u['surveyor']).create({
            'contract_id': c1.id,
            'date': fields.Date.today() - timedelta(days=days_ago),
            'line_ids': [Command.create({
                'boq_line_id': c1.boq_line_ids.filtered(
                    lambda b, code=code: b.code == code).id,
                'cumulative_qty': qty})
                for code, qty in to_date.items()],
        })
        cert.with_user(u['surveyor']).action_submit()
        cert.with_user(u['accountant']).action_approve()
        cert.with_user(u['accountant']).action_post()
        cert.invalidate_recordset()
        log(f"{cert.name} {cert.date}: gross {cert.gross_amount:>12,.3f} "
            f"retention {cert.retention_amount:>10,.3f} "
            f"net {cert.net_payable:>12,.3f} -> {cert.move_id.name}")
        env.cr.commit()

    c1.invalidate_recordset()
    log(f"certified to date {c1.certified_to_date:,.3f} of "
        f"{c1.contract_value:,.3f}; retention held "
        f"{c1.retention_outstanding:,.3f}")

    print("\nstage 2a committed: variation, inspections, four posted "
          "certificates with their invoices.")


run(env)
