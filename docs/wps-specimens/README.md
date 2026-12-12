# WPS file specimens — what to check with the bank before the first live run

Four specimen files, produced by the real builders in
`pc_kw_payroll/wizards/wps_export.py` with two invented employees. The
code path is the one a live run takes; only the data is made up. Take these
to the bank's corporate desk and ask them to confirm each line below against
their own template, because a Kuwaiti bank refuses a salary file **whole**
for one malformed line, days later, and does not say which line.

Regenerate them after any change to the wizard — the command is at the foot
of this file.

## What to confirm, in the order it will bite

| # | What we send | Ask the bank |
|---|---|---|
| 1 | **Three decimals** on every amount: `1200.500`, `333.333`, `10.125` | That they want three, not two. The dinar is a thousand fils; two decimals drop up to 9 fils a head and the file then stops footing to the payroll. This is the one most likely to differ, and the source suite this was ported from wrote two. |
| 2 | **Comma delimiter**, standard CSV quoting | Some portals want semicolon, some tab, some a fixed-width record. |
| 3 | **UTF-8 with BOM** (`EF BB BF`) | The BOM is there so Excel on a Windows desk opens Arabic names correctly. A few portals reject the BOM as a malformed first field — if so, the one change is `utf-8-sig` → `utf-8`. |
| 4 | **Header row present**, with these exact names | Several portals want no header at all, or their own column names. Order matters more than spelling. |
| 5 | **A blank line, then a `TOTAL` control line** carrying the record count and the sum of Net Pay | Whether they want a trailer at all, and if so whether the count and total sit in those columns. Ours foots: `1350.750 + 323.208 = 1673.958`. |
| 6 | **IBAN, 30 characters, `KW` prefix**, no spaces | That they take the IBAN and not the old account number. |
| 7 | **Civil ID, 12 digits** | That it is the civil ID they match on, not a staff number or a passport number. |
| 8 | **Currency column, `KWD`** on every line | Whether they want it per line, once in a trailer, or not at all. |

## The columns

Ten in every format, in this order:

```
Employee Code, Employee Name, Civil ID, Bank Code, IBAN,
Basic, Allowances, Deductions, Net Pay, Currency
```

Then, by bank:

| Format | Extra columns | Filled from |
|---|---|---|
| `WPS_KFH_specimen.csv` | `Employer ID` | Settings ▸ employer number with the Public Authority for Manpower |
| `WPS_NBK_specimen.csv` | `Debit Account` | Settings ▸ the company account salaries are debited from |
| `WPS_BOUBYAN_specimen.csv` | `Employer ID`, `Salary Month` | the employer number, and the pay run's end date as `YYYY-MM` |
| `WPS_GENERIC_specimen.csv` | none | the ten base columns only |

The three employer fields live in **Settings ▸ Accounting ▸ End of Service
and Wage Protection (Kuwait)**: employer number, employer bank code,
employer account.

## What the wizard refuses, and what it only warns about

It refuses to build an empty batch, and it names any employee missing an
IBAN **before** generating rather than writing a line the bank will bounce.
Draft payslips are left out unless you ask for them. The file is attached to
the pay run and the generation is logged in its chatter, so what was sent
and when is on the record.

It does **not** validate the IBAN's check digits. If the bank's portal does
that on upload, a wrong digit is still caught before money moves; if it does
not, it is caught by a failed transfer. Worth asking which.

## Regenerating

With the demo servers running, from `/Users/loaielbon/Odoo/V20`:

```
./odoo-20-env/bin/python - <<'PY'
import sys, warnings, pathlib
warnings.filterwarnings('ignore')
sys.path.insert(0, 'odoo')
import odoo
from odoo.tools import config
config.parse_config(['-c', 'conf/odoo-dev.conf'])
from odoo.api import Environment
from odoo.modules.registry import Registry

out = pathlib.Path('V20-addons/pc-construction/docs/wps-specimens')
with Registry('alessa_contracting').cursor() as cr:
    env = Environment(cr, odoo.SUPERUSER_ID, {})
    env.company.write({'kw_wps_employer_id': 'EMP-00917',
                       'kw_wps_employer_bank_code': 'KFH',
                       'kw_wps_employer_account': 'KW91KFHO0000000000009170001000'})
    run = env['hr.payslip.run'].create({'name': 'SPECIMEN'})
    rows = [
        {'code': 'EMP-0001', 'name': 'Abdullah Kareem',
         'civil_id': '280010112345', 'bank': 'KFH',
         'iban': 'KW81CBKU0000000000001234560101',
         'basic': '1200.500', 'allowances': '150.250',
         'deductions': '0.000', 'net': '1350.750', 'net_value': 1350.750},
        {'code': 'EMP-0002', 'name': 'Nawaf Salem',
         'civil_id': '291020198765', 'bank': 'NBK',
         'iban': 'KW41NBOK0000000000009876540202',
         'basic': '333.333', 'allowances': '0.000',
         'deductions': '10.125', 'net': '323.208', 'net_value': 323.208},
    ]
    for fmt in ('kfh', 'nbk', 'boubyan', 'generic'):
        wiz = env['hr.kw.wps.export'].create(
            {'payslip_run_id': run.id, 'bank_format': fmt})
        (out / ('WPS_%s_specimen.csv' % fmt.upper())).write_bytes(
            getattr(wiz, '_build_%s' % fmt)(rows))
    cr.rollback()      # nothing is written to the database
PY
```

The rollback matters: without it the specimen run leaves a real
`hr.payslip.run` named SPECIMEN in the database, and a pay run nobody meant
to create is a pay run somebody later tries to pay.
