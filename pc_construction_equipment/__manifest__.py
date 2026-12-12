{
    'name': 'Construction - Equipment Costing',
    'summary': "Fleet and hired plant, costed by the day against a cost node",
    'description': """
The fourth line of the cost breakdown
=====================================
A cost node already reads material, labour and subcontract. Plant was
inside none of them: an excavator on hire landed in the supplier's bill
with no node on it, and an owned machine landed nowhere at all, so an
earthworks zone that spent three weeks on a rented breaker reported the
hire as general overhead and the company's own loader as free.

So this is the register and the daily sheet. The register says what a
machine is and what an hour or a day of it is charged at; the sheet says
where it worked. Confirming writes the analytic lines, and the node's
rollup picks them up without being told equipment exists - the same route
the crew sheet takes.

Three things that are easy to get wrong and are not:

* An owned machine and a hired one are not priced the same way. An owned
  one is charged out at an internal rate the company sets to recover its
  own cost; a hired one is charged at the vendor's rate, which is a fact
  about an invoice. One field for both would make a rate change on an
  owned machine look like a renegotiated hire.
* The analytic line carries no employee. The operator is recorded on the
  deployment line, not on the analytic line, because a cost node reads
  labour by whether an employee is on the line - and an operator written
  there would make one hour of plant count as both labour and equipment,
  so a node's breakdown would sum above its own total.
* A machine billed by the day cannot be on two sheets for one day. Hours
  split across zones; a day does not, and charging two days for one is
  how plant cost quietly exceeds the hire invoice.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.1.1.0',
    'depends': ['pc_construction_cost_hierarchy', 'hr'],
    'data': [
        'security/equipment_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'views/equipment_views.xml',
        'views/equipment_log_views.xml',
        'views/cost_node_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
