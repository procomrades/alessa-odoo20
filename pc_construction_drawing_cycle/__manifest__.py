{
    'name': "Construction - Drawing Cycle Gate",
    'summary': "A stage waits for the drawings that let it be built",
    'description': """
Drawings, joined to the work they release
=========================================

The drawing register listed ten drawings and the task board listed
thirty-seven items, and nothing connected them. On site they are the same
question asked twice: the columns are not poured until the column
reinforcement drawing comes back approved, and a register that records the
approval while the board records the pour, with no link, lets a crew close
work that was never released to be built.

So a drawing says which delivery stage it serves, and whether it is
mandatory for that stage. A task in that stage will not finish while a
mandatory drawing of its own is still awaiting approval or has been
rejected - and the outstanding ones are named.

Approved with comments counts as approved, because that is what it is on
site: the work proceeds and the comments are carried into the next
revision.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.3.1.0',
    'depends': ['pc_construction_drawings', 'pc_construction_delivery_cycle'],
    'data': ['security/ir.access.csv', 'views/views.xml'],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': True,
}
