{
    'name': 'Construction - Site Overtime at the Labour Law Rate',
    'summary': "Prices a crew sheet's overtime hours at Article 64's rates",
    'description': """
The hour the site pays more for
===============================
The daily crew sheet records overtime hours in a column of their own,
which is right - a site pays them differently and reads them separately.
It then costed them at the plain hourly rate, which is not: every rest
day and every Eid on every job was undercosted by a quarter to a half.

This is the join. pc_construction_labour knows that a crew sheet has
overtime hours and publishes `_overtime_multiplier()`. pc_kw_payroll
knows that Article 64 of Law No. 6 of 2010 pays 1.25 after the official
hours, 1.50 on the weekly rest day and 2.00 on a public holiday, and that
which of the three applies is a fact about the employee's own calendar.
Neither module needs to learn the other's concern, so the rule lives here.

Two things follow from pricing the hour through Odoo's own timesheet
costing rather than beside it: the premium reaches the cost node, the
project and every report built on them without any of them being told
about overtime, and the figure on the sheet after confirmation is read
back off the timesheets rather than computed a second time.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.1.0.0',
    'depends': ['pc_construction_labour', 'pc_kw_payroll'],
    'data': [],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
    'application': False,
}
