{
    'name': 'Construction - Guarantees Block Project Closure',
    'summary': "A project's books do not close over a bank guarantee still "
               "in force",
    'description': """
The join between the bonds register and project closure
=======================================================
A closed project that still owes money is a report that lies - which is
why pc_construction_lifecycle refuses to close over held retention, an
unposted certificate or a purchase order with goods to come. An issued
letter of guarantee is the same kind of debt and worse: the bank is still
committed on the company's behalf, a cash margin is still blocked, and the
employer can still call it.

The rule needs two facts - that a guarantee is outstanding, and that a
closure is being attempted - and neither module holds both.
pc_construction_bonds depends on the billing module and does not know that
a closure exists; pc_construction_lifecycle does not know about banks. So
bonds publishes `_bond_closure_blockers()` on the contract and this module,
which depends on both, adds it to the closure's own list.

auto_install: wherever both are present the rule applies. A rule like this
one that has to be remembered is a rule that gets forgotten.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.1.0.0',
    'depends': ['pc_construction_bonds', 'pc_construction_lifecycle'],
    'data': [],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
    'application': False,
}
