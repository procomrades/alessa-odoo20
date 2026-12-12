{
    'name': "Construction - Estimate to Contract Schedule",
    'summary': "Carry what each item was estimated to cost into the contract",
    'description': """
What the estimate knew, where the works will need it.

An estimate builds every item's rate up from nine cost elements. The
quotation it produces carries the rate and the item code, and the contract's
schedule of values is built from those lines - so the selling side of the
estimate already arrives intact. The cost side does not arrive at all. The
moment the order is confirmed, the figure the company priced the villa on
stops being reachable from the job: the schedule says this item sells for
8,400, and nothing anywhere says it was expected to cost 6,720.

That is the one figure the works need most. A contract is lost item by item,
not in total, and it is lost quietly: the item that overruns is covered by
another that came in under, and the total still looks like the total until
the last certificate. Putting the estimated cost beside the rate on the very
schedule the work is measured against is what makes the overrun visible
while there is still work left to manage.

What is carried is the cost per unit, not the total. A quantity negotiated
down after the estimate would make a carried total a lie; the unit cost
survives the negotiation, and the schedule says plainly when the quantity it
is now applied to is not the quantity that was estimated.

It records and compares; it creates no cost and changes no price. It
installs by itself wherever estimating and contract billing are both
present, and nowhere else.
    """,
    'version': '20.0.1.1.1',
    'author': "Pro Comrades",
    'website': "https://procomrades.com",
    'category': 'Accounting/Accounting',
    'license': 'LGPL-3',
    'depends': ['pc_construction_estimating', 'pc_construction_delivery_cycle_billing'],
    'data': ['views/views.xml'],
    'installable': True,
    'auto_install': True,
}
