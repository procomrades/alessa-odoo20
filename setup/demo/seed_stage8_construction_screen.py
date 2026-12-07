"""Stage 8: fill the Construction app's own project screen.

Opening a job in the Construction app showed a form with almost nothing
on it: no stage, nobody named, no address, and three empty tabs. Some of
that the job already answers and the bridge now writes. The rest is
information a contractor holds outside the job - who insures it, which
permits are on file, what was spent on the site itself - and it is
seeded here, marked DEMO, because the demo is read by people who want to
see what those tabs are for.

The bill of quantities tab is deliberately left empty: the job's schedule
of works is the contract's, item by item, and a second schedule kept
beside it is the thing that drifts.
"""
import base64
from datetime import timedelta
from odoo import Command, fields
from odoo.tools.binary import BinaryBytes

DEMO = "DEMO - بيانات عرض، ليست وثيقة حقيقية"


def log(m):
    print(f"  {m}")


def _placeholder(title):
    body = f"{title}\n\n{DEMO}\n"
    return BinaryBytes(base64.b64encode(body.encode('utf-8')))


def run(env):
    U = {k: env['res.users'].search([('login', '=', f'demo.{k}')], limit=1)
         for k in ('estimator', 'pm', 'buyer', 'surveyor', 'accountant',
                   'director')}
    projects = env['project.project'].search([('name', 'like', 'DEMO')])
    if not projects:
        print("no DEMO projects here")
        return

    # ------------------------------------------------- 1. somebody runs it
    moved = 0
    for project in projects:
        if not project.user_id or project.user_id.id in (1, 2):
            project.user_id = U['pm'].id
            moved += 1
    log(f"{moved} project(s) now have a manager rather than OdooBot")

    # ------------------------------------- 2. the work is assigned to people
    # Every card on the board was assigned to the estimator - the person
    # who priced the villa owned all seventy pieces of its site work. The
    # Construction app reads its engineers off whoever the work is
    # assigned to, so its Engineers tab named the estimator and nobody
    # else. A system account says the same as nothing.
    stale = set(env['res.users'].browse([1, 2]).ids) | {
        env.ref('base.user_admin').id, U['estimator'].id}
    assigned = 0
    for task in env['project.task'].search(
            [('project_id', 'in', projects.ids), ('qty_agreed', '>', 0)]):
        if task.user_ids and not set(task.user_ids.ids) <= stale:
            continue
        # the manager runs every card; the surveyor carries what is measured
        who = U['pm'] | (U['surveyor'] if task.qty_executed else U['pm'])
        task.user_ids = [Command.set(who.ids)]
        assigned += 1
    log(f"{assigned} task card(s) assigned to the people who build them")

    # the engineer list was derived before the cards were, so it still
    # holds whoever owned them then
    for con in env['tk.construction.project'].search(
            [('project_id', 'in', projects.ids)]):
        con.engineer_ids = [Command.clear()]

    # ---------------------------------------------------- 3. where the site is
    addresses = {
        'الخيران': ("قطعة 4، شارع 12، قسيمة 37", "الخيران"),
        'الرميثية': ("قطعة 9، شارع عبدالله المبارك، قسيمة 115", "الرميثية"),
        'الفنطاس': ("قطعة 2، شارع 5، قسيمة 48", "الفنطاس"),
    }
    # onto the construction project, not the customer: the three demo
    # villas share one customer, so an address written on the partner
    # would say every site is in the same street
    done = 0
    for project in projects:
        con = env['tk.construction.project'].search(
            [('project_id', '=', project.id)], limit=1)
        if not con or con.city:
            continue
        for key, (street, city) in addresses.items():
            if key in project.name:
                con.write({'street': street, 'city': city,
                           'country_id': env.ref('base.kw').id})
                done += 1
                break
    log(f"{done} site address(es) filled")

    # --------------------------------------------------------- 4. the tabs
    insurer = env['res.partner'].search([('name', '=', "شركة الخليج للتأمين")],
                                        limit=1)
    if not insurer:
        insurer = env['res.partner'].create({
            'name': "شركة الخليج للتأمين", 'is_company': True,
            'country_id': env.ref('base.kw').id})
    risks = {r.name: r for r in env['insurance.risk'].search([])}
    types = {t.name: t for t in env['project.documents.type'].search([])} \
        if 'project.documents.type' in env else {}
    if not types:
        model = env['project.documents']._fields['document_type_id'].comodel_name
        types = {t.name: t for t in env[model].search([])}

    today = fields.Date.today()
    made = {'policy': 0, 'document': 0, 'expense': 0}
    for con in env['tk.construction.project'].search(
            [('project_id', 'in', projects.ids)]):
        name = con.name
        if not con.policy_ids:
            env['project.insurance'].create([{
                'name': f"تأمين جميع أخطار المقاولين - {name[:24]}",
                'policy_no': f"DEMO/CAR/{today.year}/{con.id:04d}",
                'project_id': con.id,
                'vendor_id': insurer.id,
                'issue_date': today - timedelta(days=200),
                'total_charge': 1850.000,
                'risk_ids': [Command.set(
                    [r.id for n, r in risks.items() if n in ('حريق',)])],
            }, {
                'name': f"تأمين إصابات العمل - {name[:24]}",
                'policy_no': f"DEMO/WC/{today.year}/{con.id:04d}",
                'project_id': con.id,
                'vendor_id': insurer.id,
                'issue_date': today - timedelta(days=200),
                'total_charge': 640.000,
                'risk_ids': [Command.set(
                    [r.id for n, r in risks.items() if n in ('إصابة عمل',)])],
            }])
            made['policy'] += 2
        if not con.document_ids and types:
            wanted = ["إجازة بناء", "موافقة البلدية"]
            if con.stage == 'Handover':
                wanted.append("شهادة إتمام")
            for title in wanted:
                document_type = types.get(title)
                if not document_type:
                    continue
                env['project.documents'].create({
                    'project_id': con.id,
                    'document_type_id': document_type.id,
                    'document': _placeholder(f"{title} - {name}"),
                    'file_name': f"DEMO-{document_type.id}-{con.id}.txt",
                })
                made['document'] += 1
        if not con.expense_ids:
            site_costs = [("إيجار سور الموقع وبوابة", 320.000, 1.0),
                          ("وايت ماء للموقع", 45.000, 6.0),
                          ("كهرباء مؤقتة ومولد", 180.000, 2.0)]
            product = env['product.product'].search(
                [('type', '=', 'service')], limit=1)
            env['extra.expense'].create([{
                'project_id': con.id, 'note': note, 'cost': cost, 'qty': qty,
                'date': today - timedelta(days=60),
                'vendor_id': insurer.id if False else False,
                'product_id': product.id if product else False,
            } for note, cost, qty in site_costs])
            made['expense'] += 3
    log(f"seeded {made['policy']} policies, {made['document']} documents, "
        f"{made['expense']} site expenses")

    # ------------------------------------- 5. let the bridge fill the rest
    filled = 0
    for order in env['sale.order'].search([('state', '=', 'sale')]):
        project = order.project_id or order.order_line.mapped('project_id')[:1]
        if not project:
            continue
        con = env['tk.construction.project'].search(
            [('project_id', '=', project.id)], limit=1)
        if not con:
            continue
        order.sudo()._construction_fill(con, project)
        filled += 1
    env.cr.commit()

    print()
    for con in env['tk.construction.project'].search([]):
        con.invalidate_recordset()
        print(f"  {con.name[:28]:30} {con.stage:13} "
              f"mgr={','.join(con.manager_ids.mapped('name'))[:18]:20} "
              f"eng={len(con.engineer_ids)} pol={len(con.policy_ids)} "
              f"doc={len(con.document_ids)} exp={len(con.expense_ids)} "
              f"city={con.city or '-'}")
    print("\nstage 8 committed.")


run(env)
