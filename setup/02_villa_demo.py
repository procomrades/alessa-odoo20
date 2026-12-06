"""Seed the audited-contract scenario on the contracting demo database and
print the resulting account balances.

The figures come from a review of a comparable Kuwaiti contracting
implementation. They are kept because they are the counter-example: this
system must not reproduce them.

Contract 8,125 / estimated cost 6,500 / 10% advance / 10% retention, 30% complete.
The audited system finished with 11,050 in revenue; the correct figure is 2,437.50.
"""

company = env.company
A = env['account.account']
acc = lambda code: A.search([('code', '=', code)], limit=1)

company.write({
    'contract_retention_receivable_account_id': acc('110303').id,
    'contract_advance_liability_account_id': acc('210201').id,
    'contract_asset_account_id': acc('110304').id,
    'contract_liability_account_id': acc('210202').id,
    'contract_revenue_account_id': acc('410101').id,
})

partner = env['res.partner'].search([('name', '=', 'عميل فيلا سكنية — تجريبي')], limit=1)
if not partner:
    partner = env['res.partner'].create({'name': 'عميل فيلا سكنية — تجريبي'})
partner.with_company(company).property_account_receivable_id = acc('110301')

plan = env['account.analytic.plan'].search([], limit=1) or \
    env['account.analytic.plan'].create({'name': 'Projects'})
project = env['project.project'].search([('name', '=', 'فيلا سكنية 400م² — الفنيطيس')], limit=1)
if not project:
    analytic = env['account.analytic.account'].create(
        {'name': 'فيلا سكنية 400م² — الفنيطيس', 'plan_id': plan.id})
    project = env['project.project'].create(
        {'name': 'فيلا سكنية 400م² — الفنيطيس', 'account_id': analytic.id})
analytic = project.account_id

contract = env['construction.contract'].search([('project_id', '=', project.id)], limit=1)
if not contract:
    contract = env['construction.contract'].create({
        'name': 'عقد فيلا سكنية 400م²',
        'project_id': project.id,
        'analytic_account_id': analytic.id,
        'partner_id': partner.id,
        'contract_value': 8125.0,
        'estimated_cost': 6500.0,
        'retention_percent': 10.0,
        'advance_percent': 10.0,
    })
    contract.action_open()

    bank = env['account.journal'].search([('code', '=', 'BNK1')], limit=1)
    env['construction.customer.advance'].create({
        'contract_id': contract.id, 'amount': 812.50, 'journal_id': bank.id,
    }).action_post()

    env['account.analytic.line'].create({
        'name': 'تكاليف تنفيذ الفيلا', 'account_id': analytic.id,
        'amount': -1950.0, 'date': env.cr.now().date(),
    })
    contract.invalidate_recordset()

    cert = env['construction.payment.certificate'].create({
        'contract_id': contract.id, 'cumulative_amount': 2437.50,
    })
    cert.action_submit()
    cert.action_approve()
    cert.action_post()

    env['construction.revenue.recognition'].create(
        {'contract_id': contract.id}).action_post()
    env.cr.commit()

env['account.move.line'].flush_model()


def balance(code):
    a = acc(code)
    lines = env['account.move.line'].search(
        [('account_id', '=', a.id), ('parent_state', '=', 'posted')])
    return sum(lines.mapped('debit')) - sum(lines.mapped('credit')), a.name


print()
print(f"Contract value      : {contract.contract_value:>10,.2f}")
print(f"Estimated cost      : {contract.estimated_cost:>10,.2f}")
print(f"Actual cost         : {contract.actual_cost:>10,.2f}")
print(f"Completion          : {contract.progress_percent:>10,.2f} %")
print(f"Certified to date   : {contract.certified_to_date:>10,.2f}")
print(f"Revenue recognised  : {contract.revenue_recognised:>10,.2f}")
print()
print(f"{'account':<8} {'name':<34} {'balance':>12}")
print("-" * 58)
for code in ('110301', '110303', '110304', '210201', '210202', '410101'):
    bal, name = balance(code)
    print(f"{code:<8} {name[:34]:<34} {bal:>12,.2f}")
print()
rev, _ = balance('410101')
print(f"revenue account balance : {-rev:,.2f}   (audited system: 11,050.00)")
print(f"correct per IFRS 15     : {contract.contract_value * contract.progress_percent / 100:,.2f}")
