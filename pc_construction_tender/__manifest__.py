{
    'name': 'Construction - Tender and Bid Management',
    'summary': "Kuwait tenders, bid opening results and submission documents",
    'description': """
Everything before there is a contract
=====================================
A Kuwaiti contractor buys documents for a tender he may not bid, bids a
figure he may not win, and stays bound to that figure for ninety days
while his costs move and his bond sits with the bank. None of that was
recorded anywhere: the estimate began when somebody decided to price, and
the first thing the system knew about a job was its contract.

So this is the register of the part before. It answers four questions
while there is still a decision to make - what closes when, what we put
in, what the others put in, and what it cost us to find out - and it keeps
the losses, because a tender register that only remembers the wins cannot
tell you why you lose.

Three shapes chosen on purpose:

* The bid amount is typed, not computed from the estimate. What went into
  the envelope is a fact, and it is routinely not the estimate's figure: a
  discount is decided in the last hour by people looking at the
  competition. So the estimate is where the figure came from, the bid is
  what was submitted, and when they differ the register says so.
* The rank is computed from the amounts, and our own bid is in the ladder
  rather than beside it. A typed rank disagrees with the figures the
  moment one is corrected, and a rank that counts only the others cannot
  answer the question the opening is attended for.
* A loss needs a reason before it can be recorded. A lost tender with no
  reason teaches nothing, and this register is read to learn.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.1.0.1',
    'depends': ['pc_construction_estimating', 'pc_kw_base'],
    'data': [
        'security/tender_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'data/cron.xml',
        'views/tender_views.xml',
        'views/tender_checklist_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
