"""Seed a subcontract with two monthly certificates. Idempotent."""
from datetime import timedelta
from odoo import Command

company = env.company
today = env.cr.now().date()
A = env['account.account']
acc = lambda c: A.search([('code', '=', c)], limit=1)

company.write({
    'subcontract_cost_account_id': acc('510207').id,
    'subcontract_retention_account_id': acc('210203').id,
    'subcontract_advance_account_id': acc('110502').id,
    'subcontract_materials_account_id': acc('110402').id,
})

project = (env['project.project'].search([('name', 'like', 'مجمع فلل')], limit=1)
           or env['project.project'].search([('name', 'like', 'فيلا سكنية')], limit=1)
           or env['project.project'].search([], order='id', limit=1))
partner = env['res.partner'].search([('name', '=', 'مؤسسة الديرة للمقاولات العامة')], limit=1)
if not partner:
    partner = env['res.partner'].create(
        {'name': 'مؤسسة الديرة للمقاولات العامة', 'supplier_rank': 1})
partner.with_company(company).property_account_payable_id = acc('210102')
bank = env['account.journal'].search([('code', '=', 'BNK1')], limit=1)

S = env['construction.subcontract']
sub = S.search([('partner_id', '=', partner.id)], limit=1)
if not sub:
    sub = S.create({
        'title': 'أعمال البلوك واللياسة',
        'project_id': project.id,
        'partner_id': partner.id,
        'retention_percent': 10.0,
        'advance_percent': 10.0,
        'date_start': today - timedelta(days=60),
        'boq_line_ids': [
            Command.create({'code': 'B1', 'name': 'بلوك 20 سم',
                            'quantity': 1000.0, 'rate': 8.0}),
            Command.create({'code': 'B2', 'name': 'لياسة داخلية',
                            'quantity': 2000.0, 'rate': 3.0}),
            Command.create({'code': 'B3', 'name': 'لياسة خارجية',
                            'quantity': 800.0, 'rate': 4.5}),
        ],
    })
    sub.action_open()
    env['construction.subcontract.advance'].create({
        'subcontract_id': sub.id, 'amount': 1760.0, 'journal_id': bank.id,
    }).action_post()

boq = {l.code: l for l in sub.boq_line_ids}
C = env['construction.subcontract.certificate']


def certify(measures, materials, day_offset, post=True):
    cert = C.create({
        'subcontract_id': sub.id,
        'date': today + timedelta(days=day_offset),
        'period_start': today + timedelta(days=day_offset - 30),
        'period_end': today + timedelta(days=day_offset),
        'materials_on_site': materials,
        'line_ids': [Command.create({'boq_line_id': boq[c].id, 'cumulative_qty': q})
                     for c, q in measures],
    })
    cert.action_submit()
    cert.action_approve_qs()
    cert.action_approve_pm()
    cert.action_approve_finance()
    if post:
        cert.action_post()
    return cert


if not sub.certificate_ids:
    certify([('B1', 600.0)], 900.0, -30)              # month 1
    certify([('B1', 1000.0), ('B2', 700.0)], 0.0, 0)  # month 2
    certify([('B2', 1400.0), ('B3', 300.0)], 0.0, 28, post=False)  # awaiting

env.cr.commit()
sub.invalidate_recordset()

print()
print(f"subcontract {sub.name} — {sub.title}")
print(f"  value {sub.contract_value:,.2f} | certified {sub.certified_to_date:,.2f} "
      f"| to complete {sub.balance_to_complete:,.2f}")
print(f"  retention held {sub.retention_held:,.2f} outstanding {sub.retention_outstanding:,.2f}")
print(f"  advance paid {sub.advance_paid:,.2f} recovered {sub.advance_recovered:,.2f} "
      f"outstanding {sub.advance_outstanding:,.2f}")
print()
print(f"{'certificate':<16}{'work':>11}{'materials':>11}{'gross':>11}"
      f"{'retention':>11}{'advance':>10}{'net':>11}  state")
print("-" * 92)
for c in sub.certificate_ids.sorted('date'):
    print(f"{c.name:<16}{c.work_amount:>11,.2f}{c.materials_on_site:>11,.2f}"
          f"{c.gross_amount:>11,.2f}{c.retention_amount:>11,.2f}"
          f"{c.advance_recovery:>10,.2f}{c.net_payable:>11,.2f}  {c.state}")
print("-" * 92)
AML = env['account.move.line']
for code in ('510207', '110402', '210203', '110502', '210102'):
    a = acc(code)
    ls = AML.search([('account_id', '=', a.id), ('parent_state', '=', 'posted')])
    bal = sum(ls.mapped('debit')) - sum(ls.mapped('credit'))
    print(f"  {code} {a.name[:40]:<42}{bal:>12,.2f}")
