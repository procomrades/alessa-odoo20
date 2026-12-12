from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import (float_compare, float_is_zero, float_round,
                        formatLang)

# A record that has not drawn its sequence yet carries a placeholder, and
# the check for it must not depend on anybody's language.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionDailyLabour(models.Model):
    """كشف عمالة الموقع اليومي - one crew, one node, one day.

    A timekeeper writes a sheet, not timesheets. He has fourteen men in
    front of him and one pour to book them to, and entering fourteen
    separate timesheet lines - each needing the project, the task, the node
    and the date retyped - is how hours stop being recorded by the third
    week.

    The sheet is the entry screen; the timesheet lines are still what the
    system costs. Confirming writes one analytic line per crew member, and
    those lines are ordinary timesheets: they value themselves through
    Odoo's own computation, they reach the cost node through the column its
    rollup reads, and every report downstream sees them without knowing this
    module exists.
    """
    _name = 'construction.daily.labour'
    _description = "Daily Site Labour Sheet"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("جديد"),
                       readonly=True, tracking=True)
    date = fields.Date(required=True, default=fields.Date.context_today,
                       tracking=True, string="التاريخ")
    project_id = fields.Many2one('project.project', required=True,
                                 tracking=True, string="المشروع")
    cost_node_id = fields.Many2one(
        'construction.cost.node', tracking=True, string="عقدة التكلفة",
        domain="[('project_id', '=', project_id)]",
        help="الجزء الذي عملت عليه هذه العمالة اليوم. يُطبّق على كل سطور "
             "الكشف، ويجوز لسطر أن يخالفه.")
    task_id = fields.Many2one(
        'project.task', string="المهمة", tracking=True,
        domain="[('project_id', '=', project_id)]",
        help="المهمة التي تُحمَّل عليها الساعات. تُشترط لأن الجدول الزمني في "
             "أودو يُسجّل على مهمة.")
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    note = fields.Text(string="ملاحظات")

    line_ids = fields.One2many('construction.daily.labour.line', 'sheet_id',
                               string="العمالة")
    timesheet_ids = fields.One2many(
        'account.analytic.line', 'daily_labour_id', readonly=True,
        string="سطور الجدول الزمني")

    crew_count = fields.Integer(compute='_compute_totals', string="عدد العمالة")
    total_hours = fields.Float(compute='_compute_totals', string="إجمالي الساعات",
                               digits='Product Unit')
    # Shown beside the ordinary hours rather than added to them: the total
    # cost carries the overtime premium, so a total of hours that quietly
    # leaves the overtime hours out implies a rate nobody is paid.
    total_overtime_hours = fields.Float(
        compute='_compute_totals', string="إجمالي الساعات الإضافية",
        digits='Product Unit')
    total_cost = fields.Monetary(compute='_compute_totals',
                                 string="إجمالي التكلفة")
    timesheet_count = fields.Integer(compute='_compute_totals')

    state = fields.Selection(
        [('draft', "مسوّدة"), ('confirmed', "مُعتمد"), ('cancel', "ملغى")],
        default='draft', tracking=True, copy=False, string="الحالة")

    confirm_blockers = fields.Html(
        compute='_compute_confirm_blockers', string="ما يمنع الاعتماد",
        help="ما يرفضه الاعتماد، مقروءاً من المصدر نفسه الذي يرفع منه الرفض.")
    overtime_notes = fields.Html(
        compute='_compute_overtime_notes', string="ملاحظات العمل الإضافي",
        help="ما يُقال عن الساعات الإضافية في هذا الكشف: نوع اليوم، "
             "والمعامل الذي تُسعَّر به، وما تجاوز الحد القانوني.")

    @api.depends('line_ids.hours', 'line_ids.overtime_hours',
                 'line_ids.cost', 'timesheet_ids')
    def _compute_totals(self):
        for sheet in self:
            sheet.crew_count = len(sheet.line_ids)
            sheet.total_hours = sum(sheet.line_ids.mapped('hours'))
            sheet.total_overtime_hours = sum(
                sheet.line_ids.mapped('overtime_hours'))
            sheet.total_cost = sum(sheet.line_ids.mapped('cost'))
            sheet.timesheet_count = len(sheet.timesheet_ids)

    @api.depends('date', 'line_ids.employee_id', 'line_ids.overtime_hours')
    def _compute_overtime_notes(self):
        """Said before the sheet is confirmed, not after it is costed.

        Not a blocker: overtime above the ceiling happens on real sites,
        and a sheet that refuses to record what the gate log shows produces
        a payroll that disagrees with the gate log. It is said out loud.
        """
        for sheet in self:
            said = sheet._overtime_notes()
            sheet.overtime_notes = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % note for note in said)
                if said else False)

    def _overtime_notes(self):
        """Hook: what there is to say about this sheet's overtime.

        Nothing here. pc_construction_labour_overtime_link, which knows Article 64's
        rates and Article 69's ceiling, fills it.
        """
        self.ensure_one()
        return []

    @api.depends('state', 'line_ids.hours', 'line_ids.employee_id',
                 'task_id', 'project_id')
    def _compute_confirm_blockers(self):
        for sheet in self:
            blockers = sheet._confirm_blockers() if sheet.state == 'draft' else []
            sheet.confirm_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    def _confirm_blockers(self):
        """Everything that will refuse this sheet, in plain words.

        The screen and the refusal read this one list, so a timekeeper is
        never told after the press what he could have been told before it.
        """
        self.ensure_one()
        blockers = []
        if not self.line_ids:
            blockers.append(_("لا عمالة في الكشف."))
        if not self.task_id:
            blockers.append(_(
                "لا مهمة. الجدول الزمني في أودو يُسجّل على مهمة، فبغيرها لا "
                "تُحمَّل الساعات على شيء."))
        empty = self.line_ids.filtered(
            lambda l: float_is_zero(l.hours, precision_digits=2))
        if empty:
            blockers.append(_(
                "%(count)s من العمالة بلا ساعات: %(names)s.",
                count=len(empty),
                names="، ".join(empty.mapped('employee_id.name')[:5])))
        unpriced = self.line_ids.filtered(
            lambda l: l.employee_id and float_is_zero(
                l.rate, precision_rounding=l.currency_id.rounding or 0.001))
        if unpriced:
            blockers.append(_(
                "%(count)s من العمالة بلا سعر ساعة، لا بالموقع ولا في "
                "الموارد البشرية: %(names)s. ساعاتهم ستُحمَّل بصفر.",
                count=len(unpriced),
                names="، ".join(unpriced.mapped('employee_id.name')[:5])))
        return blockers

    @api.constrains('date')
    def _check_date_not_ahead(self):
        today = fields.Date.context_today(self)
        for sheet in self:
            if sheet.date and sheet.date > today:
                raise ValidationError(_(
                    "كشف العمالة يُكتب عن يوم مضى أو عن اليوم، لا عن "
                    "%(date)s.", date=sheet.date))

    def action_confirm(self):
        """Write the timesheets this sheet stands for."""
        for sheet in self:
            if sheet.state != 'draft':
                raise UserError(_("%s ليس مسوّدة.", sheet.name))
            blockers = sheet._confirm_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s لا يُعتمد:\n\n%(blockers)s",
                    name=sheet.name,
                    blockers="\n".join("• %s" % b for b in blockers)))
            if not sheet.name or sheet.name in UNNUMBERED:
                sheet.name = self.env['ir.sequence'].next_by_code(
                    'construction.daily.labour') or _("جديد")
            sheet.line_ids._write_timesheets()
            sheet.state = 'confirmed'
            sheet.message_post(body=_(
                "اعتُمد: %(count)s عاملاً، %(hours)s ساعة، %(cost)s.",
                count=sheet.crew_count, hours=sheet.total_hours,
                cost=formatLang(self.env, sheet.total_cost,
                                currency_obj=sheet.currency_id)))

    def action_cancel(self):
        """Cancel the sheet, and take its timesheets with it.

        A cancelled sheet whose hours stay on the job is the fault this
        codebase keeps finding: the document says it never happened and the
        cost says otherwise. The lines were written by the confirmation and
        carry its mark, so they are this sheet's to remove - and only while
        nothing else has claimed them.
        """
        for sheet in self:
            if sheet.state == 'cancel':
                continue
            held = sheet.timesheet_ids.filtered(
                lambda t: t.validated if 'validated' in t._fields else False)
            if held:
                raise UserError(_(
                    "%(count)s من سطور الجدول الزمني مُصدّقة، فلا يرفعها "
                    "الإلغاء. ارفع التصديق عنها أولاً.", count=len(held)))
            sheet.timesheet_ids.unlink()
            sheet.state = 'cancel'
            sheet.message_post(body=_("أُلغي الكشف وأُزيلت ساعاته."))

    def action_draft(self):
        for sheet in self:
            if sheet.timesheet_ids:
                raise UserError(_(
                    "%(name)s كتب %(count)s من سطور الجدول الزمني. ألغِ "
                    "الكشف - فيرفعها - ثم انسخه إن احتجت تصحيحه.",
                    name=sheet.name, count=len(sheet.timesheet_ids)))
            sheet.state = 'draft'

    def action_view_timesheets(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("سطور الجدول الزمني"),
            'res_model': 'account.analytic.line',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.timesheet_ids.ids)],
        }


class ConstructionDailyLabourLine(models.Model):
    _name = 'construction.daily.labour.line'
    _description = "Daily Site Labour Line"
    _order = 'sheet_id, sequence, id'

    sheet_id = fields.Many2one('construction.daily.labour', required=True,
                               ondelete='cascade')
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(related='sheet_id.company_id', store=True)
    currency_id = fields.Many2one(related='sheet_id.currency_id')
    state = fields.Selection(related='sheet_id.state', store=True)

    employee_id = fields.Many2one('hr.employee', required=True,
                                  string="العامل")
    site_trade = fields.Selection(related='employee_id.site_trade',
                                  string="المهنة", store=True, readonly=True)
    hours = fields.Float(string="الساعات", digits='Product Unit', default=8.0)
    overtime_hours = fields.Float(string="ساعات إضافية", digits='Product Unit')
    rate = fields.Monetary(compute='_compute_rate_and_cost', store=True,
                           string="سعر الساعة")
    cost = fields.Monetary(compute='_compute_rate_and_cost', store=True,
                           string="التكلفة")
    timesheet_ids = fields.One2many(
        'account.analytic.line', 'daily_labour_line_id', readonly=True,
        string="سطور الجدول الزمني")
    cost_node_id = fields.Many2one(
        'construction.cost.node', string="عقدة التكلفة",
        help="تُترك فارغة فتتبع عقدة الكشف. وتُملأ حين يعمل رجل من الطقم على "
             "جزء آخر في اليوم نفسه.")
    note = fields.Char(string="ملاحظة")

    _unique_employee_per_sheet = models.Constraint(
        'unique(sheet_id, employee_id)',
        "العامل مُسجَّل مرتين في الكشف نفسه.")

    @api.depends('employee_id.site_hourly_rate', 'employee_id.hourly_cost',
                 'hours', 'overtime_hours',
                 'timesheet_ids.amount', 'timesheet_ids.unit_amount')
    def _compute_rate_and_cost(self):
        """Priced from the employee while drafting, from the document after.

        A confirmed sheet must keep the rate it was costed at - a rise
        agreed in March does not re-price February's hours - and the
        obvious way to do that, a guard that skips confirmed records, is
        wrong twice over. A stored compute that assigns nothing leaves the
        field at zero on the next recompute, which is exactly what it did:
        raising the mason's rate after confirmation set his cost to 0.000.

        So the figure comes from the timesheets this line wrote. They
        already hold the amount Odoo computed at the moment of
        confirmation, and they are the records the job is actually costed
        from, so reading them makes the sheet agree with the ledger by
        construction rather than by a second calculation that has to be
        kept frozen in step.
        """
        for line in self:
            rounding = line.currency_id.rounding or 0.001
            posted = line.timesheet_ids
            if posted:
                hours = sum(posted.mapped('unit_amount'))
                cost = -sum(a for a in posted.mapped('amount') if a < 0)
                line.cost = float_round(cost, precision_rounding=rounding)
                line.rate = (cost / hours) if hours else 0.0
            else:
                rate = line.employee_id._site_rate() if line.employee_id else 0.0
                line.rate = rate
                # The overtime hour costs more than the ordinary one. Adding
                # the two sets of hours together and pricing them at one rate
                # - which is what this did - undercosts every rest day and
                # every Eid on the job. The multiplier is a hook: one here,
                # the Labour Law's 1.25 / 1.50 / 2.00 when
                # pc_construction_labour_overtime_link is installed.
                line.cost = float_round(
                    line.hours * rate
                    + line.overtime_hours * rate * line._overtime_multiplier(),
                    precision_rounding=rounding)

    @api.constrains('hours', 'overtime_hours')
    def _check_hours(self):
        for line in self:
            if float_compare(line.hours, 0.0, precision_digits=2) < 0:
                raise ValidationError(_("الساعات لا تكون سالبة."))
            if float_compare(line.overtime_hours, 0.0, precision_digits=2) < 0:
                raise ValidationError(_("الساعات الإضافية لا تكون سالبة."))
            worked = line.hours + line.overtime_hours
            if float_compare(worked, 24.0, precision_digits=2) > 0:
                raise ValidationError(_(
                    "%(name)s مُسجَّل له %(hours)s ساعة في يوم واحد.",
                    name=line.employee_id.display_name, hours=worked))

    def _overtime_multiplier(self):
        """What an overtime hour on this line is priced at. One, here.

        See the same hook on account.analytic.line: the rate belongs to the
        module that knows the law, not to the one that records the hours.
        """
        self.ensure_one()
        return 1.0

    def _node_for_line(self):
        self.ensure_one()
        return self.cost_node_id or self.sheet_id.cost_node_id

    def _write_timesheets(self):
        """One analytic line per crew member, as an ordinary timesheet.

        Overtime is a line of its own rather than hours added to the first:
        the site pays it differently and reads it separately, and a single
        line of twelve hours hides both facts.
        """
        AL = self.env['account.analytic.line']
        values = []
        for line in self:
            sheet = line.sheet_id
            node = line._node_for_line()
            common = {
                'date': sheet.date,
                'project_id': sheet.project_id.id,
                'task_id': sheet.task_id.id,
                'employee_id': line.employee_id.id,
                'company_id': sheet.company_id.id,
                'cost_node_id': node.id if node else False,
                'daily_labour_id': sheet.id,
                'daily_labour_line_id': line.id,
            }
            if not float_is_zero(line.hours, precision_digits=2):
                values.append(dict(
                    common, name=line.note or sheet.name,
                    unit_amount=line.hours))
            if not float_is_zero(line.overtime_hours, precision_digits=2):
                values.append(dict(
                    common,
                    name=_("%s - ساعات إضافية", line.note or sheet.name),
                    unit_amount=line.overtime_hours,
                    is_site_overtime=True))
        return AL.create(values) if values else AL
