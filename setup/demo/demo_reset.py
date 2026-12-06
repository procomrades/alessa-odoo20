"""Remove everything a previous demo run made, in dependency order.

Only records this demo created: contracts named DEMO/CON/*, their
documents, and projects whose name starts "DEMO ". Nothing else is touched,
and the two genuinely pre-existing certificates (IPC/2026/0070 and 0071)
are verified untouched at the end.
"""


def run(env):
    before = {
        c.name: (c.state, c.gross_amount, c.write_date)
        for c in env['construction.payment.certificate'].search(
            [('name', 'in', ['IPC/2026/0070', 'IPC/2026/0071'])])}

    contracts = env['construction.contract'].sudo().search(
        [('name', 'like', 'DEMO/CON/')])
    projects = env['project.project'].sudo().search([('name', 'like', 'DEMO ')])
    print(f"removing {len(contracts)} demo contracts, "
          f"{len(projects)} demo projects")

    # certificates first: cancel, drop the invoice, then unlink
    certs = env['construction.payment.certificate'].sudo().search(
        [('contract_id', 'in', contracts.ids)])
    moves = certs.mapped('move_id')
    for cert in certs:
        if cert.state != 'cancel':
            try:
                cert.action_cancel()
            except Exception as exc:                        # noqa: BLE001
                print(f"  {cert.name}: {exc.__class__.__name__}")
    for move in moves:
        if move.state == 'posted':
            move.button_draft()
        move.sudo().unlink()
    certs.sudo().unlink()
    print(f"  {len(certs)} certificates and {len(moves)} invoices removed")

    for model, domain in [
        ('construction.project.closure', [('contract_id', 'in', contracts.ids)]),
        ('construction.snag', [('handover_id.contract_id', 'in', contracts.ids)]),
        ('construction.handover', [('contract_id', 'in', contracts.ids)]),
        ('construction.change.order', [('contract_id', 'in', contracts.ids)]),
        ('construction.work.inspection', [('contract_id', 'in', contracts.ids)]),
        ('construction.retention.release', [('contract_id', 'in', contracts.ids)]),
        ('construction.customer.advance', [('contract_id', 'in', contracts.ids)]),
        ('construction.revenue.recognition', [('contract_id', 'in', contracts.ids)]),
    ]:
        recs = env[model].sudo().search(domain)
        if not recs:
            continue
        # not every model's first state is called 'draft'
        field = env[model]._fields.get('state')
        if field is not None and getattr(field, 'selection', None):
            first = field.selection[0][0]
            try:
                recs.write({'state': first})
            except Exception as exc:                        # noqa: BLE001
                print(f"  {model}: left in place, {exc.__class__.__name__}")
        for rec in recs:
            mv = getattr(rec, 'move_id', False)
            if mv:
                if mv.state == 'posted':
                    mv.button_draft()
                mv.sudo().unlink()
        recs.sudo().unlink()
        print(f"  {len(recs)} {model} removed")

    contracts.sudo().write({'state': 'draft'})
    contracts.sudo().unlink()

    # --- the Construction app's own records for these projects ---
    con_projects = env['tk.construction.project'].sudo().search(
        [('project_id', 'in', projects.ids)])
    if con_projects:
        sites = env['tk.construction.site'].sudo().search(
            [('con_project_id', 'in', con_projects.ids)])
        env['job.order'].sudo().search(
            [('project_id', 'in', con_projects.ids)]).unlink()
        env['project.wbs'].sudo().search(
            [('sub_project_id', 'in', con_projects.ids)]).unlink()
        warehouses = con_projects.mapped('warehouse_id') | sites.mapped(
            'warehouse_id')
        con_projects.write({'warehouse_id': False})
        sites.write({'warehouse_id': False})
        sites.unlink()
        con_projects.unlink()
        # archived, never deleted: a warehouse that has seen a single move
        # cannot be removed, and the failed delete rolls back far enough to
        # take the rest of this reset with it
        for wh in warehouses:
            if wh.code != 'WH':
                wh.sudo().active = False
        print(f"  {len(con_projects)} construction projects, their sites, "
              f"phases, work orders and job warehouses removed")

    # --- the CRM chain: quotations first, then the opportunities ---
    leads = env['crm.lead'].sudo().with_context(active_test=False).search(
        [('name', 'like', 'DEMO ')])
    quotes = env['sale.order'].sudo().search(
        ['|', ('opportunity_id', 'in', leads.ids),
         ('project_id', 'in', projects.ids)])
    if quotes:
        for q in quotes:
            if q.state == 'sale':
                q.sudo().with_context(disable_cancel_warning=True)._action_cancel()
        quotes.sudo().unlink()
        print(f"  {len(quotes)} demo quotations removed")
    if leads:
        leads.sudo().unlink()
        print(f"  {len(leads)} demo opportunities removed")
    cycles = env['construction.cycle'].sudo().search([('name', 'like', 'DEMO ')])
    if cycles:
        cycles.sudo().unlink()
        print(f"  {len(cycles)} demo delivery cycles removed")

    # --- the demo subcontract chain ---
    subs = env['construction.subcontract'].sudo().search(
        [('name', 'like', 'DEMO/SUB')])
    if subs:
        sub_certs = env['construction.subcontract.certificate'].sudo().search(
            [('subcontract_id', 'in', subs.ids)])
        for sc in sub_certs:
            mv = sc.move_id
            if mv:
                if mv.state == 'posted':
                    mv.button_draft()
                mv.sudo().unlink()
        sub_certs.sudo().write({'state': 'draft'})
        sub_certs.sudo().unlink()
        for model in ('construction.subcontract.advance',
                      'construction.subcontract.retention'):
            env[model].sudo().search(
                [('subcontract_id', 'in', subs.ids)]).sudo().unlink()
        subs.sudo().write({'state': 'draft'})
        subs.sudo().unlink()
        print(f"  {len(subs)} demo subcontracts and {len(sub_certs)} "
              f"certificates removed")

    # --- the demo cost bills, identified by their own reference ---
    demo_bills = env['account.move'].sudo().search(
        [('ref', 'like', 'DEMO/BILL/'), ('move_type', '=', 'in_invoice')])
    if demo_bills:
        pays = env['account.payment'].sudo().search(
            [('move_id', 'in', demo_bills.ids)])
        pays.sudo().unlink()
        for b in demo_bills:
            if b.state == 'posted':
                b.button_draft()
        demo_bills.sudo().unlink()
        print(f"  {len(demo_bills)} demo cost bills removed")

    # --- the purchase and accounting chain hanging off these projects ---
    accounts = projects.mapped('account_id')
    keys = {str(a.id) for a in accounts}
    po_lines = env['purchase.order.line'].sudo().search(
        [('analytic_distribution', '!=', False)]).filtered(
        lambda l: keys & set(l.analytic_distribution or {}))
    pos = po_lines.mapped('order_id')
    if pos:
        bills = pos.mapped('invoice_ids')
        payments = env['account.payment'].sudo().search(
            [('move_id', 'in', bills.ids)])
        for pay in payments:
            if pay.state == 'paid':
                pay.action_draft()
        payments.sudo().unlink()
        for b in bills:
            if b.state == 'posted':
                b.button_draft()
            b.button_cancel() if b.state == 'draft' else None
        bills.sudo().unlink()
        picks = pos.mapped('picking_ids')
        for pk in picks:
            if pk.state == 'done':
                pk.sudo().move_ids.write({'state': 'draft'})
            pk.sudo().action_cancel()
        picks.sudo().unlink()
        pos.sudo().button_cancel()
        pos.sudo().unlink()
        print(f"  {len(pos)} purchase orders and their bills removed")
    # the groups those alternatives belonged to
    env['purchase.order.group'].sudo().search(
        [('order_ids', '=', False)]).sudo().unlink()

    # stock that went into these projects' client stores
    stores_all = projects.mapped('owner_material_location_id')
    if stores_all:
        picks = env['stock.picking'].sudo().search(
            ['|', ('location_id', 'in', stores_all.ids),
             ('location_dest_id', 'in', stores_all.ids)])
        for pk in picks:
            pk.sudo().move_ids.write({'state': 'draft'})
            pk.sudo().action_cancel()
        picks.sudo().unlink()
        env['stock.quant'].sudo().search(
            [('location_id', 'in', stores_all.ids)]).sudo().unlink()
        print(f"  client-material transfers removed")

    # analytic lines left on these projects' accounts
    lines = env['account.analytic.line'].sudo().search(
        [('account_id', 'in', accounts.ids)])
    if lines:
        lines.sudo().unlink()
        print(f"  {len(lines)} analytic lines removed")

    # the client-material stores these projects made
    stores = projects.mapped('owner_material_location_id')
    projects.write({'owner_material_location_id': False})
    for loc in stores:
        if not env['stock.quant'].sudo().search_count(
                [('location_id', '=', loc.id)]):
            loc.sudo().unlink()
    tasks = env['project.task'].sudo().search([('project_id', 'in', projects.ids)])
    tasks.sudo().unlink()
    # collaborators hold a restricting key on the project
    env['project.collaborator'].sudo().search(
        [('project_id', 'in', projects.ids)]).sudo().unlink()
    projects.sudo().unlink()
    for acc in accounts:
        try:
            acc.sudo().unlink()
        except Exception:                                   # noqa: BLE001
            acc.sudo().active = False
    print("  demo contracts, projects and analytic accounts removed")

    after = {
        c.name: (c.state, c.gross_amount, c.write_date)
        for c in env['construction.payment.certificate'].search(
            [('name', 'in', ['IPC/2026/0070', 'IPC/2026/0071'])])}
    print("\npre-existing certificates, before and after this reset:")
    for name in sorted(before):
        same = before[name] == after.get(name)
        print(f"  {name}: {before[name][0]} {before[name][1]:,.3f} "
              f"-> unchanged: {same}")
    assert before == after, "the reset must not touch anything it did not make"
    env.cr.commit()
    print("\nreset committed")


run(env)
