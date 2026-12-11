{
    'name': 'Alessa - Kuwait Payroll (Indemnity, WPS, Overtime)',
    'summary': "Kuwait Labour Law end-of-service, wage protection files and "
               "overtime rates",
    'description': """
Kuwait payroll, ported rather than rewritten
============================================
End-of-service indemnity, wage protection files and overtime rates for a
Kuwaiti contractor, under Labour Law No. 6 of 2010.

The gratuity engine is ported from the Pro Comrades HR Suite's
pc_hr_end_service_benefits, which has been corrected twice in production
for mistakes a fresh implementation makes on its first pass:

* valuing the statutory 15 and 30 days at salary/26 inflates a monthly
  gratuity by about 15%. The /26 divisor is Article 67's daily wage and
  belongs to the leave cash-out, not to a monthly-paid gratuity.
* an 18 on the second tier is the statutory cap in MONTHS, not a ceiling
  on years of service. Read as years it stopped accrual at 18 years, so
  the cap could never bind and anyone past about 20.5 years was short by
  up to 2.5 months' wage.

Both are carried over with the reasoning attached, which is the whole
point of porting.

What is deliberately NOT carried over: the source's per-employee «no end
of service» exclusion, which belongs to another client's instruction and
which the source itself flags as doubtful against Article 51.

The wage protection file is new work. The source carried a universal bank
CSV and the UAE SIF, both at two decimals - and the dinar is a thousand
fils, so two decimals drop up to nine fils a head and the file stops
footing to the payroll. Everything here is written at three, in the
layouts KFH, NBK and Boubyan ask for.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Human Resources/Payroll',
    'version': '20.0.1.1.1',
    'depends': ['hr_payroll', 'hr_payroll_account', 'hr_holidays',
                'hr_work_entry', 'alessa_kw_base'],
    'data': [
        'security/kw_payroll_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'data/overtime_types.xml',
        'views/hr_employee_views.xml',
        'views/kw_overtime_views.xml',
        'views/indemnity_settlement_views.xml',
        'views/wps_export_views.xml',
        'views/res_config_settings_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
