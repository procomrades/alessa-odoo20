"""An analytic line that says which part of the building it was spent on.

The mixin beside this one points a *document* line at a node by merging the
node's account into its analytic distribution, which is right for a
purchase line or a journal line: Odoo expands that distribution into
analytic lines itself.

An analytic line is the other end of that. It carries no distribution - it
carries one column per plan - so it needs the node written into the column
the rollup reads. That is this.

It lives here rather than in a costing module because every costing module
needs it and none of them owns it: a timesheet, a plant deployment and
anything else booked straight to analytic all reach their node the same
way, and a second implementation of that would be a second answer to one
question.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .cost_element import UNCLASSIFIED


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    cost_node_id = fields.Many2one(
        'construction.cost.node', string="عقدة التكلفة",
        index='btree_not_null',
        help="الجزء من المشروع الذي صُرف عليه هذا السطر: مبنى، أو محور، "
             "أو دور، أو قسم.")

    def _cost_element(self, by_account=None):
        """Which of the nine elements this line's cost belongs in. Exactly one.

        One return value per line, so the node's buckets are disjoint by
        construction rather than by three domains somebody has to keep from
        overlapping. That is the whole design: a line counted twice and a
        line counted nowhere are both invisible in a total, and the only
        defence is that the classification cannot do either.

        The exact markers come first and are contributed by the module that
        owns them — pc_construction_labour knows a timesheet, and
        pc_construction_equipment knows a plant sheet — because a timesheet
        carries no general account and could not be classified by one. What
        is left is journal-sourced, and its account says what it is.

        `by_account` is the mapping, passed in when a caller is classifying
        many lines so the configuration is read once rather than per line.
        """
        self.ensure_one()
        if by_account is None:
            by_account = self.env['construction.cost.element']._element_by_account(
                self.company_id or self.env.company)
        return by_account.get(self.general_account_id.id, UNCLASSIFIED)

    @api.model
    def _node_column(self):
        """The analytic column the Buildings and Zones plan is written in.

        Which column it is depends on the order the plans were created, so
        it is asked for rather than written down. It is x_plan4_id on this
        company's contracting database and there is no reason for it to be
        x_plan4_id on the next one.
        """
        return self.env['construction.cost.node']._analytic_column()

    def _apply_cost_node_column(self):
        column = self._node_column()
        for line in self:
            if not line.cost_node_id:
                continue
            account = line.cost_node_id.analytic_account_id
            if account and line[column] != account:
                super(AccountAnalyticLine, line).write({column: account.id})

    @api.onchange('cost_node_id')
    def _onchange_cost_node_id(self):
        self._apply_cost_node_column()

    @api.onchange('project_id')
    def _onchange_project_clears_node(self):
        """A node belongs to one project, so moving the line clears it."""
        for line in self:
            if line.cost_node_id.project_id != line.project_id:
                line.cost_node_id = False

    @api.constrains('cost_node_id', 'project_id')
    def _check_node_belongs_to_the_project(self):
        for line in self:
            node = line.cost_node_id
            if node and line.project_id and node.project_id != line.project_id:
                raise ValidationError(_(
                    "%(node)s عقدة تكلفة تابعة لـ%(owner)s، والسطر على "
                    "%(project)s. العقدة تتبع مشروعاً واحداً.",
                    node=node.display_name,
                    owner=node.project_id.display_name,
                    project=line.project_id.display_name))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines.filtered('cost_node_id')._apply_cost_node_column()
        return lines

    def write(self, vals):
        result = super().write(vals)
        if 'cost_node_id' in vals or 'unit_amount' in vals:
            self.filtered('cost_node_id')._apply_cost_node_column()
        return result
