"""Seed material requests covering every state the demo needs. Idempotent."""
from datetime import timedelta
from odoo import Command

company = env.company
today = env.cr.now().date()
project = (env['project.project'].search([('name', 'like', 'فيلا سكنية')], limit=1)
           or env['project.project'].search([], order='id', limit=1))
MR = env['material.request']

vendor = env['res.partner'].search([('supplier_rank', '>', 0)], limit=1)
if not vendor:
    vendor = env['res.partner'].create({'name': 'مؤسسة السالمية للتجارة العامة', 'supplier_rank': 1})

prods = env['product.product'].search(
    [('is_storable', '=', True), ('default_code', '!=', False)], limit=2)
if len(prods) < 2:
    raise SystemExit("need two storable products in this database")

site_loc = env['stock.location'].search(
    [('name', '=', 'مخزن الموقع — تجريبي')], limit=1)
if not site_loc:
    wh = env['stock.warehouse'].search([('company_id', '=', company.id)], limit=1)
    site_loc = env['stock.location'].create({
        'name': 'مخزن الموقع — تجريبي', 'location_id': wh.lot_stock_id.id,
        'usage': 'internal'})


def make(title, urgency, days_required, lines, state=None):
    existing = MR.search([('site_name', '=', title)], limit=1)
    if existing:
        return existing
    req = MR.create({
        'project_id': project.id, 'site_name': title, 'phase': 'التنفيذ',
        'urgency': urgency,
        'location_dest_id': site_loc.id,
        'date_request': today - timedelta(days=12),
        'date_required': today + timedelta(days=days_required),
        'line_ids': [Command.create({'product_id': p.id, 'product_qty': q})
                     for p, q in lines],
    })
    req.action_submit()
    if state in ('manager', 'procurement', 'approved'):
        req.action_approve_engineer()
    if state in ('procurement', 'approved'):
        req.action_approve_manager()
    if state == 'approved':
        req.action_approve_procurement()
    return req


waiting = make('الدور الأرضي — بلوك A', 'normal', 10, [(prods[0], 30)], 'manager')
urgent = make('الدور الأول — بلوك B', 'critical', 3, [(prods[0], 15), (prods[1], 40)],
              'procurement')
ordered = make('السور الخارجي', 'urgent', 7, [(prods[1], 60)], 'approved')
late = make('غرفة الكهرباء', 'normal', -5, [(prods[0], 10)], 'approved')

# one request turned into a purchase order, one deliberately left unordered
if ordered.fulfilment_status == 'pending':
    w = env['material.request.rfq'].with_context(
        default_request_id=ordered.id).create({'partner_id': vendor.id})
    w.action_create()

env.cr.commit()
for r in MR.search([]):
    r.invalidate_recordset()

print()
print(f"{'request':<14}{'site':<24}{'urgency':<10}{'state':<14}{'fulfilment':<14}{'late':<6}")
print("-" * 84)
for r in MR.search([], order='id'):
    print(f"{r.name:<14}{(r.site_name or '')[:22]:<24}{r.urgency:<10}"
          f"{r.state:<14}{r.fulfilment_status:<14}{'YES' if r.is_late else '':<6}")
print("-" * 84)
po = ordered.purchase_order_ids
print(f"purchase orders from {ordered.name}: "
      f"{', '.join(po.mapped('name')) or 'none'}")
if po:
    print(f"  destination location: "
          f"{env['stock.location'].browse(po[0]._get_destination_location()).complete_name}")
    for l in ordered.line_ids:
        print(f"  {l.product_id.display_name[:30]:<32} requested {l.product_qty:>6.1f} "
              f"ordered {l.qty_ordered:>6.1f} received {l.qty_received:>6.1f}")
