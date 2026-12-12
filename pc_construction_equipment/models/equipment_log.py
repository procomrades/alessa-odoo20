"""كشف تشغيل المعدات اليومي - one day, one node, the plant that worked on it.

Built the way the crew sheet is, and for the same reason: a site engineer
has five machines in front of him and one zone to book them to, and typing
five analytic lines with the project, the node and the date retyped each
time is how plant stops being recorded by the third week.

The sheet is the entry screen; the analytic lines are what the system
costs. Confirming writes one line per machine, and those lines reach the
cost node through the column its rollup reads, so every report downstream
sees the cost without knowing this module exists.
"""
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import (float_compare, float_is_zero, float_round,
                        formatLang)

UNNUMBERED = ('/', 'New', "جديد")


class ConstructionEquipmentLog(models.Model):
    _name = 'construction.equipment.log'
    _description = "Daily Equipment Deployment Sheet"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, readonly=True,
                       default=lambda s: _("جديد"), tracking=True,
                       string="الرقم")
    date = fields.Date(required=True, default=fields.Date.context_today,
                       tracking=True, string="التاريخ")
    project_id = fields.Many2one('project.project', required=True,
                                 tracking=True, string="المشروع")
    cost_node_id = fields.Many2one(
        'construction.cost.node', tracking=True, string="عقدة التكلفة",
        domain="[('project_id', '=', project_id)]",
        help="الجزء الذي عملت عليه المعدات في هذا اليوم. يُطبّق على كل "
             "سطور الكشف، ويجوز لسطر أن يخالفه.")
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company,
                                 string="الشركة")
    currency_id = fields.Many2one(related='company_id.currency_id')
    note = fields.Text(string="ملاحظات")

    line_ids = fields.One2many('construction.equipment.log.line', 'log_id',
                              string="المعدات")
    analytic_line_ids = fields.One2many(
        'account.analytic.line', 'equipment_log_id', readonly=True,
        string="السطور التحليلية")

    state = fields.Selection(
        [('draft', "مسوّدة"), ('confirmed', "مُعتمد"), ('cancel', "ملغى")],
        default='draft', required=True, tracking=True, copy=False,
        string="الحالة")

    machine_count = fields.Integer(compute='_compute_totals',
                                   string="عدد المعدات")
    total_hours = fields.Float(compute='_compute_totals', digits='Product Unit',
                               string="إجمالي الساعات")
    total_days = fields.Float(compute='_compute_totals', digits='Product Unit',
                              string="إجمالي الأيام")
    total_cost = fields.Monetary(compute='_compute_totals',
                                 string="إجمالي التكلفة")
    owned_cost = fields.Monetary(compute='_compute_totals',
                                 string="تكلفة المملوكة")
    rented_cost = fields.Monetary(compute='_compute_totals',
                                  string="تكلفة المستأجرة")
    analytic_line_count = fields.Integer(compute='_compute_totals',
                                        string="عدد السطور التحليلية")

    confirm_blockers = fields.Html(
        compute='_compute_confirm_blockers', string="ما يمنع الاعتماد",
        help="ما يرفضه الاعتماد، مقروءاً من المصدر نفسه الذي يرفع منه الرفض.")

    @api.depends('line_ids.quantity_used', 'line_ids.total_cost',
                 'line_ids.billing_basis', 'line_ids.ownership',
                 'analytic_line_ids')
    def _compute_totals(self):
        for log in self:
            lines = log.line_ids
            log.machine_count = len(lines)
            log.total_hours = sum(lines.filtered(
                lambda l: l.billing_basis == 'hourly')
                .mapped('quantity_used'))
            log.total_days = sum(lines.filtered(
                lambda l: l.billing_basis == 'daily')
                .mapped('quantity_used'))
            log.total_cost = sum(lines.mapped('total_cost'))
            log.owned_cost = sum(lines.filtered(
                lambda l: l.ownership == 'owned').mapped('total_cost'))
            log.rented_cost = sum(lines.filtered(
                lambda l: l.ownership == 'rented').mapped('total_cost'))
            log.analytic_line_count = len(log.analytic_line_ids)

    @api.depends('state', 'line_ids.quantity_used', 'line_ids.equipment_id',
                 'cost_node_id', 'project_id', 'date')
    def _compute_confirm_blockers(self):
        for log in self:
            blockers = log._confirm_blockers() if log.state == 'draft' else []
            log.confirm_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    # ------------------------------------------------------------------
    def _confirm_blockers(self):
        """Everything that will refuse this sheet, in plain words."""
        self.ensure_one()
        blockers = []
        if not self.line_ids:
            blockers.append(_("لا معدات في الكشف."))
        if not self.cost_node_id and not all(
                line.cost_node_id for line in self.line_ids):
            blockers.append(_(
                "لا عقدة تكلفة، لا في الكشف ولا في كل سطوره. التكلفة "
                "ستُحمَّل على المشروع دون أن يُعرف على أي جزء منه."))

        empty = self.line_ids.filtered(
            lambda l: float_is_zero(l.quantity_used, precision_digits=2))
        if empty:
            blockers.append(_(
                "%(count)s من المعدات بلا كمية تشغيل: %(names)s.",
                count=len(empty),
                names="، ".join(empty.mapped('equipment_id.display_name')[:5])))

        unpriced = self.line_ids.filtered(
            lambda l: l.equipment_id and not l.equipment_id._is_priced())
        if unpriced:
            blockers.append(_(
                "%(count)s من المعدات بلا سعر: %(names)s. تشغيلها "
                "سيُحمَّل بصفر، فيظهر الجزء أرخص مما هو.",
                count=len(unpriced),
                names="، ".join(
                    unpriced.mapped('equipment_id.display_name')[:5])))

        off_duty = self.line_ids.filtered(
            lambda l: l.equipment_id.state in ('maintenance', 'retired'))
        if off_duty:
            blockers.append(_(
                "%(count)s من المعدات مسجَّلة في الصيانة أو خارج الخدمة: "
                "%(names)s. إن كانت عملت فعلاً فصحّح حالتها في السجل أولاً.",
                count=len(off_duty),
                names="، ".join(
                    off_duty.mapped('equipment_id.display_name')[:5])))

        blockers.extend(self._double_booking_blockers())
        return blockers

    def _double_booking_blockers(self):
        """A machine billed by the day cannot be on two sheets for one day.

        Hours divide across zones: four on the raft and four on the ground
        floor is one working day correctly split. A day does not divide -
        booking the same machine as a full day on two nodes charges the job
        two days for one, and the plant cost then exceeds the hire invoice
        with nothing on either sheet looking wrong.

        Read with sudo: whether a machine was already booked that day is a
        fact about the company, and a guard that answers "not booked"
        because this reader cannot see the other project's sheet is worse
        than no guard.
        """
        self.ensure_one()
        said = []
        daily = self.line_ids.filtered(
            lambda l: l.billing_basis == 'daily' and l.equipment_id)
        if not (daily and self.date):
            return said
        others = self.env['construction.equipment.log.line'].sudo().search([
            ('equipment_id', 'in', daily.mapped('equipment_id').ids),
            ('log_id.date', '=', self.date),
            ('log_id.state', '=', 'confirmed'),
            ('log_id', '!=', self.id),
        ])
        for line in daily:
            clash = others.filtered(
                lambda o: o.equipment_id == line.equipment_id)
            if clash:
                said.append(_(
                    "%(name)s محسوبة باليوم، ومُسجَّلة في %(date)s على "
                    "%(sheets)s. اليوم لا يُجزَّأ، فتسجيله مرتين يُحمّل "
                    "العمل يومين عن يوم.",
                    name=line.equipment_id.display_name, date=self.date,
                    sheets="، ".join(clash.mapped('log_id.name'))))
        return said

    def _warnings(self):
        """Said, not refused: worth reading before pressing."""
        self.ensure_one()
        said = []
        overlong = self.line_ids.filtered(
            lambda l: l.billing_basis == 'hourly'
            and float_compare(l.quantity_used, 24.0, precision_digits=2) > 0)
        for line in overlong:
            said.append(_(
                "%(name)s مُسجَّل لها %(hours)s ساعة في يوم واحد.",
                name=line.equipment_id.display_name,
                hours=line.quantity_used))
        if self.rented_cost:
            said.append(_(
                "%(amount)s منها إيجار خارجي، يُطابَق بفواتير المورّدين.",
                amount=formatLang(self.env, self.rented_cost,
                                  currency_obj=self.currency_id)))
        return said

    @api.constrains('date')
    def _check_date_not_ahead(self):
        today = fields.Date.context_today(self)
        for log in self:
            if log.date and log.date > today:
                raise ValidationError(_(
                    "كشف التشغيل يُكتب عن يوم مضى أو عن اليوم، لا عن "
                    "%(date)s.", date=log.date))

    @api.constrains('cost_node_id', 'project_id')
    def _check_node_belongs_to_the_project(self):
        for log in self:
            node = log.cost_node_id
            if node and log.project_id and node.project_id != log.project_id:
                raise ValidationError(_(
                    "%(node)s عقدة تكلفة تابعة لـ%(owner)s، والكشف على "
                    "%(project)s.",
                    node=node.display_name,
                    owner=node.project_id.display_name,
                    project=log.project_id.display_name))

    # ------------------------------------------------------------------
    def action_confirm(self):
        """Write the analytic lines this sheet stands for."""
        for log in self:
            if log.state != 'draft':
                raise UserError(_("%s ليس مسوّدة.", log.name))
            blockers = log._confirm_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s لا يُعتمد:\n\n%(blockers)s",
                    name=log.name,
                    blockers="\n".join("• %s" % b for b in blockers)))
            if not log.name or log.name in UNNUMBERED:
                log.name = self.env['ir.sequence'].next_by_code(
                    'construction.equipment.log') or _("جديد")
            log.line_ids._write_analytic_lines()
            log.state = 'confirmed'
            log.message_post(body=_(
                "اعتُمد: %(count)s معدة، %(cost)s، منها %(rented)s إيجاراً.",
                count=log.machine_count,
                cost=formatLang(self.env, log.total_cost,
                                currency_obj=log.currency_id),
                rented=formatLang(self.env, log.rented_cost,
                                  currency_obj=log.currency_id)))

    def action_cancel(self):
        """Cancel the sheet, and take its cost off the job with it.

        A cancelled sheet whose cost stays on the node is the fault this
        codebase keeps finding: the document says it never happened and the
        figure says otherwise. The lines were written by the confirmation
        and carry its mark, so they are this sheet's to remove.
        """
        for log in self:
            if log.state == 'cancel':
                continue
            posted = log.analytic_line_ids.filtered('move_line_id')
            if posted:
                raise UserError(_(
                    "%(count)s من سطور الكشف مرتبطة بقيود محاسبية، فلا "
                    "يرفعها الإلغاء.", count=len(posted)))
            log.analytic_line_ids.unlink()
            log.state = 'cancel'
            log.message_post(body=_("أُلغي الكشف وأُزيلت تكلفته."))

    def action_draft(self):
        for log in self:
            if log.analytic_line_ids:
                raise UserError(_(
                    "%(name)s كتب %(count)s سطراً تحليلياً. ألغِ الكشف - "
                    "فيرفعها - ثم انسخه إن احتجت تصحيحه.",
                    name=log.name, count=len(log.analytic_line_ids)))
            log.state = 'draft'

    def action_view_analytic_lines(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("السطور التحليلية"),
            'res_model': 'account.analytic.line',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.analytic_line_ids.ids)],
        }


class ConstructionEquipmentLogLine(models.Model):
    _name = 'construction.equipment.log.line'
    _description = "Daily Equipment Deployment Line"
    _order = 'log_id, sequence, id'

    log_id = fields.Many2one('construction.equipment.log', required=True,
                             ondelete='cascade', index=True, string="الكشف")
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(related='log_id.company_id', store=True)
    currency_id = fields.Many2one(related='log_id.currency_id')
    state = fields.Selection(related='log_id.state', store=True)
    date = fields.Date(related='log_id.date', store=True)

    equipment_id = fields.Many2one(
        'construction.equipment', required=True, string="المعدة",
        domain="[('state', '!=', 'retired')]")
    ownership = fields.Selection(
        related='equipment_id.ownership', store=True, readonly=True,
        string="الملكية")
    billing_basis = fields.Selection(
        related='equipment_id.billing_basis', store=True, readonly=True,
        string="أساس الحساب")
    supplier_id = fields.Many2one(related='equipment_id.supplier_id',
                                  store=True, string="المورّد")
    operator_id = fields.Many2one(
        'hr.employee', string="المشغّل",
        help="من شغّلها في هذا اليوم. للمعرفة لا للتكلفة: ساعاته تُحمَّل "
             "من كشف العمالة، ولو حُمّلت من هنا لحُسبت مرتين.")
    quantity_used = fields.Float(
        string="الكمية", digits='Product Unit', default=1.0,
        help="ساعات أو أيام، بحسب أساس حساب المعدة.")
    rate_applied = fields.Monetary(
        compute='_compute_rate_and_cost', store=True, string="السعر المطبّق")
    total_cost = fields.Monetary(
        compute='_compute_rate_and_cost', store=True, string="التكلفة")
    analytic_line_id = fields.Many2one(
        'account.analytic.line', readonly=True, copy=False,
        index='btree_not_null', ondelete='set null',
        string="السطر التحليلي")
    cost_node_id = fields.Many2one(
        'construction.cost.node', string="عقدة التكلفة",
        help="تُترك فارغة فتتبع عقدة الكشف. وتُملأ حين تنتقل المعدة إلى "
             "جزء آخر في اليوم نفسه.")
    notes = fields.Char(string="ملاحظة")

    _unique_equipment_per_log = models.Constraint(
        'unique(log_id, equipment_id)',
        "المعدة مُسجَّلة مرتين في الكشف نفسه.")

    @api.depends('equipment_id.internal_rate', 'equipment_id.rental_rate',
                 'equipment_id.ownership', 'quantity_used',
                 'analytic_line_id.amount', 'analytic_line_id.unit_amount')
    def _compute_rate_and_cost(self):
        """Priced from the register while drafting, from the line after.

        A confirmed sheet must keep the rate it was costed at - a hire
        renegotiated in March does not re-price February - and the obvious
        way to do that, a guard that skips confirmed records, is wrong: a
        stored compute that assigns nothing leaves the field unassigned and
        Odoo writes 0.000, so the frozen figure becomes zero the next time
        anything retriggers the recompute.

        So after confirmation the figure is read off the analytic line this
        row wrote. That line is what the job is actually costed from, so
        the sheet agrees with the ledger by construction rather than by a
        second calculation somebody has to keep frozen in step.
        """
        for line in self:
            rounding = line.currency_id.rounding or 0.001
            written = line.analytic_line_id
            if written:
                cost = -written.amount if written.amount < 0 else 0.0
                quantity = written.unit_amount
                line.total_cost = float_round(cost,
                                              precision_rounding=rounding)
                line.rate_applied = (cost / quantity) if quantity else 0.0
            else:
                rate = (line.equipment_id._unit_rate()
                        if line.equipment_id else 0.0)
                line.rate_applied = rate
                line.total_cost = float_round(
                    line.quantity_used * rate, precision_rounding=rounding)

    @api.constrains('quantity_used')
    def _check_quantity_is_not_negative(self):
        for line in self:
            if float_compare(line.quantity_used, 0.0,
                             precision_digits=2) < 0:
                raise ValidationError(_("كمية التشغيل لا تكون سالبة."))

    @api.onchange('log_id', 'equipment_id')
    def _onchange_default_operator(self):
        for line in self:
            if line.equipment_id and not line.operator_id:
                line.operator_id = line.equipment_id.operator_id

    def _node_for_line(self):
        self.ensure_one()
        return self.cost_node_id or self.log_id.cost_node_id

    def _write_analytic_lines(self):
        """One analytic line per machine, carrying the node.

        Deliberately not a timesheet and deliberately carrying no
        employee_id. A cost node reads its labour actual by whether an
        employee is on the analytic line, so an operator written here would
        make one hour of plant count as labour and as equipment both, and a
        node's breakdown would sum to more than its own total. The operator
        is on the deployment line, where it is information rather than
        cost; his hours are charged by the crew sheet.

        The amount is written directly, negative, because there is no Odoo
        machinery that values an equipment hour - unlike a timesheet, where
        overriding _hourly_cost() is the right place and computing our own
        amount would be a second way of valuing one hour.

        And the line carries no project_id either, which looks like an
        omission and is not. hr_timesheet treats ANY analytic line with a
        project on it as a timesheet and refuses to create one without an
        employee - so a project_id here would force the operator onto the
        line, which is the double count above, or refuse the sheet
        outright. The project is carried analytically instead: its own
        account in its own plan's column, beside the node's in the
        Buildings column. That is what Odoo's multi-plan analytic is for,
        and it is what the project's cost reports read.
        """
        AL = self.env['account.analytic.line']
        node_column = AL._node_column()
        values = []
        for line in self:
            log = line.log_id
            node = line._node_for_line()
            rounding = line.currency_id.rounding or 0.001
            rate = (line.equipment_id._unit_rate()
                    if line.equipment_id else 0.0)
            cost = float_round(line.quantity_used * rate,
                              precision_rounding=rounding)
            entry = {
                'name': line._analytic_name(),
                'date': log.date,
                'company_id': log.company_id.id,
                'unit_amount': line.quantity_used,
                'amount': -cost,
                'cost_node_id': node.id if node else False,
                'equipment_log_id': log.id,
                'equipment_log_line_id': line.id,
                'equipment_id': line.equipment_id.id,
            }
            account = log.project_id.account_id
            if account:
                column = account.plan_id.root_id._column_name()
                # Never over the node's own column: if the project's
                # account and the node's share a plan, one of the two
                # would silently replace the other.
                if column != node_column:
                    entry[column] = account.id
            values.append(entry)
        written = AL.create(values) if values else AL
        for line, analytic in zip(self, written):
            line.analytic_line_id = analytic
        return written

    def _analytic_name(self):
        self.ensure_one()
        unit = (_("ساعة") if self.billing_basis == 'hourly' else _("يوم"))
        return _("%(name)s - %(qty)s %(unit)s",
                 name=self.equipment_id.display_name,
                 qty=self.quantity_used, unit=unit)
