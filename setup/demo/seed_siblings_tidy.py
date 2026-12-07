"""Put the drawing register beside the work, and clear an empty job."""
live = env['project.project'].search([], order='id desc').filtered(
    lambda p: env['project.task'].search_count(
        [('project_id', '=', p.id), ('qty_agreed', '>', 0)]))[:1]
if not live:
    raise SystemExit("no job with a board")
drawings = env['construction.drawing'].search([('project_id', '!=', live.id)])
if drawings:
    drawings.write({'project_id': live.id})
print(f"  {len(drawings)} drawings moved onto {live.name}")

for p in env['project.project'].search([('id', '!=', live.id)]):
    if env['project.task'].search_count([('project_id', '=', p.id)]):
        continue
    if env['construction.contract'].search_count([('project_id', '=', p.id)]):
        print(f"  kept {p.name}: it holds a contract with posted certificates")
        continue
    if env['construction.drawing'].search_count([('project_id', '=', p.id)]):
        continue
    p.active = False
    print(f"  archived {p.name}: nothing on it, and superseded")
env.cr.commit()
print("committed.")
