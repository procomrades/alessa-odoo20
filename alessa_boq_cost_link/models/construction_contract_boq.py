from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ConstructionContractBoq(models.Model):
    """Where this item's cost is collected.

    Many items to one node, which is what the works actually look like: a
    floor or a phase carries several billed items. The reverse - one item
    split across several nodes - is deliberately not built, because nothing
    in the work seen so far needs it, and a distribution would put
    percentages on every item that are almost always 100% on one node.

    If an item ever does span nodes, the bill of quantities is not what
    changes: it is the contract, as the customer approved it, and splitting a
    billed item to suit an internal cost structure would alter what the
    customer agreed to. The distribution would be added internally, on this
    link, once the need is shown.
    """
    _inherit = 'construction.contract.boq'

    cost_node_id = fields.Many2one(
        'construction.cost.node', string="Cost Node", ondelete='set null',
        index=True,
        help="Which part of the works this item belongs to. It records where "
             "the cost is collected; it does not create cost.")
    cost_node_budget = fields.Monetary(
        related='cost_node_id.budget_total', string="Node Budget")
    cost_node_actual = fields.Monetary(
        related='cost_node_id.actual_total', string="Node Actual")

    @api.constrains('cost_node_id', 'contract_id')
    def _check_cost_node_project(self):
        """A node of another project would make the comparison meaningless."""
        for line in self:
            node = line.cost_node_id
            project = line.contract_id.project_id
            if node and project and node.project_id != project:
                raise ValidationError(_(
                    "%(item)s points at a cost node on %(other)s, but the "
                    "contract delivers %(own)s.",
                    item=line.name, other=node.project_id.display_name,
                    own=project.display_name))
