"""Set the company to Kuwait / KWD before `account` installs.

Odoo picks a chart of accounts from the company country when `account` is
installed, so the country and currency must be in place first. The company
name is taken from the COMPANY_NAME variable injected by the caller.
"""
company = env.company
kw = env.ref('base.kw')
kwd = env.ref('base.KWD')
kwd.active = True
company.write({
    'name': COMPANY_NAME,
    'country_id': kw.id,
    'currency_id': kwd.id,
    'city': 'Kuwait City',
})
admin = env.ref('base.user_admin')
admin.write({'login': 'admin', 'password': 'admin', 'tz': 'Asia/Kuwait'})
# Odoo 20 replaced set_param/get_param with typed accessors (set_str, get_str).
# report.url must be IPv4: 'localhost' resolves to ::1 and wkhtmltopdf hangs.
env['ir.config_parameter'].set_str('report.url', f'http://127.0.0.1:{PORT}')
env.cr.commit()
print(f"company: {company.name} | {company.country_id.name} | {company.currency_id.name}")
