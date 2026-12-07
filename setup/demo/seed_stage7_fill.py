"""Stage 7: bring the running villa up to a job somebody is actually on.

The finished villa is complete; the one left mid-flight was thin - no
subcontractor, no client material, one inspection, one certificate - so
most of what the system does could not be seen on the job you would open
to see it.
"""

from datetime import timedelta
from odoo import Command, fields


def log(m):
    print(f"  {m}")


def run(env):
    U = {k: env['res.users'].search([('login', '=', f'demo.{k}')], limit=1)
         for k in ('estimator', 'pm', 'buyer', 'surveyor', 'accountant',
                   'director')}
    c2 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/002')], limit=1)
    p2 = c2.project_id
    client = c2.partner_id
    print("=" * 100)
    print(f"STAGE 7 - filling out {p2.name}")
    print("=" * 100)

    # ------------------------------------------------- 1. client material
    if not p2.owner_material_location_id:
        p2.owner_partner_id = client.id
        store = p2.with_user(U['director']).action_prepare_owner_store()
        marble = env['product.product'].search(
            [('name', '=', "رخام المالك - عرض")], limit=1)
        ptype = env['stock.picking.type'].search(
            [('code', '=', 'incoming')], limit=1)
        pick = env['stock.picking'].with_user(U['director']).create({
            'picking_type_id': ptype.id,
            'location_id': env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': store.id,
            'owner_id': client.id,
            'move_ids': [Command.create({
                'product_id': marble.id, 'product_uom_qty': 180.0,
                'location_id': env.ref('stock.stock_location_suppliers').id,
                'location_dest_id': store.id})]})
        pick.action_confirm()
        pick.action_assign()
        for mv in pick.move_ids:
            mv.quantity = 180.0
            mv.picked = True
        pick.with_context(skip_backorder=True,
                          picking_ids_not_to_backorder=[]).button_validate()
        quants = env['stock.quant'].search(
            [('location_id', '=', store.id)])
        log(f"client material: 180 m² in {store.complete_name[:40]}, "
            f"valued {sum(quants.mapped('value')):,.3f}")
    else:
        log("client material already there")

    # ---------------------------------------------------- 2. subcontractor
    sub = env['construction.subcontract'].search(
        [('project_id', '=', p2.id)], limit=1)
    if not sub:
        partner = env['res.partner'].search(
            [('name', 'like', 'بدر الفهد')], limit=1)
        sub = env['construction.subcontract'].with_user(U['pm']).create({
            'name': 'DEMO/SUB/002',
            'title': "الأعمال الصحية والميكانيكية - الرميثية",
            'project_id': p2.id, 'partner_id': partner.id,
            'contract_value': 18500.000,
            'boq_line_ids': [Command.create({
                'name': "تمديدات صحية وتكييف", 'quantity': 1.0,
                'rate': 18500.000})]})
        sub.with_user(U['pm']).action_open()
        cert = env['construction.subcontract.certificate'].with_user(
            U['estimator']).create({
                'subcontract_id': sub.id,
                'date': fields.Date.today() - timedelta(days=20)})
        cert.with_user(U['estimator']).action_load_boq()
        for line in cert.line_ids:
            line.cumulative_qty = 0.45
        cert.with_user(U['estimator']).action_submit()
        cert.with_user(U['surveyor']).action_approve_qs()
        cert.with_user(U['pm']).action_approve_pm()
        cert.invalidate_recordset()
        log(f"subcontract {sub.name} {sub.contract_value:,.3f}; "
            f"{cert.name} at {cert.state} - finance has it")
    else:
        log("subcontract already there")

    # ------------------------------------------------------ 3. inspections
    boq = {b.code: b for b in c2.boq_line_ids}
    made = 0
    for code, qty, outcome in (('SRV-105', 400.0, 'pass'),
                               ('SRV-106', 200.0, 'pass'),
                               ('SRV-108', 120.0, 'pass'),
                               ('SRV-205', 300.0, 'fail')):
        item = boq.get(code)
        if not item:
            continue
        if env['construction.work.inspection'].search_count([
                ('boq_line_id', '=', item.id)]):
            continue
        values = {'contract_id': c2.id, 'boq_line_id': item.id,
                  'quantity': qty, 'is_mandatory': True,
                  'batch_reference': f"دفعة {code}",
                  'document_reference': f"DEMO/INSP/{code}",
                  'date': fields.Date.today() - timedelta(days=30)}
        insp = env['construction.work.inspection'].with_user(
            U['surveyor']).create(values)
        if outcome == 'pass':
            insp.with_user(U['surveyor']).action_pass()
        else:
            insp.with_user(U['surveyor']).finding = (
                "الطابوق المورّد لا يطابق العينة المعتمدة.")
            insp.with_user(U['surveyor']).action_fail()
        made += 1
    log(f"inspections added: {made} (one rejected, holding its quantity)")

    # -------------------------------------------------- 4. more measurement
    tasks = env['project.task'].search(
        [('project_id', '=', p2.id), ('qty_agreed', '>', 0)])
    measured = 0
    for task in tasks:
        if task.qty_executed:
            continue
        if task.blocking_drawing_count:
            continue
        task.with_user(U['surveyor']).qty_executed = round(
            task.qty_agreed * 0.6, 3)
        measured += 1
        if measured >= 6:
            break
    log(f"measured {measured} more items at 60%")

    # ---------------------------------------------- 5. a second certificate
    drafts = c2.certificate_ids.filtered(lambda x: x.state == 'draft')
    if drafts:
        cert = drafts[0]
        cert.with_user(U['surveyor']).action_measure_from_board()
        cert.invalidate_recordset()
        log(f"{cert.name} re-measured from the board: "
            f"{len(cert.line_ids)} items, {cert.gross_amount:,.3f}")

    # ------------------------------------------------- 6. a purchase to bill
    key = str(p2.account_id.id)
    steel = env['product.product'].search(
        [('name', '=', "حديد تسليح 16مم - عرض")], limit=1)
    vendor = env['res.partner'].search(
        [('name', 'like', 'الوفرة للحديد')], limit=1)
    po = env['purchase.order'].with_user(U['buyer']).create({
        'partner_id': vendor.id,
        'order_line': [Command.create({
            'product_id': steel.id, 'product_qty': 60.0,
            'price_unit': 97.5,
            'analytic_distribution': {key: 100.0}})]})
    po.with_user(U['buyer']).button_confirm()
    pick = po.picking_ids[:1]
    pick.action_assign()
    for mv in pick.move_ids:
        mv.quantity = 60.0
        mv.picked = True
    pick.with_context(skip_backorder=True,
                      picking_ids_not_to_backorder=[]).button_validate()
    po.action_create_invoice()
    bill = po.invoice_ids.filtered(lambda m: m.state == 'draft')[-1:]
    if bill:
        bill.invoice_date = fields.Date.today() - timedelta(days=10)
        bill.with_user(U['accountant']).action_post()
    p2.invalidate_recordset()
    log(f"purchase {po.name}: 60 received and billed; commitment "
        f"{p2.commitment_remaining:,.3f}, awaited "
        f"{p2.received_not_invoiced:,.3f}")

    env.cr.commit()
    import re
    p2.invalidate_recordset()
    print(f"\n{p2.name}: {p2.waiting_count} waiting")
    for line in re.findall(r'<li>(.*?)</li>', p2.next_actions or ''):
        print("   • " + re.sub('<[^>]+>', '', line)[:88])
    print("\nstage 7 committed.")


run(env)
