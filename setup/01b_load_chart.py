"""Force the kw_contracting chart.

l10n_kw auto-installs with `account` and wins the country guess, so the chart
has to be loaded explicitly afterwards. Safe only while no entries are posted.
"""
company = env.company
posted = env['account.move'].search_count([('state', '=', 'posted')])
if posted:
    raise SystemExit(f"refusing: {posted} posted entries already exist")
if company.chart_template != 'kw_contracting':
    env['account.chart.template'].try_loading(
        'kw_contracting', company, install_demo=False, force_create=True)
    env.cr.commit()
A = env['account.account']
print(f"chart: {company.chart_template} | accounts: {A.search_count([])}")
missing = [c for c in ('110301', '110303', '110304', '210201', '210202', '410101', '510207')
           if not A.search([('code', '=', c)], limit=1)]
print("key accounts missing:", missing or "none")
