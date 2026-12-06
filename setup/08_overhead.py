"""Seed head-office cost pools and run one allocation. Idempotent."""
from datetime import timedelta
from odoo import Command

company = env.company
today = env.cr.now().date()
A = env['account.account']
acc = lambda c: A.search([('code', '=', c)], limit=1)
journal = env['account.journal'].search([('type', '=', 'general')], limit=1)

# the villa is the demo's real project; make sure head-office cost has
# something to spread across by giving a second project some direct cost
# every project with an analytic account shares the head-office cost
projects = env['project.project'].search([('account_id', '!=', False)])

# Allocate the *previous* month at month end, which is how overhead is
# actually run - and it keeps the current month's work untouched while the
# books for it are still open.
first_of_this_month = today.replace(day=1)
period_to = first_of_this_month - timedelta(days=1)
period_from = period_to.replace(day=1)

# head-office costs for the period
for code, label, amount in (('610101', 'رواتب إدارية', 4500.0),
                            ('610103', 'إيجار المكتب الرئيسي', 1800.0),
                            ('610105', 'اتصالات وإنترنت', 300.0)):
    ref = f'مصروف مركز رئيسي — {code} — تجريبي'
    if env['account.move'].search(
            [('ref', '=', ref), ('state', '=', 'posted')], limit=1):
        continue
    mv = env['account.move'].create({
        'move_type': 'entry', 'journal_id': journal.id,
        'date': period_from + timedelta(days=14), 'ref': ref,
        'line_ids': [
            (0, 0, {'name': label, 'account_id': acc(code).id,
                    'debit': amount, 'credit': 0.0}),
            (0, 0, {'name': label, 'account_id': acc('110201').id,
                    'debit': 0.0, 'credit': amount}),
        ]})
    mv.action_post()

annex = env['project.project'].search([('name', '=', 'ملحق خارجي — تجريبي')], limit=1)
if annex and annex.account_id:
    existing = env['account.analytic.line'].search(
        [('account_id', '=', annex.account_id.id)])
    if existing:
        existing.write({'date': period_from + timedelta(days=10)})
    else:
        env['account.analytic.line'].create({
            'name': 'تكاليف تنفيذ الملحق', 'account_id': annex.account_id.id,
            'amount': -650.0, 'date': period_from + timedelta(days=10)})

P = env['construction.overhead.pool']
pool = P.search([('code', '=', 'HO')], limit=1)
if not pool:
    pool = P.create({
        'name': 'المركز الرئيسي', 'code': 'HO',
        'account_ids': [Command.set([acc('610101').id, acc('610103').id,
                                     acc('610105').id])],
        'debit_account_id': acc('510209').id,
        'driver': 'direct_cost',
        'allocation_percent': 100.0,
        'note': 'يوزَّع على المشاريع بنسبة التكلفة المباشرة.',
    })

R = env['construction.overhead.allocation']
run = R.search([('pool_ids', 'in', pool.ids), ('state', '=', 'posted')], limit=1)
if not run:
    run = R.create({
        'date_from': period_from, 'date_to': period_to, 'date': period_to,
        'pool_ids': [Command.set(pool.ids)],
        'project_ids': [Command.set(projects.ids)],
    })
    run.action_compute()
    run.action_approve()
    run.action_post()

env.cr.commit()
run.invalidate_recordset()

print()
print(f"allocation {run.name} — {run.date_from} to {run.date_to} — {run.state}")
print(f"pool: {pool.name} ({pool.driver}) — allocated {run.amount_total:,.2f} د.ك")
print()
print(f"{'project':<38}{'driver base':>14}{'share %':>10}{'allocated':>14}")
print("-" * 78)
for l in run.line_ids:
    print(f"{l.project_id.display_name[:36]:<38}{l.base_value:>14,.2f}"
          f"{l.share_percent:>10,.2f}{l.amount:>14,.2f}")
print("-" * 78)

AML = env['account.move.line']
print("\npool accounts after allocation (should be relieved):")
for code in ('610101', '610103', '610105', '510209'):
    a = acc(code)
    ls = AML.search([('account_id', '=', a.id), ('parent_state', '=', 'posted')])
    print(f"  {code} {a.name[:38]:<40}{sum(ls.mapped('debit')) - sum(ls.mapped('credit')):>12,.2f}")

print("\nproject cost roll-up:")
RU = env['construction.project.cost.rollup']
from collections import defaultdict
agg = defaultdict(lambda: defaultdict(float))
for r in RU.search([]):
    agg[r.project_id.display_name][r.cost_type] += r.amount
print(f"  {'project':<38}{'direct':>14}{'indirect':>14}{'total':>14}")
for proj, d in sorted(agg.items()):
    print(f"  {proj[:36]:<38}{d['direct']:>14,.2f}{d['indirect']:>14,.2f}"
          f"{d['direct'] + d['indirect']:>14,.2f}")
