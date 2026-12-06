"""Deepen the aluminium and kitchens demos within their own scope. Idempotent.

Neither proposal includes tk_construction_management, so this adds nothing new
to either system: it fills out the modules each company already has, so every
screen a client clicks holds something to look at.

  both       a revision on every drawing that still has none, and a second
             transmittal issued for construction
  aluminium  a second payment certificate on the open contract, so the
             contract shows progression rather than a single entry

Run:  odoo shell -d alessa_aluminium < 18_scope_depth.py
      odoo shell -d alessa_kitchens  < 18_scope_depth.py
"""
from datetime import timedelta

from odoo import Command

company = env.company
today = env.cr.now().date()

D = env['construction.drawing']
R = env['construction.drawing.revision']
T = env['construction.transmittal']

consultant = env['res.partner'].search([('name', 'like', 'استشاري')], limit=1)
if not consultant:
    consultant = env['res.partner'].create({'name': 'مكتب الفيحاء للاستشارات الهندسية'})

project = env['project.project'].search(
    [('is_fsm', '=', False), ('name', 'not like', 'Internal')], limit=1)


def attach(name):
    return env['ir.attachment'].create(
        {'name': name, 'raw': b'%PDF-1.4 demo drawing'})


# ------------------------------------------------- a revision on every drawing
# a drawing with no revision has nothing to review, approve or transmit, which
# is the whole point of the register
OUTCOMES = [
    ('approve', None), ('approve_with_comments', 'يراجع تفصيل التثبيت'),
    (None, None), ('reject', 'الأبعاد غير مطابقة للموقع'),
]
made = 0
for index, drawing in enumerate(D.search([], order='id')):
    if drawing.revision_ids:
        continue
    outcome, comments = OUTCOMES[index % len(OUTCOMES)]
    rev = R.create({
        'drawing_id': drawing.id,
        'description': 'الإصدار الأول للاعتماد',
        'review_days': 14,
        'submitted_date': today - timedelta(days=12 + index),
    })
    rev.attachment_ids = attach(f'{drawing.code}.pdf')
    rev.action_submit()
    if outcome:
        rev.reviewer_id = consultant.id
        rev.returned_date = today - timedelta(days=max(2 + index, 0))
        if comments:
            rev.comments = comments
        getattr(rev, f'action_{outcome}')()
    made += 1

# --------------------------------------------------------- second transmittal
approved = R.search([('state', 'in', ('approved', 'approved_comments'))])
if approved and T.search_count([]) < 2 and project:
    transmittal = T.create({
        'project_id': project.id,
        'partner_id': consultant.id,
        'date': today - timedelta(days=3),
        'purpose': 'construction',
        'notes': 'إصدار المخططات المعتمدة للتنفيذ بالموقع.',
        'line_ids': [Command.create({
            'drawing_id': rev.drawing_id.id, 'revision_id': rev.id,
        }) for rev in approved[:4]],
    })
    transmittal.action_send()
    transmittal.acknowledged_by = 'مهندس الموقع'
    transmittal.action_acknowledge()

print(f"{company.name}")
print(f"  drawings {D.search_count([])} | revisions {R.search_count([])} "
      f"(created {made}) | transmittals {T.search_count([])}")

# ---------------------------------------- aluminium only: a second certificate
contract = env['construction.contract'].search(
    [('state', '=', 'open')], limit=1) if 'construction.contract' in env else None
if contract:
    C = env['construction.payment.certificate']
    existing = C.search([('contract_id', '=', contract.id)])
    if len(existing) < 2:
        cert = C.create({
            'contract_id': contract.id,
            'date': today,
            'period_start': today - timedelta(days=30),
            'period_end': today,
            # cumulative to date, so this period is the difference
            'cumulative_amount': contract.contract_value * 0.55,
        })
        cert.action_submit()
        cert.action_approve()
        cert.action_post()
    # --- cost, then revenue, in that order --------------------------------
    # progress_percent is a NON-STORED computed field: on a cost contract it is
    # actual_cost / estimated_cost. Writing to it does nothing to the database,
    # but the written value sits in the cache long enough for
    # revenue_to_recognise to be computed from it — which posts revenue against
    # a completion that never existed. That is precisely the defect the Ocean
    # Home audit reported, so it must never be written. Progress moves only
    # when cost is genuinely incurred.
    if contract.poc_method == 'cost' and contract.estimated_cost:
        target = contract.contract_value and (
            contract.certified_to_date / contract.contract_value)
        top_up = contract.estimated_cost * target - contract.actual_cost
        ref = 'توريد بروفايل وزجاج — الدفعة الثانية'
        bill = env['account.move'].search([('ref', '=', ref)], limit=1)
        if top_up > 0.01 and not bill:
            vendor = env['res.partner'].search([('supplier_rank', '>', 0)], limit=1)
            if not vendor:
                vendor = env['res.partner'].create({
                    'name': 'شركة بيان للألمنيوم والزجاج', 'supplier_rank': 1})
            journal = env['account.journal'].search([('type', '=', 'purchase')], limit=1)
            cost_account = env['account.account'].search([('code', '=', '510101')], limit=1)
            bill = env['account.move'].create({
                'move_type': 'in_invoice', 'partner_id': vendor.id,
                'journal_id': journal.id, 'invoice_date': today, 'date': today,
                'ref': ref,
                'invoice_line_ids': [Command.create({
                    'name': 'بروفايل ألمنيوم وزجاج مزدوج',
                    'account_id': cost_account.id, 'quantity': 1.0,
                    'price_unit': round(top_up, 3),
                    'tax_ids': [Command.clear()],
                    'analytic_distribution': (
                        {str(contract.analytic_account_id.id): 100.0}
                        if contract.analytic_account_id else False),
                })],
            })
            bill.action_post()
            contract.invalidate_recordset()

    # revenue follows the work, never the billing: the recognition computes its
    # own amount from revenue_to_recognise, so it can never run ahead of earned
    if contract.revenue_to_recognise > 0.01:
        recognition = env['construction.revenue.recognition'].create({
            'contract_id': contract.id, 'date': today})
        recognition.action_post()
        contract.invalidate_recordset()

    certs = C.search([('contract_id', '=', contract.id)], order='date')
    print(f"  contract {contract.name[:34]:<36}{contract.contract_value:>12,.3f}")
    for cert in certs:
        print(f"    {cert.name:<18}{cert.state:<10}gross {cert.gross_amount:>10,.3f} "
              f"net {cert.net_payable:>10,.3f}  invoice "
              f"{cert.move_id.name or '-'}")
    print(f"    cost {contract.actual_cost:,.3f} / {contract.estimated_cost:,.3f} "
          f"= {contract.progress_percent:.2f}% complete")
    print(f"    certified {contract.certified_to_date:,.3f} | earned "
          f"{contract.revenue_earned:,.3f} | recognised "
          f"{contract.revenue_recognised:,.3f} | position "
          f"{contract.contract_position:,.3f}")
    earned = contract.contract_value * contract.progress_percent / 100
    assert abs(contract.revenue_recognised - earned) < 0.01, (
        f"revenue recognised {contract.revenue_recognised:,.3f} does not equal "
        f"completion x contract value {earned:,.3f}")
    print("    revenue recognised == completion x contract value")

env.cr.commit()
