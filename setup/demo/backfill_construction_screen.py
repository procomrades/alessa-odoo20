"""Fill the Construction app's own project screen on jobs already confirmed.

The bridge fills it when a quotation is confirmed, so a job confirmed
before it learned how sits with an empty screen: no stage, no department,
nobody named, no address. This walks the confirmed orders and asks the
bridge to fill each one, exactly as confirming would.

An engineer is an employee in this app, not a user, so demo role users
without an employee record are given one first - otherwise the Engineers
tab stays empty on a job that plainly has engineers.
"""
Employee = env['hr.employee']
made = 0
for user in env['res.users'].search([('login', 'like', 'demo.%')]):
    if Employee.search_count([('user_id', '=', user.id)]):
        continue
    Employee.create({
        'name': user.name, 'user_id': user.id,
        'company_id': user.company_id.id})
    made += 1
print(f"  {made} employee record(s) created for demo users")

filled = 0
for order in env['sale.order'].search([('state', '=', 'sale')]):
    project = order.project_id or order.order_line.mapped('project_id')[:1]
    if not project:
        continue
    con = env['tk.construction.project'].search(
        [('project_id', '=', project.id)], limit=1)
    if not con:
        continue
    values = order.sudo()._construction_fill(con, project)
    filled += 1
    print(f"  {con.name[:34]:36} stage={con.stage:13} dept={con.department_id.name or '-':14} "
          f"mgr={len(con.manager_ids)} eng={len(con.engineer_ids)} "
          f"city={con.city or '-'}")
print(f"  {filled} construction project screen(s) filled")
env.cr.commit()
