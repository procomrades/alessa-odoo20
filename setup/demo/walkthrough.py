"""Drive one new job end to end, as the people who would drive it.

Not with the superuser: every step runs as the role whose job it is, so
what surfaces is what a real user meets. Each step records PASS, or
FRICTION (it worked but needed something a user would not have known), or
FAIL. Rolled back at the end: this is a survey, not a seed.
"""

from datetime import timedelta
from odoo import Command, fields

LOG = []


def step(kind, title, detail=""):
    LOG.append((kind, title, detail))
    mark = {"PASS": "  ok  ", "FRICTION": " !!   ", "FAIL": " XX   "}[kind]
    print(f"{mark}{title}")
    if detail:
        print(f"        {detail}")


def run(env):
    U = {k: env['res.users'].search([('login', '=', f'demo.{k}')], limit=1)
         for k in ('estimator', 'pm', 'buyer', 'surveyor', 'accountant',
                   'director')}
    client = env['res.partner'].search(
        [('name', 'like', 'الخيران العقارية')], limit=1)
    print("=" * 100)
    print("WALKTHROUGH - one new villa, driven by the roles that own each step")
    print("=" * 100)

    # ---------------------------------------------------------- 1. the lead
    try:
        lead = env['crm.lead'].with_user(U['estimator']).create({
            'name': "WALK فيلا الصباحية", 'type': 'opportunity',
            'partner_id': client.id, 'expected_revenue': 400000.0})
        if lead.cycle_id:
            step("PASS", "1. Opportunity created, cycle prefilled",
                 lead.cycle_id.name)
        else:
            step("FRICTION", "1. Opportunity created but no cycle",
                 "nothing is marked default")
    except Exception as exc:
        step("FAIL", "1. Opportunity", f"{type(exc).__name__}: {exc}")
        return

    # ------------------------------------------------------ 2. the chooser
    try:
        action = lead.with_user(U['estimator']).action_new_quotation()
        wiz = env['construction.cycle.chooser'].with_user(
            U['estimator']).with_context(**action['context']).create({})
        act2 = wiz.with_user(U['estimator']).action_create_quotation()
        step("PASS", "2. Chooser opened and answered",
             f"{wiz.cycle_id.name} | {wiz.item_count} items | "
             f"{wiz.amount_preview:,.3f}")
    except Exception as exc:
        step("FAIL", "2. Chooser", f"{type(exc).__name__}: {exc}")
        return

    # ------------------------------------------------ 3. the quotation
    try:
        order = env['sale.order'].with_user(U['estimator']).with_context(
            **act2['context']).create({'partner_id': client.id})
        order._onchange_sale_order_template_id()
        for line in order.order_line:
            if not line.display_type and line.product_id.default_code:
                line.boq_code = line.product_id.default_code
        order.invalidate_recordset()
        if order.order_line:
            step("PASS", "3. Quotation opened on the schedule",
                 f"{order.name}: {len(order.order_line)} lines, "
                 f"{order.amount_untaxed:,.3f}")
        else:
            step("FAIL", "3. Quotation is empty", "the template did not load")
    except Exception as exc:
        step("FAIL", "3. Quotation", f"{type(exc).__name__}: {exc}")
        return

    # --------------------------------------------- 4. the payment schedule
    try:
        before = order.amount_untaxed
        lines_before = len(order.order_line)
        order.with_user(U['estimator']).action_build_payment_schedule()
        order.invalidate_recordset()
        if len(order.order_line) == lines_before \
                and abs(order.amount_untaxed - before) < 0.001:
            staged = len(order.order_line.filtered('cycle_stage_id'))
            step("PASS", "4. Payment schedule set on the items",
                 f"{staged} items carry a stage, total unchanged")
        else:
            step("FAIL", "4. Payment schedule changed the quotation",
                 f"{lines_before}->{len(order.order_line)} lines, "
                 f"{before:,.3f}->{order.amount_untaxed:,.3f}")
    except Exception as exc:
        step("FAIL", "4. Payment schedule", f"{type(exc).__name__}: {exc}")

    # ------------------------------------------------- 5. internal approval
    try:
        order.with_user(U['director']).action_internal_approval()
        step("PASS", "5. Price approved internally",
             order.internal_approval_uid.name)
    except Exception as exc:
        step("FAIL", "5. Internal approval", f"{type(exc).__name__}: {exc}")

    # -------------------------------------------------- 6. a revision
    try:
        rev = env['sale.order'].browse(
            order.with_user(U['estimator']).action_new_revision()['res_id'])
        rev.with_user(U['estimator']).revision_reason = "تخفيض بطلب المالك"
        line = rev.order_line.filtered(lambda l: l.boq_code == 'SRV-507')
        if line:
            line.price_unit = 4.0
        rev.with_user(U['director']).action_internal_approval()
        step("PASS", "6. Revision raised and re-approved",
             f"{rev.name} at {rev.amount_untaxed:,.3f}, "
             f"{order.name} frozen at {order.amount_untaxed:,.3f}")
        order = rev
    except Exception as exc:
        step("FAIL", "6. Revision", f"{type(exc).__name__}: {exc}")

    # ------------------------------------------------- 7. the acceptance
    try:
        order.with_user(U['estimator']).write({
            'acceptance_mode': 'document',
            'acceptance_reference': 'WALK/LOA/01'})
        order.with_user(U['estimator']).action_record_acceptance()
        step("PASS", "7. Customer acceptance recorded",
             f"{order.acceptance_reference} by {order.acceptance_uid.name}")
    except Exception as exc:
        step("FAIL", "7. Acceptance", f"{type(exc).__name__}: {exc}")

    # ------------------------------------------------- 8. confirmation
    try:
        order.with_user(U['estimator']).action_confirm()
        order.invalidate_recordset()
        project = order.project_id
        contract = order.construction_contract_id
        tasks = env['project.task'].search([('project_id', '=', project.id)])
        cp = env['tk.construction.project'].sudo().search(
            [('project_id', '=', project.id)], limit=1)
        step("PASS", "8. Confirmed: plan, contract and app records written",
             f"project {project.name[:28]} | {len(tasks)} tasks | "
             f"{contract.name} {contract.contract_value:,.3f} | "
             f"warehouse {cp.warehouse_id.code}")
    except Exception as exc:
        step("FAIL", "8. Confirmation", f"{type(exc).__name__}: {exc}")
        return

    # ---------------------------------------------------- 9. the job screen
    try:
        project.invalidate_recordset()
        waiting = project._desk_waiting()
        step("PASS", "9. Job screen reads the new job",
             f"{len(waiting)} waiting: " + (waiting[0][:70] if waiting else "-"))
    except Exception as exc:
        step("FAIL", "9. Job screen", f"{type(exc).__name__}: {exc}")

    # -------------------------------------------------- 10. the drawings
    try:
        stage = order.cycle_id.stage_ids[0]
        disc = env['construction.drawing.discipline'].sudo().search([], limit=1)
        drawing = env['construction.drawing'].with_user(U['pm']).create({
            'code': 'WALK-STR-101', 'name': "مخطط الأساسات",
            'project_id': project.id, 'discipline_id': disc.id,
            'drawing_type': 'ifc', 'cycle_stage_id': stage.id,
            'is_mandatory': True,
            'planned_submission_date': fields.Date.today()})
        env['construction.drawing.revision'].with_user(U['pm']).create({
            'drawing_id': drawing.id, 'name': 'R0',
            'submitted_date': fields.Date.today(), 'state': 'submitted'})
        drawing.invalidate_recordset()
        step("PASS", "10. Drawing raised and submitted",
             f"{drawing.code} state={drawing.state} "
             f"released={drawing.is_released}")
    except Exception as exc:
        step("FAIL", "10. Drawings", f"{type(exc).__name__}: {exc}")

    # --------------------------------- 11. the gate refuses unreleased work
    try:
        held = env['project.task'].search([
            ('project_id', '=', project.id),
            ('cycle_stage_id', '=', stage.id),
            ('parent_id', '!=', False)])[:1]
        held.check_ids.write({'is_done': True})
        try:
            held.with_user(U['pm']).write({'state': '1_done'})
            step("FAIL", "11. Drawing gate let unreleased work close",
                 held.name[:50])
        except Exception:
            step("PASS", "11. Drawing gate refused unreleased work",
                 held.name[:50])
    except Exception as exc:
        step("FAIL", "11. Drawing gate", f"{type(exc).__name__}: {exc}")

    # ------------------------------------------- 12. approve and build it
    try:
        # the cycle raises what a job of this kind must produce, so there
        # are more than the one raised by hand: all of the stage's
        # mandatory drawings have to come back before its work is released
        required = env['construction.drawing'].search([
            ('project_id', '=', project.id),
            ('cycle_stage_id', '=', stage.id),
            ('is_mandatory', '=', True)])
        for sheet in required:
            if not sheet.revision_ids:
                env['construction.drawing.revision'].with_user(U['pm']).create({
                    'drawing_id': sheet.id, 'name': 'R0',
                    'submitted_date': fields.Date.today(),
                    'state': 'submitted'})
            sheet.revision_ids[0].with_user(U['pm']).write({
                'state': 'approved', 'returned_date': fields.Date.today()})
        required.invalidate_recordset()
        drawing.revision_ids[0].with_user(U['pm']).write({
            'state': 'approved', 'returned_date': fields.Date.today()})
        drawing.invalidate_recordset()
        held.invalidate_recordset()
        held.with_user(U['pm']).write({'state': '1_done'})
        step("PASS", "12. Approved drawings released the work",
             f"{len(required)} mandatory sheets approved, task closed")
    except Exception as exc:
        step("FAIL", "12. Release after approval",
             f"{type(exc).__name__}: {exc}")

    # ------------------------------------------------- 13. measure the work
    try:
        items = env['project.task'].search([
            ('project_id', '=', project.id), ('qty_agreed', '>', 0)])
        for task in items[:6]:
            task.with_user(U['surveyor']).qty_executed = task.qty_agreed
        step("PASS", "13. Site recorded what is built",
             f"{len(items[:6])} items measured on the board")
    except Exception as exc:
        step("FAIL", "13. Measuring on the board",
             f"{type(exc).__name__}: {exc}")

    # ---------------------------------------- 13b. the bulk measure screen
    try:
        act = project.action_desk_measure()
        rows = env['project.task'].search(act['domain'])
        step("PASS", "13b. One screen to measure the whole job",
             f"{len(rows)} items on it, editable in one pass")
    except Exception as exc:
        step("FAIL", "13b. Measure screen", f"{type(exc).__name__}: {exc}")

    # -------------------------------------- 14. the certificate from board
    try:
        cert = env['construction.payment.certificate'].with_user(
            U['surveyor']).create({'contract_id': contract.id})
        cert.with_user(U['surveyor']).action_measure_from_board()
        cert.invalidate_recordset()
        step("PASS", "14. Certificate measured from the board",
             f"{len(cert.line_ids)} items, gross "
             f"{cert.gross_amount:,.3f}")
    except Exception as exc:
        step("FAIL", "14. Measure from the board",
             f"{type(exc).__name__}: {exc}")
        cert = None

    # ----------------------------------------------- 15. submit/approve/post
    if cert:
        try:
            cert.with_user(U['surveyor']).action_submit()
            cert.with_user(U['accountant']).action_approve()
            cert.with_user(U['accountant']).action_post()
            cert.invalidate_recordset()
            step("PASS", "15. Certificate posted and invoiced",
                 f"{cert.name} net {cert.net_payable:,.3f} -> "
                 f"{cert.move_id.name}")
        except Exception as exc:
            step("FAIL", "15. Certificate workflow",
                 f"{type(exc).__name__}: {exc}")

    # --------------------------------------------------- 16. a variation
    try:
        boq = contract.boq_line_ids[:1]
        vo = env['construction.change.order'].with_user(U['pm']).create({
            'contract_id': contract.id, 'origin': 'client',
            'reason': "إضافة بطلب المالك",
            'line_ids': [Command.create({
                'boq_line_id': boq.id, 'name': "إضافة",
                'uom_id': boq.uom_id.id, 'quantity': 5.0,
                'rate': boq.rate})]})
        vo.with_user(U['pm']).action_submit()
        before = contract.contract_value
        vo.with_user(U['director']).action_approve()
        contract.invalidate_recordset()
        step("PASS", "16. Variation approved and moved the contract",
             f"{before:,.3f} -> {contract.contract_value:,.3f}")
    except Exception as exc:
        step("FAIL", "16. Variation", f"{type(exc).__name__}: {exc}")

    # ------------------------------------------------ 17. handover + snags
    try:
        ho = env['construction.handover'].with_user(U['pm']).create({
            'contract_id': contract.id, 'handover_type': 'provisional',
            'date': fields.Date.today() - timedelta(days=400),
            'warranty_months': 12, 'reference': 'WALK/HO/1',
            'snag_ids': [Command.create({'name': "ملاحظة اختبار"})]})
        ho.with_user(U['pm']).action_inspect()
        try:
            ho.with_user(U['pm']).action_accept()
            step("FAIL", "17. Handover accepted with a snag open", ho.name)
        except Exception:
            ho.snag_ids.with_user(U['pm']).action_close()
            ho.with_user(U['pm']).action_accept()
            ho.invalidate_recordset()
            step("PASS", "17. Handover refused, then accepted once closed",
                 f"{ho.name}, warranty to {ho.warranty_end}")
    except Exception as exc:
        step("FAIL", "17. Handover", f"{type(exc).__name__}: {exc}")

    # -------------------------------------------------- 18. the closure
    try:
        closure = env['construction.project.closure'].with_user(
            U['director']).create({'contract_id': contract.id})
        blockers = closure._closure_blockers()
        step("PASS", "18. Closure names what is still open",
             f"{len(blockers)}: " + ("; ".join(blockers)[:90] if blockers
                                     else "nothing"))
    except Exception as exc:
        step("FAIL", "18. Closure", f"{type(exc).__name__}: {exc}")

    # ----------------------------------------------------------- summary
    print("\n" + "=" * 100)
    counts = {}
    for kind, _t, _d in LOG:
        counts[kind] = counts.get(kind, 0) + 1
    print("RESULT: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    for kind, title, detail in LOG:
        if kind != "PASS":
            print(f"  {kind}: {title} — {detail[:110]}")
    env.cr.rollback()
    print("\n*** rolled back: nothing was left behind ***")


run(env)
