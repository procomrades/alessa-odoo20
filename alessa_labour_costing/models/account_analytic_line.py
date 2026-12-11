from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class AccountAnalyticLine(models.Model):
    """A timesheet line that says which part of the building it was worked on.

    The node's actual cost already reads every analytic line whose Buildings
    and Zones column points at its account - that is how a purchase line and
    a journal line reach it. A timesheet IS an analytic line, so nothing new
    is needed to make labour roll up: the line only has to carry the node in
    that column.

    Which column it is depends on the order the plans were created, so it is
    asked for rather than written down. It is x_plan4_id on this company's
    contracting database and there is no reason for it to be x_plan4_id on
    the next one.
    """
    _inherit = 'account.analytic.line'

    cost_node_id = fields.Many2one(
        'construction.cost.node', string="عقدة التكلفة",
        index='btree_not_null',
        help="الجزء من المشروع الذي صُرفت عليه هذه الساعات: مبنى، أو محور، "
             "أو دور، أو قسم.")
    labour_cost_kwd = fields.Monetary(
        string="تكلفة العمالة", compute='_compute_labour_cost_kwd',
        currency_field='currency_id',
        help="الساعات في سعر ساعة العامل بالموقع. وهي نفس المبلغ المحمّل "
             "على الحساب التحليلي، موجَبةً للقراءة.")
    site_trade = fields.Selection(
        related='employee_id.site_trade', string="المهنة", store=True,
        groups="hr.group_hr_user")
    daily_labour_id = fields.Many2one(
        'construction.daily.labour', string="كشف العمالة", readonly=True,
        index='btree_not_null', ondelete='set null', copy=False,
        help="الكشف اليومي الذي كتب هذا السطر. السطر المكتوب بكشف يُرفع "
             "بإلغائه، فلا تبقى ساعات على العمل بعد إلغاء كشفها.")
    daily_labour_line_id = fields.Many2one(
        'construction.daily.labour.line', string="سطر الكشف", readonly=True,
        index='btree_not_null', ondelete='cascade', copy=False,
        help="سطر الكشف الذي كتب هذه الساعات. الكشف يقرأ تكلفته من هنا بعد "
             "الاعتماد، فلا يحمل رقماً ثانياً يحتاج تجميداً.")
    is_site_overtime = fields.Boolean(
        string="ساعات إضافية", readonly=True, copy=False,
        help="السطر مكتوب من خانة الساعات الإضافية في الكشف. العمل الإضافي "
             "يُسعَّر بمعامل، وهذا ما يميّز سطره عن سطر الدوام العادي.")

    def _overtime_multiplier(self):
        """What an overtime hour on this line is priced at. One, here.

        A hook, and deliberately not a rate: this module knows that a crew
        sheet records overtime hours, and it does not know Kuwaiti labour
        law. Article 64's three rates are read by alessa_labour_overtime_link,
        which depends on the module that does know them. Leaving the
        default at one keeps this module's costing unchanged when that one
        is not installed, rather than guessing a multiplier.
        """
        self.ensure_one()
        return 1.0

    @api.depends('unit_amount', 'employee_id.site_hourly_rate',
                 'employee_id.hourly_cost', 'is_site_overtime')
    def _compute_labour_cost_kwd(self):
        """What these hours cost, positive, for reading.

        The ledger carries the cost as a negative analytic amount, which is
        right - a node reports what it consumed - and unreadable on a crew
        sheet. This is the same figure the other way up, computed from the
        same rate the amount was computed from, so the two cannot drift.
        """
        for line in self:
            if not line.employee_id:
                line.labour_cost_kwd = 0.0
                continue
            rate = line.employee_id._site_rate()
            if line.is_site_overtime:
                rate *= line._overtime_multiplier()
            line.labour_cost_kwd = line.unit_amount * rate

    def _hourly_cost(self):
        """The site rate, where there is one.

        This is the one place the rate enters the system. Odoo computes a
        timesheet's analytic amount as -unit_amount * _hourly_cost(), so
        overriding here leaves the amount, the node's actual, the project's
        cost and every report built on them to Odoo's own machinery. The
        alternative - computing our own figure and writing amount ourselves
        - would be a second way of valuing the same hour, and two ways of
        valuing one hour eventually disagree.
        """
        self.ensure_one()
        if self.employee_id.sudo().site_hourly_rate:
            rate = self.employee_id.sudo().site_hourly_rate
        else:
            rate = super()._hourly_cost()
        if self.is_site_overtime:
            rate *= self._overtime_multiplier()
        return rate

    # ------------------------------------------------------------------
    # carrying the node into the column the rollup reads
    # ------------------------------------------------------------------
    @api.model
    def _labour_node_column(self):
        return self.env['construction.cost.node']._analytic_column()

    def _apply_cost_node_column(self):
        column = self._labour_node_column()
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
