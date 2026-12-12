{
    'name': "Construction - Estimate to Subcontract",
    'summary': "Certify a subcontractor against what his trade was priced at",
    'description': """
The allowance, where the subcontractor's claim is read.

An estimate prices every item's subcontracted work as its own cost element -
on this company's own villa, 56,245 of 138,355. That is the allowance: what
the trade was expected to cost when the job was sold. Nothing carried it any
further. A subcontract was typed from scratch, and a certificate was approved
against the subcontract alone, so the only question the approver could ask was
"has he done this much work", never "is this trade still inside what we priced
it at".

Those are different questions with different answers. A subcontractor can be
entirely honest about his quantities while the trade runs 30% over the
allowance, and the first question cannot see it. By the time the job's cost
report shows the overrun the work is built and the money is paid.

So the allowance travels: onto the subcontract's schedule when it is loaded
from the estimate, and from there onto every certificate, where it sits beside
the claim being approved. The share each subcontract covers of an item's
allowance is stated rather than assumed, because a trade split between two
subcontractors must not let each of them claim the whole of it.

It records and compares. It changes no rate, no certificate, and no entry.
    """,
    'version': '20.0.1.1.0',
    'author': "Pro Comrades",
    'website': "https://procomrades.com",
    'category': 'Accounting/Accounting',
    'license': 'LGPL-3',
    'depends': ['pc_construction_estimating', 'pc_construction_subcontract'],
    'data': ['views/views.xml'],
    'installable': True,
    'auto_install': True,
}
