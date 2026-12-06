"""Stage 3: procurement, client material, collection, handover, closure.

Project one is carried to a closed set of books. Project two is left at the
points worth driving by hand.
"""

from datetime import timedelta
from odoo import Command, fields

ASSUMPTION = ("<p><b>DEMO ASSUMPTION - not approved company policy.</b></p>")


def log(m):
    print(f"  {m}")


def run(env):
    U = {k: env['res.users'].search([('login', '=', f'demo.{k}')], limit=1)
         for k in ('estimator', 'pm', 'buyer', 'surveyor', 'accountant',
                   'director')}
    c1 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/001')], limit=1)
    c2 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/002')], limit=1)
    p1, p2 = c1.project_id, c2.project_id
    client = c1.partner_id
    consultant = env['res.partner'].search([('name', 'like', "نورة كريم")], limit=1)
    steel = env['product.product'].search(
        [('name', '=', "حديد تسليح 16مم - عرض")], limit=1)
    marble = env['product.product'].search([('name', '=', "رخام المالك - عرض")],
                                           limit=1)
    if not marble:
        marble = env['product.product'].create({
            'name': "رخام المالك - عرض", 'type': 'consu', 'is_storable': True,
            'standard_price': 0.0})
    vendors = env['res.partner'].search([('supplier_rank', '>', 0)], limit=3)

    print("=" * 110)
    print("STAGE 3 - procurement, client material, handover, closure")
    print("=" * 110)

    # ------------------------------------------------- 1. vendor comparison
    print("\n--- 1. three quotations compared, one chosen with a reason ---")
    key = str(p1.account_id.id)
    offers = [(vendors[0], 97.500, 21, "30 Days"),
              (vendors[1], 92.000, 38, "45 Days"),
              (vendors[2], 99.000, 14, "15 Days")]
    terms = {t.name: t for t in env['account.payment.term'].search([])}
    rfqs = env['purchase.order']
    for vendor, price, lead, pay in offers:
        po = env['purchase.order'].with_user(U['buyer']).create({
            'partner_id': vendor.id,
            'date_planned': fields.Datetime.now() + timedelta(days=lead),
            'payment_term_id': terms[pay].id if pay in terms else False,
            'order_line': [Command.create({
                'product_id': steel.id, 'product_qty': 78.0,
                'price_unit': price,
                'analytic_distribution': {key: 100.0}})],
        })
        rfqs |= po
    env['purchase.order.group'].create({'order_ids': [Command.set(rfqs.ids)]})
    chosen = rfqs[0]
    chosen.with_user(U['buyer']).selection_reason = (
        "أغلى من بنيان بـ٤٢٩ د.ك، لكنه الوحيد القادر على التوريد قبل "
        "صبّة السقف. الفارق أقل من تكلفة تأخير أسبوعين."
    )
    chosen.with_user(U['buyer']).action_select_quotation()
    log(f"{chosen.name} chosen from {len(rfqs)}; reason recorded by "
        f"{chosen.selected_uid.name}")
    for other in rfqs - chosen:
        log(f"  {other.name}: qty cleared to "
            f"{sum(other.order_line.mapped('product_qty')):.2f}, "
            f"state {other.state} (on file, not cancelled)")
    action = chosen.with_user(U['buyer']).button_confirm()
    if isinstance(action, dict):
        env['purchase.alternative.warning'].with_context(
            **action['context']).create({}).action_keep_alternatives()
    chosen.invalidate_recordset()
    log(f"{chosen.name} confirmed: {chosen.state}, "
        f"{chosen.amount_untaxed:,.3f}")
    env.cr.commit()

    # ------------------------------------------- 2. receive and bill partly
    print("\n--- 2. received in full, billed in part: the indicators split ---")
    pick = chosen.picking_ids[:1]
    pick.action_assign()
    for mv in pick.move_ids:
        mv.quantity = 78.0
        mv.picked = True
    pick.with_context(skip_backorder=True,
                      picking_ids_not_to_backorder=[]).button_validate()
    chosen.action_create_invoice()
    bill = chosen.invoice_ids.filtered(lambda m: m.state == 'draft')[-1:]
    bill.invoice_date = fields.Date.today() - timedelta(days=150)
    for line in bill.invoice_line_ids:
        line.quantity = 60.0
    bill.action_post()
    p1.invalidate_recordset()
    log(f"ordered 78, received 78, billed 60")
    log(f"  ordered not received : {p1.commitment_remaining:>12,.3f}")
    log(f"  received not invoiced: {p1.received_not_invoiced:>12,.3f}")
    log(f"  invoiced by vendors  : {p1.purchase_invoiced:>12,.3f}")
    log(f"  recognised cost      : {p1.recognised_cost:>12,.3f}")
    env.cr.commit()

    # ------------------------------------------------- 3. client material
    print("\n--- 3. the client's own marble, valued at nothing ---")
    p1.owner_partner_id = client.id
    store = p1.with_user(U['director']).action_prepare_owner_store()
    ptype = env['stock.picking.type'].search([('code', '=', 'incoming')], limit=1)
    recv = env['stock.picking'].with_user(U['director']).create({
        'picking_type_id': ptype.id,
        'location_id': env.ref('stock.stock_location_suppliers').id,
        'location_dest_id': store.id,
        'owner_id': client.id,
        'move_ids': [Command.create({
            'product_id': marble.id, 'product_uom_qty': 320.0,
            'location_id': env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': store.id})],
    })
    recv.action_confirm()
    recv.action_assign()
    for mv in recv.move_ids:
        mv.quantity = 320.0
        mv.picked = True
    recv.with_context(skip_backorder=True,
                      picking_ids_not_to_backorder=[]).button_validate()
    quants = env['stock.quant'].search(
        [('product_id', '=', marble.id), ('location_id', '=', store.id)])
    log(f"{store.complete_name}: 320 m2 received, owner {client.name}")
    log(f"  valued at {sum(quants.mapped('value')):,.3f} - the client's "
        f"material is not our asset")
    env.cr.commit()

    # -------------------------------------------------- 4. collect the cash
    print("\n--- 4. the customer pays ---")
    invoices = c1.certificate_ids.mapped('move_id').filtered(
        lambda m: m.state == 'posted')
    paid = 0.0
    for inv in invoices[:3]:
        wizard = env['account.payment.register'].with_user(U['accountant']).with_context(
            active_model='account.move', active_ids=inv.ids).create({
                'payment_date': inv.invoice_date + timedelta(days=35)})
        wizard._create_payments()
        paid += inv.amount_total
    log(f"{len(invoices[:3])} invoices collected, {paid:,.3f}; "
        f"{len(invoices) - 3} left outstanding for the demo")
    env.cr.commit()

    # the remaining 18 units are billed, because a project cannot be closed
    # over a purchase order that still has a bill to come - and the guard
    # proving that is demonstrated on project two instead
    chosen.action_create_invoice()
    rest = chosen.invoice_ids.filtered(lambda m: m.state == 'draft')[-1:]
    if rest:
        rest.invoice_date = fields.Date.today() - timedelta(days=120)
        rest.action_post()
        p1.invalidate_recordset()
        log(f"the remaining 18 billed; received not invoiced now "
            f"{p1.received_not_invoiced:,.3f}")

    # ----------------------------------------- 5. handover and the snag list
    print("\n--- 5. provisional handover, snags, then the defects period ---")
    ho = env['construction.handover'].with_user(U['pm']).create({
        'contract_id': c1.id, 'handover_type': 'provisional',
        'date': fields.Date.today() - timedelta(days=400),
        'consultant_id': consultant.id,
        'reference': 'DEMO/HO/PROV/001',
        'warranty_months': 12,
        'scope': "الفيلا كاملة مع السور والمظلة.",
        'snag_ids': [
            Command.create({'name': "تعشيش بسيط في وجه كمرة المدخل",
                            'location': "المدخل الرئيسي",
                            'raised_by': 'consultant'}),
            Command.create({'name': "تسرب بسيط في خزان السطح",
                            'location': "السطح", 'raised_by': 'consultant'}),
            Command.create({'name': "اختلاف لون الدهان في الدرج",
                            'location': "بيت الدرج", 'raised_by': 'client'}),
        ],
    })
    ho.with_user(U['pm']).action_inspect()
    log(f"{ho.name}: {ho.snag_count} snags, {ho.open_snag_count} open")
    try:
        ho.with_user(U['pm']).action_accept()
        log("  ERROR: accepted with snags open")
    except Exception as exc:                                # noqa: BLE001
        log(f"  refused while snags are open: {type(exc).__name__}")
    ho.snag_ids[:2].with_user(U['pm']).action_close()
    ho.snag_ids[2].with_user(U['pm']).write({
        'waiver_reason': "المالك قبل اللون الحالي كتابيًا، خطاب DEMO/L/77."})
    ho.snag_ids[2].with_user(U['pm']).action_waive()
    ho.with_user(U['pm']).action_accept()
    ho.invalidate_recordset()
    log(f"  accepted {ho.date}; defects liability until {ho.warranty_end}, "
        f"elapsed: {ho.is_warranty_elapsed}")
    env.cr.commit()

    # -------------------------------------------------- 6. retention, final
    print("\n--- 6. retention released, then the final handover ---")
    # the release pays cash out, so it needs a journal with a default
    # account: a general journal has none and raised a clear error
    journal = env['account.journal'].search(
        [('type', '=', 'bank'), ('default_account_id', '!=', False)], limit=1)
    if not journal:
        journal = env['account.journal'].search(
            [('default_account_id', '!=', False)], limit=1)
    log(f"release journal: {journal.display_name} "
        f"({journal.default_account_id.code})")
    rel = env['construction.retention.release'].with_user(U['accountant']).create({
        'contract_id': c1.id, 'amount': c1.retention_outstanding,
        'date': fields.Date.today() - timedelta(days=30),
        'journal_id': journal.id})
    rel.with_user(U['accountant']).action_post()
    c1.invalidate_recordset()
    log(f"{rel.name}: {rel.amount:,.3f} released; "
        f"retention outstanding now {c1.retention_outstanding:,.3f}")
    final = env['construction.handover'].with_user(U['pm']).create({
        'contract_id': c1.id, 'handover_type': 'final',
        'date': fields.Date.today() - timedelta(days=20),
        'consultant_id': consultant.id,
        'reference': 'DEMO/HO/FINAL/001',
        'scope': "التسليم النهائي بعد انقضاء فترة الضمان."})
    final.with_user(U['pm']).action_inspect()
    final.with_user(U['pm']).action_accept()
    log(f"{final.name} accepted {final.date}")
    env.cr.commit()

    # ------------------------------------------------------- 7. the closure
    print("\n--- 7. closing the books ---")
    closure = env['construction.project.closure'].with_user(U['director']).create({
        'contract_id': c1.id, 'date': fields.Date.today() - timedelta(days=10)})
    blockers = closure._closure_blockers()
    if blockers:
        log("still open before closing:")
        for b in blockers:
            log(f"    - {b}")
    try:
        closure.with_user(U['director']).action_close()
        closure.invalidate_recordset()
        log(f"{closure.name} CLOSED")
    except Exception as exc:                                # noqa: BLE001
        log(f"closure refused: {exc}")
    log(f"  original {closure.original_value:>12,.3f}")
    log(f"  variations {closure.variations_value:>10,.3f}")
    log(f"  final    {closure.final_value:>12,.3f}")
    log(f"  certified{closure.certified_to_date:>12,.3f}")
    log(f"  cost     {closure.actual_cost:>12,.3f}")
    log(f"  margin   {closure.margin:>12,.3f} ({closure.margin_percent:.1f}%)")
    env.cr.commit()

    # --------------------------------------------- 8. project two, parked
    print("\n--- 8. project two, left at the points worth driving ---")
    # the contract's own codes, whatever template it came from
    boq = {b.code: b for b in c2.boq_line_ids}
    excavation = boq.get('SRV-105') or c2.boq_line_ids[0]
    blinding = boq.get('SRV-106') or c2.boq_line_ids[1]
    structure = boq.get('SRV-204') or c2.boq_line_ids[2]
    insp = env['construction.work.inspection'].with_user(U['surveyor']).create({
        'contract_id': c2.id, 'boq_line_id': structure.id,
        'quantity': 150.0, 'is_mandatory': True,
        'batch_reference': 'صبّات 1-4',
        'document_reference': 'DEMO/INSP/REQ/51'})
    draft_cert = env['construction.payment.certificate'].with_user(U['surveyor']).create({
        'contract_id': c2.id, 'date': fields.Date.today(),
        'line_ids': [Command.create({
            'boq_line_id': excavation.id,
            'cumulative_qty': excavation.quantity}),
            Command.create({
                'boq_line_id': blinding.id,
                'cumulative_qty': blinding.quantity * 0.6})],
    })
    vo2 = env['construction.change.order'].with_user(U['pm']).create({
        'contract_id': c2.id, 'origin': 'site',
        'reference': 'DEMO/SI/022',
        'reason': "ظرف موقعي: تربة ضعيفة تحتاج إحلال إضافي بعمق ٥٠ سم.",
        'line_ids': [Command.create({
            'boq_line_id': excavation.id, 'name': "إحلال إضافي",
            'uom_id': excavation.uom_id.id,
            'quantity': 120.0, 'rate': excavation.rate})],
    })
    vo2.with_user(U['pm']).action_submit()
    ho2 = env['construction.handover'].with_user(U['pm']).create({
        'contract_id': c2.id, 'handover_type': 'provisional',
        'reference': 'DEMO/HO/PROV/002',
        'consultant_id': consultant.id, 'warranty_months': 12,
        'snag_ids': [Command.create({
            'name': "لم تُستلم شهادة اختبار الخرسانة",
            'raised_by': 'consultant'})]})
    key2 = str(p2.account_id.id)
    po2 = env['purchase.order'].with_user(U['buyer']).create({
        'partner_id': vendors[0].id,
        'order_line': [Command.create({
            'product_id': steel.id, 'product_qty': 40.0, 'price_unit': 97.5,
            'analytic_distribution': {key2: 100.0}})]})
    po2.with_user(U['buyer']).button_confirm()
    pick2 = po2.picking_ids[:1]
    pick2.action_assign()
    for mv in pick2.move_ids:
        mv.quantity = 25.0
        mv.picked = True
    pick2.with_context(skip_backorder=True,
                       picking_ids_not_to_backorder=[]).button_validate()
    p2.invalidate_recordset()
    log(f"purchase {po2.name}: ordered 40, received 25, billed 0")
    log(f"  ordered not received  {p2.commitment_remaining:>10,.3f}")
    log(f"  received not invoiced {p2.received_not_invoiced:>10,.3f}")
    log(f"inspection {insp.name} awaiting a result (holds 150.000 of B1)")
    log(f"certificate {draft_cert.name} DRAFT, "
        f"gross {draft_cert.gross_amount:,.3f} - submit it yourself")
    log(f"variation {vo2.name} SUBMITTED, {vo2.amount:,.3f} - approve it as "
        f"the director")
    log(f"handover {ho2.name} DRAFT with 1 open snag - try accepting it")
    env.cr.commit()
    print("\nstage 3 committed.")


run(env)
