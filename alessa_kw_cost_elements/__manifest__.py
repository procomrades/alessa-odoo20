{
    'name': 'Alessa - Kuwait Chart Cost Elements',
    'summary': "Maps the Kuwaiti chart's nine direct-cost accounts to the "
               "cost elements a node reports",
    'description': """
The join between the chart and the cost hierarchy
=================================================
The estimate prices a job in nine elements and alessa_kw_base's chart
carries one account for each of them - 510201 Project Materials through
510209 Project Indirect Costs. A cost node can therefore report its
actuals in the same nine, which is the only way "we budgeted 40,000 of
material for this zone and spent 46,500" is a sentence anyone can say.

The mapping needs two facts: which accounts exist, and which elements a
node reports. alessa_kw_base owns the chart and knows nothing about cost
nodes; alessa_cost_hierarchy owns the nodes and must not be told that
material lives in 510201, because another company's chart numbers its
direct costs differently. So the mapping is data, and this module is where
the Kuwaiti chart's version of it is written.

auto_install: wherever both halves are present the mapping belongs there.
Seeded once per company, and left alone afterwards - a company that moves
its materials to another account edits the mapping, and the next upgrade
does not undo that.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Accounting/Accounting',
    'version': '20.0.1.0.0',
    'depends': ['alessa_kw_base', 'alessa_cost_hierarchy'],
    'data': [],
    'post_init_hook': 'post_init_hook',
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
    'application': False,
}
