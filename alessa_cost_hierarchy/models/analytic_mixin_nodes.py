from odoo import _, api, fields, models


class CostNodeDistributionMixin(models.AbstractModel):
    """Lets a document line be pointed at a cost node.

    Rather than inventing a parallel way of carrying building costs, setting the
    node merges its analytic account into the line's existing analytic
    distribution. The project stays where it was; the building is added
    alongside it, which is what Odoo's multi-plan analytic is for.
    """
    _name = 'construction.cost.node.mixin'
    _description = "Cost Node Distribution Mixin"

    cost_node_id = fields.Many2one(
        'construction.cost.node', string="Cost Node", index='btree_not_null',
        help="Building, zone or floor this cost belongs to. Setting it adds the "
             "node to the analytic distribution alongside the project.")

    def _apply_cost_node_distribution(self):
        for record in self:
            node = record.cost_node_id
            if not node or not node.analytic_account_id:
                continue
            distribution = dict(record.analytic_distribution or {})
            plan_accounts = self.env['account.analytic.account'].sudo().browse(
                [int(part) for key in distribution for part in key.split(',')
                 if part.isdigit()])
            # drop any node from the same plan, so switching node replaces it
            building_plan = node.analytic_account_id.plan_id.root_id
            for key in list(distribution):
                ids = [int(p) for p in key.split(',') if p.isdigit()]
                accounts = plan_accounts.browse(ids)
                if any(a.plan_id.root_id == building_plan for a in accounts):
                    distribution.pop(key)
            distribution[str(node.analytic_account_id.id)] = 100.0
            record.analytic_distribution = distribution

    @api.onchange('cost_node_id')
    def _onchange_cost_node(self):
        self._apply_cost_node_distribution()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records.filtered('cost_node_id')._apply_cost_node_distribution()
        return records

    def write(self, vals):
        res = super().write(vals)
        if 'cost_node_id' in vals:
            self.filtered('cost_node_id')._apply_cost_node_distribution()
        return res


class PurchaseOrderLine(models.Model):
    _name = 'purchase.order.line'
    _inherit = ['purchase.order.line', 'construction.cost.node.mixin']


class AccountMoveLine(models.Model):
    _name = 'account.move.line'
    _inherit = ['account.move.line', 'construction.cost.node.mixin']


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    cost_node_id = fields.Many2one(
        'construction.cost.node', string="Cost Node",
        help="Applied to every line that has no node of its own.")

    @api.onchange('cost_node_id')
    def _onchange_order_cost_node(self):
        for order in self:
            if order.cost_node_id:
                order.order_line.filtered(
                    lambda l: not l.cost_node_id
                ).cost_node_id = order.cost_node_id
