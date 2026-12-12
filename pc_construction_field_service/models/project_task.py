import urllib.parse

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import formatLang

FSM_STATES = [
    ('draft', "New"),
    ('scheduled', "Scheduled"),
    ('dispatched', "Dispatched"),
    ('progress', "On Site"),
    ('done', "Completed"),
    ('cancel', "Cancelled"),
]


class ProjectTask(models.Model):
    _inherit = 'project.task'

    is_fsm = fields.Boolean(related='project_id.is_fsm', store=True)
    fsm_state = fields.Selection(FSM_STATES, default='draft', tracking=True,
                                 string="Visit Status", copy=False)
    fsm_type = fields.Selection([
        ('installation', "Installation"),
        ('repair', "Repair"),
        ('maintenance', "Preventive Maintenance"),
        ('inspection', "Inspection"),
        ('warranty', "Warranty Call"),
    ], string="Visit Type", tracking=True)
    fsm_site_partner_id = fields.Many2one(
        'res.partner', string="Site Address",
        help="Where the technician goes. Defaults to the customer.")
    fsm_scheduled_start = fields.Datetime(string="Scheduled Start", tracking=True)
    fsm_duration = fields.Float(string="Planned Duration (h)", default=2.0)
    fsm_sale_order_id = fields.Many2one(
        'sale.order', string="Source Order", readonly=True, copy=False,
        index='btree_not_null',
        help="The order this visit was raised from. Kept separately because "
             "project.task.sale_order_id only fills in on billable projects.")
    fsm_equipment_id = fields.Many2one(
        'maintenance.equipment', string="Equipment",
        help="Equipment this visit touches. A fault can be escalated to a "
             "maintenance request from here.")

    fsm_dispatched_uid = fields.Many2one('res.users', string="Dispatched by",
                                         readonly=True, copy=False)
    fsm_dispatched_on = fields.Datetime(readonly=True, copy=False)
    fsm_started_on = fields.Datetime(string="Arrived", readonly=True, copy=False)
    fsm_ended_on = fields.Datetime(string="Left", readonly=True, copy=False)
    fsm_time_on_site = fields.Float(compute='_compute_time_on_site', store=True,
                                    string="Time on Site (h)")

    fsm_worksheet_template_id = fields.Many2one('fsm.worksheet.template',
                                                string="Worksheet")
    fsm_worksheet_line_ids = fields.One2many('fsm.worksheet.line', 'task_id')
    fsm_worksheet_done = fields.Boolean(compute='_compute_worksheet_done')
    fsm_outstanding_count = fields.Integer(
        compute='_compute_worksheet_done', store=True,
        string="فحوص لم تُجَب")
    fsm_completion_blockers = fields.Html(
        compute='_compute_completion_blockers', string="ما يمنع الإنهاء")
    fsm_material_ids = fields.One2many('fsm.material.line', 'task_id')
    fsm_material_cost = fields.Monetary(compute='_compute_material_cost',
                                        currency_field='company_currency_id')
    company_currency_id = fields.Many2one(related='company_id.currency_id')

    fsm_signature = fields.Binary(string="Customer Signature", copy=False,
                                  attachment=True)
    fsm_signed_by = fields.Char(string="Signed by", copy=False)
    fsm_signed_on = fields.Datetime(readonly=True, copy=False)
    fsm_map_url = fields.Char(compute='_compute_map_url', string="Route")

    # ------------------------------------------------------------------
    @api.depends('fsm_started_on', 'fsm_ended_on')
    def _compute_time_on_site(self):
        for task in self:
            if task.fsm_started_on and task.fsm_ended_on:
                delta = task.fsm_ended_on - task.fsm_started_on
                task.fsm_time_on_site = delta.total_seconds() / 3600.0
            else:
                task.fsm_time_on_site = 0.0

    @api.depends('fsm_worksheet_line_ids.answer_done')
    def _compute_worksheet_done(self):
        for task in self:
            outstanding = task._fsm_outstanding_checks()
            task.fsm_worksheet_done = not outstanding
            task.fsm_outstanding_count = len(outstanding)

    def _fsm_outstanding_checks(self):
        """The required checks still unanswered.

        One source for the screen and for the refusal. This filter existed
        twice - here and inside the error that action_complete raises - and
        two copies of a rule are two answers: the day they drift, the
        technician is told the visit is ready and then refused.
        """
        self.ensure_one()
        return self.fsm_worksheet_line_ids.filtered(
            lambda l: l.required and not l.answer_done)

    def _fsm_completion_blockers(self):
        """Everything that will refuse this visit, in plain words.

        A technician standing in a customer's kitchen pressed Complete and
        learned then: the worksheet lives on another page of the form and
        the signature on a third. What stops the visit closing now says so
        before he presses it.
        """
        self.ensure_one()
        blockers = []
        outstanding = self._fsm_outstanding_checks()
        if outstanding:
            blockers.append(_(
                "%(count)s فحصاً إلزامياً لم يُجَب: %(items)s",
                count=len(outstanding),
                items="، ".join(outstanding.mapped('name')[:5])))
        if not self.fsm_signature:
            blockers.append(_(
                "لا توقيع من العميل. التوقيع هو إثبات أن الزيارة حدثت."))
        return blockers

    @api.depends('fsm_worksheet_line_ids.answer_done',
                 'fsm_worksheet_line_ids.required', 'fsm_signature',
                 'fsm_state')
    def _compute_completion_blockers(self):
        for task in self:
            blockers = task._fsm_completion_blockers() if task.is_fsm else []
            task.fsm_completion_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    @api.depends('fsm_material_ids.subtotal')
    def _compute_material_cost(self):
        for task in self:
            task.fsm_material_cost = sum(task.fsm_material_ids.mapped('subtotal'))

    @api.depends('fsm_site_partner_id', 'partner_id')
    def _compute_map_url(self):
        for task in self:
            partner = task.fsm_site_partner_id or task.partner_id
            parts = [partner.street, partner.street2, partner.city,
                     partner.state_id.name, partner.country_id.name]
            address = ", ".join(p for p in parts if p)
            task.fsm_map_url = (
                "https://www.google.com/maps/dir/?api=1&destination="
                + urllib.parse.quote(address) if address else False)

    # ------------------------------------------------------------------
    def _load_worksheet(self):
        for task in self:
            template = (task.fsm_worksheet_template_id
                        or task.project_id.fsm_worksheet_template_id)
            if not template or task.fsm_worksheet_line_ids:
                continue
            task.fsm_worksheet_template_id = template
            task.fsm_worksheet_line_ids = [
                (0, 0, {'name': line.name, 'sequence': line.sequence,
                        'answer_type': line.answer_type, 'required': line.required})
                for line in template.line_ids
            ]

    def action_schedule(self):
        for task in self:
            if not task.fsm_scheduled_start:
                raise UserError(_(
                    "%s has no scheduled start, so it cannot be scheduled.",
                    task.name))
            task._load_worksheet()
            task.fsm_state = 'scheduled'

    def action_dispatch(self):
        for task in self:
            if task.fsm_state not in ('scheduled', 'draft'):
                raise UserError(_("%s is not waiting to be dispatched.", task.name))
            if not task.user_ids:
                raise UserError(_(
                    "Assign a technician to %s before dispatching it.", task.name))
            task._load_worksheet()
            task.write({
                'fsm_state': 'dispatched',
                'fsm_dispatched_uid': self.env.uid,
                'fsm_dispatched_on': fields.Datetime.now(),
            })

    def action_start(self):
        for task in self:
            if task.fsm_state != 'dispatched':
                raise UserError(_("%s has not been dispatched.", task.name))
            task.write({'fsm_state': 'progress',
                        'fsm_started_on': fields.Datetime.now()})

    def action_complete(self):
        for task in self:
            if task.fsm_state != 'progress':
                raise UserError(_("%s is not in progress.", task.name))
            # read from the same place the form shows, so the two cannot
            # disagree about what is missing
            blockers = task._fsm_completion_blockers()
            if blockers:
                raise UserError(_(
                    "%(task)s لا يمكن إنهاؤه:\n\n%(blockers)s",
                    task=task.name,
                    blockers="\n".join("• %s" % b for b in blockers)))
            task.fsm_material_ids._post_cost()
            task.write({'fsm_state': 'done',
                        'fsm_ended_on': task.fsm_ended_on or fields.Datetime.now()})

    def _fsm_cancel_blockers(self):
        """ما يرفض إلغاء الزيارة.

        كان الإلغاء كتابةً بلا شرط، من أي حالة. والقياس على قاعدة بيانات
        الألمنيوم: زيارة منتهية وموقَّعة، كُلفة موادها مُحمَّلة على المشروع
        بـ 8.000، أُلغيت بنداء واحد. بقيت الكُلفة على المشروع، وبقي توقيع
        العميل على زيارة يقول النظام إنها لم تحدث، ولم يُكتب شيء في
        المحادثة.

        الاستمارة كانت تخفي الزر على الزيارة المنتهية سلفاً، فالقاعدة كانت
        على الشاشة وحدها - وكل ما ليس الشاشة يمرّ من فوقها: استيراد، أو
        إجراء خادم، أو وحدة أخرى.
        """
        self.ensure_one()
        if self.fsm_state != 'done':
            return []
        blockers = []
        posted = self.fsm_material_ids.filtered('analytic_line_id')
        if posted:
            blockers.append(_(
                "كُلفة %(count)s من بنود المواد مُحمَّلة على المشروع، "
                "والإلغاء لا يرفعها: %(amount)s.",
                count=len(posted),
                amount=formatLang(
                    self.env,
                    -sum(posted.mapped('analytic_line_id.amount')),
                    currency_obj=self.company_id.currency_id)))
        if self.fsm_signature:
            blockers.append(_(
                "العميل وقّع على هذه الزيارة. التوقيع إثبات أنها حدثت."))
        if not blockers:
            blockers.append(_("الزيارة منتهية، والمنتهي لا يُلغى."))
        return blockers

    def action_cancel(self):
        for task in self:
            blockers = task._fsm_cancel_blockers()
            if blockers:
                raise UserError(_(
                    "%(task)s لا يمكن إلغاؤه:\n\n%(blockers)s",
                    task=task.name,
                    blockers="\n".join("• %s" % b for b in blockers)))
            task.message_post(body=_(
                "أُلغيت الزيارة وهي في حالة %(state)s.",
                state=dict(FSM_STATES).get(task.fsm_state, task.fsm_state)))
        self.write({'fsm_state': 'cancel'})

    def action_sign(self):
        """Stamp who signed and when, once a signature is present."""
        for task in self:
            if not task.fsm_signature:
                raise UserError(_("Capture the customer's signature first."))
            if not task.fsm_signed_by:
                raise UserError(_("Record the name of the person signing."))
            task.fsm_signed_on = fields.Datetime.now()

    def action_raise_maintenance_request(self):
        self.ensure_one()
        if not self.fsm_equipment_id:
            raise UserError(_(
                "Name the equipment on %s before raising a maintenance request.",
                self.name))
        request = self.env['maintenance.request'].create({
            'name': _("From visit %s", self.name),
            'equipment_id': self.fsm_equipment_id.id,
            'description': self.description or '',
            'maintenance_type': 'corrective',
            'company_id': self.company_id.id,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'maintenance.request',
            'res_id': request.id,
            'view_mode': 'form',
        }

    def action_open_route(self):
        self.ensure_one()
        if not self.fsm_map_url:
            raise UserError(_(
                "No address on the site contact, so there is nothing to map."))
        return {'type': 'ir.actions.act_url', 'url': self.fsm_map_url,
                'target': 'new'}


class FsmWorksheetLine(models.Model):
    _name = 'fsm.worksheet.line'
    _description = "Field Service Worksheet Line"
    _order = 'task_id, sequence, id'

    task_id = fields.Many2one('project.task', required=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Check", required=True)
    answer_type = fields.Selection([
        ('check', "Pass / fail"), ('text', "Text"), ('measure', "Measurement"),
    ], default='check', required=True)
    required = fields.Boolean(default=True)
    answer_check = fields.Selection([('pass', "Pass"), ('fail', "Fail")])
    answer_text = fields.Char()
    answer_measure = fields.Float()
    answer_done = fields.Boolean(compute='_compute_answer_done', store=True)
    note = fields.Char()

    @api.depends('answer_type', 'answer_check', 'answer_text', 'answer_measure')
    def _compute_answer_done(self):
        for line in self:
            if line.answer_type == 'check':
                line.answer_done = bool(line.answer_check)
            elif line.answer_type == 'text':
                line.answer_done = bool(line.answer_text)
            else:
                line.answer_done = bool(line.answer_measure)
