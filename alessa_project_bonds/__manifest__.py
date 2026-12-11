{
    'name': 'Alessa - Bank Guarantees, Bonds and Project Insurance',
    'summary': "Letters of guarantee, cash margins and CAR policies on a "
               "Kuwaiti construction contract",
    'description': """
What the bank is holding, and until when
========================================
A Kuwaiti contractor cannot tender without a letter of guarantee, cannot
be paid an advance without one, and cannot get his retention released
while one is still outstanding. Each of them is money the bank has either
blocked as a cash margin or committed on his behalf, and the expiry date
on each of them is a date that costs money if it is missed twice over: let
it lapse and the employer calls the contract, renew it unasked and the
bank charges another quarter's commission on a bond nobody needed.

So this is a register with two jobs. It says what is outstanding - by
contract, by project and by bank - and it says what is about to expire,
early enough to decide. Nothing here replaces the paper: the letter from
the bank is the instrument, and these are the facts off it.

Two deliberate shapes:

* The amount is the fact and the percentage is a reading of it. A bond is
  issued for a figure and the letter says that figure; the share of the
  contract value it represents is computed, so it cannot disagree with the
  amount, and a 5% bond keyed as 50% is visible at a glance.
* The expiry everything reads is the effective one - the extension where
  there is one, the original date otherwise. An extension that lived only
  in a state would let the date and the state disagree, and the date is
  what the bank goes by.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.1.2.0',
    'depends': ['alessa_contracting_billing', 'alessa_kw_base'],
    'data': [
        'security/bonds_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'data/cron.xml',
        'views/bank_guarantee_views.xml',
        'views/project_insurance_views.xml',
        'views/construction_contract_views.xml',
        'views/project_project_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
