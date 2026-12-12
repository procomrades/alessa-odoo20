{
    'name': 'Construction - Tender Bonds',
    'summary': "The tender bond gates the submission and follows the award",
    'description': """
The bond that exists before the contract does
=============================================
A Kuwaiti tender is submitted with a كفالة ابتدائية - a tender bond, two
to five per cent of the bid, issued by a bank before any contract exists.
An envelope without it comes back unopened, and a bond that expired before
the award is called is a bond that was paid for twice.

The rule needs two facts - that a tender is being submitted, and that a
bond is in force - and neither module holds both. pc_construction_bonds
knows what a guarantee is and does not know that tenders exist;
pc_construction_tender knows the submission and does not know banks. So
the tender publishes `_submit_blockers()` and the bonds register publishes
`_guarantee_owners()`, and this module, which depends on both, joins them.

It does three things:

* `tender_bond_id` on the tender, restricted to a tender-type guarantee.
* The submission is refused while a bond is required and missing, in
  draft, expired, or expiring before the bid validity does. The last is
  the one that costs money quietly: a bond that lapses while the tender is
  still under evaluation has to be re-issued, with a second commission, to
  stay in the running.
* On award, the bond is pointed at the contract, so the obligation stops
  hanging off a tender nobody will look at again and starts showing in the
  contract's outstanding guarantees - where the closure gate reads it.

auto_install: wherever both are present the rule applies. A rule that has
to be remembered is a rule that gets forgotten.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.1.0.0',
    'depends': ['pc_construction_tender', 'pc_construction_bonds'],
    'data': [
        'views/tender_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
    'application': False,
}
