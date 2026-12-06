"""A second, larger contracting job: the one that carries the subcontract and
the bulk of head-office overhead.

The villa stays small and clean on purpose: it is the worked example that shows
revenue equals percentage of completion exactly. This project is the realistic
one, big enough to carry a 17,600 blockwork subcontract without looking absurd.

Idempotent.
"""
from datetime import timedelta
from odoo import Command

company = env.company
today = env.cr.now().date()
A = env['account.account']
acc = lambda c: A.search([('code', '=', c)], limit=1)
journal = env['account.journal'].search([('type', '=', 'general')], limit=1)
bank = env['account.journal'].search([('code', '=', 'BNK1')], limit=1)

NAME = 'مجمع فلل سكنية — القيروان'
CONTRACT_VALUE = 185000.0
ESTIMATED_COST = 148000.0

customer = env['res.partner'].search([('name', '=', 'شركة القيروان العقارية — تجريبي')],
                                     limit=1)
if not customer:
    customer = env['res.partner'].create({'name': 'شركة القيروان العقارية — تجريبي'})
customer.with_company(company).property_account_receivable_id = acc('110301')

plan = env['account.analytic.plan'].search([], limit=1) or \
    env['account.analytic.plan'].create({'name': 'Projects'})
project = env['project.project'].search([('name', '=', NAME)], limit=1)
if not project:
    analytic = env['account.analytic.account'].create(
        {'name': NAME, 'plan_id': plan.id})
    project = env['project.project'].create({'name': NAME, 'account_id': analytic.id})
analytic = project.account_id

# ---- direct cost on the compound, posted through the ledger ---------------
COSTS = [
    ('510201', 'مواد خرسانة وحديد', 26000.0, 40),
    ('510202', 'عمالة التنفيذ', 14500.0, 25),
    ('510203', 'إيجار معدات وونش', 5200.0, 12),
    ('510206', 'خدمات مساحة واختبارات', 1800.0, 6),
]
for code, label, amount, days_ago in COSTS:
    ref = f'{NAME} — {label}'
    if env['account.move'].search([('ref', '=', ref)], limit=1):
        continue
    mv = env['account.move'].create({
        'move_type': 'entry', 'journal_id': journal.id,
        'date': today - timedelta(days=days_ago), 'ref': ref,
        'line_ids': [
            (0, 0, {'name': label, 'account_id': acc(code).id,
                    'debit': amount, 'credit': 0.0,
                    'analytic_distribution': {str(analytic.id): 100.0}}),
            (0, 0, {'name': label, 'account_id': acc('210101').id,
                    'debit': 0.0, 'credit': amount}),
        ]})
    mv.action_post()

# ---- the contract, advanced and certified --------------------------------
company.write({
    'contract_retention_receivable_account_id': acc('110303').id,
    'contract_advance_liability_account_id': acc('210201').id,
    'contract_asset_account_id': acc('110304').id,
    'contract_liability_account_id': acc('210202').id,
    'contract_revenue_account_id': acc('410101').id,
})
C = env['construction.contract']
contract = C.search([('project_id', '=', project.id)], limit=1)
if not contract:
    contract = C.create({
        'name': f'عقد {NAME}',
        'project_id': project.id, 'analytic_account_id': analytic.id,
        'partner_id': customer.id,
        'contract_value': CONTRACT_VALUE, 'estimated_cost': ESTIMATED_COST,
        'retention_percent': 10.0, 'advance_percent': 10.0,
        'date_start': today - timedelta(days=120),
    })
    contract.action_open()
    env['construction.customer.advance'].create({
        'contract_id': contract.id, 'amount': CONTRACT_VALUE * 0.10,
        'journal_id': bank.id}).action_post()

contract.invalidate_recordset()
if not contract.certificate_ids.filtered(lambda c: c.state == 'posted'):
    cert = env['construction.payment.certificate'].create({
        'contract_id': contract.id,
        'cumulative_amount': round(CONTRACT_VALUE * contract.progress_percent / 100.0, 3),
    })
    cert.action_submit()
    cert.action_approve()
    cert.action_post()
    env['construction.revenue.recognition'].create(
        {'contract_id': contract.id}).action_post()

env.cr.commit()
contract.invalidate_recordset()
print()
print(f"project  : {project.name}")
print(f"contract : {contract.name} — value {contract.contract_value:,.2f} "
      f"estimate {contract.estimated_cost:,.2f}")
print(f"           actual cost {contract.actual_cost:,.2f} "
      f"= {contract.progress_percent:.2f}% complete")
print(f"           certified {contract.certified_to_date:,.2f} | "
      f"revenue {contract.revenue_recognised:,.2f} | "
      f"earned {contract.revenue_earned:,.2f}")
print(f"           retention {contract.retention_outstanding:,.2f} | "
      f"advance outstanding {contract.advance_outstanding:,.2f}")
