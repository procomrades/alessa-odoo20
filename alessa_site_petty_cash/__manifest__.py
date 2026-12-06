{
    'name': 'Site Petty Cash (نثرية الموقع)',
    'summary': 'Petty cash custody per site or project: float, top-up, vouchers, settlement and close',
    'description': """
Site petty cash
===============

A petty cash custody (عهدة نثرية) per custodian and per project or site, with
its own float limit, top-ups from the bank, expense vouchers with receipts,
settlement to the project, and a close that returns the unspent balance.

Controls kept deliberately, because operational testing of a comparable
implementation showed they matter:

* a custody cannot be funded for a custodian with no float limit defined;
* a top-up cannot take the balance above the float limit;
* a voucher cannot be settled for more than the custody holds;
* un-settling a voucher **reverses** its journal entry instead of leaving it
  posted, so re-settling cannot double the expense.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.1.2.0',
    'depends': ['account', 'project', 'analytic', 'hr'],
    'data': [
        'security/ir.access.csv',
        'data/sequences.xml',
        'views/petty_cash_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
}
