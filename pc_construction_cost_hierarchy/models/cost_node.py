from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

NODE_TYPES = [
    ('building', "Building"),
    ('zone', "Zone / Area"),
    ('floor', "Floor"),
    ('section', "Section"),
    ('phase', "Phase"),
]


class ConstructionCostNode(models.Model):
    """A cost object under a project: a building, a zone, a floor, a section.

    Each node owns an analytic account in the Buildings & Zones plan, so a cost
    can carry its project and its building at the same time.
    """
    _name = 'construction.cost.node'
    _description = "Project Cost Node"
    _inherit = ['mail.thread']
    _parent_store = True
    _parent_name = 'parent_id'
    _order = 'complete_name'
    _rec_name = 'complete_name'

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(tracking=True, help="Short reference, e.g. B1 or L03.")
    complete_name = fields.Char(compute='_compute_complete_name', store=True,
                                recursive=True, string="Cost Node")
    node_type = fields.Selection(NODE_TYPES, required=True, default='building',
                                 tracking=True)
    project_id = fields.Many2one('project.project', required=True, tracking=True,
                                 ondelete='cascade')
    company_id = fields.Many2one(related='project_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    parent_id = fields.Many2one('construction.cost.node', string="Parent",
                                ondelete='cascade', index=True, tracking=True)
    parent_path = fields.Char(index='btree')
    child_ids = fields.One2many('construction.cost.node', 'parent_id',
                                string="Children")
    child_count = fields.Integer(compute='_compute_child_count')
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    note = fields.Text()

    analytic_account_id = fields.Many2one(
        'account.analytic.account', string="Analytic Account", readonly=True,
        copy=False, ondelete='restrict',
        help="Created automatically in the Buildings & Zones plan.")

    budget_line_ids = fields.One2many('construction.cost.node.budget', 'node_id')
    budget_own = fields.Monetary(compute='_compute_figures',
                                 string="Budget (this node)")
    budget_total = fields.Monetary(compute='_compute_figures', recursive=True,
                                   string="Budget (incl. children)")
    actual_own = fields.Monetary(compute='_compute_figures',
                                 string="Actual (this node)")
    actual_total = fields.Monetary(compute='_compute_figures', recursive=True,
                                   string="Actual (incl. children)")
    variance = fields.Monetary(compute='_compute_figures', recursive=True,
                               search='_search_variance',
                               help="Budget less actual. Negative is an overrun.")
    consumed_percent = fields.Float(compute='_compute_figures', recursive=True,
                                    string="Consumed %")

    _unique_code = models.Constraint(
        'unique(project_id, code)',
        "That cost node code is already used on this project.")

    # ------------------------------------------------------------------
    @api.depends('name', 'code', 'parent_id.complete_name')
    def _compute_complete_name(self):
        for node in self:
            label = f"[{node.code}] {node.name}" if node.code else node.name
            node.complete_name = (f"{node.parent_id.complete_name} / {label}"
                                  if node.parent_id else label)

    @api.depends('child_ids')
    def _compute_child_count(self):
        for node in self:
            node.child_count = len(node.child_ids)

    def _analytic_column(self):
        """The analytic line column that carries this plan.

        Odoo writes one analytic line per plan, each with the full amount in
        its own column; a second-plan account never lands in account_id.
        """
        plan = self._buildings_plan()
        return plan.root_id._column_name()

    def _budget_lines_in_force(self):
        """The lines that make up this node's budget right now.

        The version in force if the project has one, otherwise the lines that
        predate versions. Never both: that is what double counted.
        """
        self.ensure_one()
        effective = self.env['construction.budget.version'].sudo().search(
            [('project_id', '=', self.project_id.id),
             ('state', '=', 'approved')], limit=1)
        if effective:
            return self.budget_line_ids.filtered(
                lambda l: l.version_id == effective)
        return self.budget_line_ids.filtered(lambda l: not l.version_id)

    actual_material = fields.Monetary(
        compute='_compute_element_figures', string="فعلي المواد",
        help="ما صُرف على هذه العقدة من مواد، من نفس السطور التحليلية التي "
             "يقرأها الفعلي الكلي.")
    actual_subcontract = fields.Monetary(
        compute='_compute_element_figures', string="فعلي مقاولي الباطن")
    actual_other = fields.Monetary(
        compute='_compute_element_figures', string="فعلي غير مصنَّف",
        help="ما وصل إلى العقدة بحساب غير مربوط بعنصر تكلفة. يُعرض ولا "
             "يُسقَط: تفصيلٌ لا تُجمع أجزاؤه إلى إجماليه لا يُصدَّق، "
             "والصحيح أن تُظهر غير المصنَّف لا أن تخفيه.")

    def _actuals_by_element(self):
        """{element: amount spent} for this node, every line counted once.

        The one place the division is made. Each of the module-specific
        figures - material and subcontract here, labour in
        pc_construction_labour, equipment in pc_construction_equipment - reads
        its own key out of this, so they cannot disagree with each other or
        add up to more than the total they sit beside.

        Read with sudo for the same reason actual_own is: what a building
        cost is a fact about the company.
        """
        self.ensure_one()
        if not self.analytic_account_id:
            return {}
        company = self.company_id or self.env.company
        AL = self.env['account.analytic.line'].sudo()
        by_account = self.env['construction.cost.element']._element_by_account(
            company)
        lines = AL.search([
            (AL._node_column(), '=', self.analytic_account_id.id),
        ])
        totals = {}
        for line in lines:
            # costs are negative on an analytic line; a node reports what it
            # consumed, so income on the node is not netted off its cost
            if line.amount >= 0:
                continue
            element = line._cost_element(by_account=by_account)
            totals[element] = totals.get(element, 0.0) - line.amount
        return totals

    @api.depends('analytic_account_id', 'actual_own')
    def _compute_element_figures(self):
        for node in self:
            totals = node._actuals_by_element()
            node.actual_material = totals.get('material', 0.0)
            node.actual_subcontract = totals.get('subcontract', 0.0)
            # Everything the nine do not name, including the elements that
            # have no field of their own yet - tools, consumables, services,
            # general, indirect. Named "unclassified" on the screen because
            # that is what a reader needs to know about it.
            named = ('material', 'subcontract', 'labour', 'equipment')
            node.actual_other = sum(
                amount for element, amount in totals.items()
                if element not in named)

    @api.depends('budget_line_ids.amount', 'budget_line_ids.version_id.state', 'analytic_account_id',
                 'child_ids.budget_total', 'child_ids.actual_total')
    def _compute_figures(self):
        AL = self.env['account.analytic.line'].sudo()
        column = self._analytic_column()
        for node in self:
            # A version restates the whole budget; it is not an increment.
            # So once a project has one in force, that version IS the budget,
            # and the lines that predate versions stop counting - adding both
            # turned a revision from 226,000 to 230,000 into 456,000.
            #
            # A project with no version in force still reads its pre-version
            # lines, so nothing existing changed and no approval was invented
            # for them.
            counted = node._budget_lines_in_force()
            node.budget_own = sum(counted.mapped('amount'))
            if node.analytic_account_id:
                amounts = AL.search([
                    (column, '=', node.analytic_account_id.id),
                ]).mapped('amount')
                # analytic costs are negative; a node reports what it consumed
                node.actual_own = -sum(a for a in amounts if a < 0)
            else:
                node.actual_own = 0.0
            node.budget_total = node.budget_own + sum(
                node.child_ids.mapped('budget_total'))
            node.actual_total = node.actual_own + sum(
                node.child_ids.mapped('actual_total'))
            node.variance = node.budget_total - node.actual_total
            node.consumed_percent = (
                node.actual_total / node.budget_total * 100.0
                if node.budget_total else 0.0)

    def _search_variance(self, operator, value):
        """Make "over budget" searchable.

        variance rolls up through children, so it cannot be computed in SQL.
        The node tree is small, so evaluating it in Python is honest and fast
        enough, and it keeps the filter available in the search view.
        """
        if operator not in ('<', '<=', '>', '>=', '=', '!='):
            raise UserError(_("Unsupported comparison on Variance."))
        import operator as _op
        compare = {'<': _op.lt, '<=': _op.le, '>': _op.gt,
                   '>=': _op.ge, '=': _op.eq, '!=': _op.ne}[operator]
        matching = self.search([]).filtered(lambda n: compare(n.variance, value))
        return [('id', 'in', matching.ids)]

    # ------------------------------------------------------------------
    @api.constrains('parent_id')
    def _check_no_cycle(self):
        # Odoo 20 renamed _check_recursion and inverted its meaning
        if self._has_cycle():
            raise ValidationError(_("A cost node cannot be its own ancestor."))

    @api.constrains('parent_id', 'project_id')
    def _check_same_project(self):
        for node in self:
            if node.parent_id and node.parent_id.project_id != node.project_id:
                raise ValidationError(_(
                    "%(child)s belongs to %(a)s but its parent belongs to "
                    "%(b)s. A hierarchy cannot span projects.",
                    child=node.name, a=node.project_id.display_name,
                    b=node.parent_id.project_id.display_name))

    # ------------------------------------------------------------------
    def _buildings_plan(self):
        plan = self.env.ref('pc_construction_cost_hierarchy.plan_buildings',
                            raise_if_not_found=False)
        if not plan:
            raise UserError(_(
                "The Buildings & Zones analytic plan is missing. Reinstall the "
                "module or recreate the plan."))
        return plan

    def _prepare_analytic_values(self):
        self.ensure_one()
        return {
            'name': f"{self.project_id.display_name} / {self.complete_name}",
            'plan_id': self._buildings_plan().id,
            'company_id': self.company_id.id or False,
        }

    @api.model_create_multi
    def create(self, vals_list):
        nodes = super().create(vals_list)
        for node in nodes:
            if not node.analytic_account_id:
                node.analytic_account_id = self.env['account.analytic.account'].sudo().create(
                    node._prepare_analytic_values())
        return nodes

    def write(self, vals):
        res = super().write(vals)
        if {'name', 'code', 'parent_id', 'project_id'} & set(vals):
            for node in self.filtered('analytic_account_id'):
                node.analytic_account_id.sudo().name = (
                    f"{node.project_id.display_name} / {node.complete_name}")
        return res

    def unlink(self):
        column = self._analytic_column()
        used = self.filtered(
            lambda n: n.analytic_account_id and self.env[
                'account.analytic.line'].sudo().search_count(
                    [(column, '=', n.analytic_account_id.id)]))
        if used:
            raise UserError(_(
                "%s already carries cost and cannot be deleted. Archive it "
                "instead.", ", ".join(used.mapped('complete_name'))))
        accounts = self.analytic_account_id
        res = super().unlink()
        accounts.sudo().unlink()
        return res

    # ------------------------------------------------------------------
    def action_view_costs(self):
        self.ensure_one()
        nodes = self.search([('id', 'child_of', self.id)])
        return {
            'type': 'ir.actions.act_window',
            'name': _("Costs on %s", self.complete_name),
            'res_model': 'account.analytic.line',
            'view_mode': 'list,form',
            'domain': [(self._analytic_column(), 'in',
                        nodes.analytic_account_id.ids)],
        }

    def action_add_child(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("New node under %s", self.complete_name),
            'res_model': 'construction.cost.node',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_parent_id': self.id,
                'default_project_id': self.project_id.id,
            },
        }
