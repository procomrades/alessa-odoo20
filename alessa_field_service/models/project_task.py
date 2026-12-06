import urllib.parse

from odoo import _, api, fields, models
from odoo.exceptions import UserError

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
            outstanding = task.fsm_worksheet_line_ids.filtered(
                lambda l: l.required and not l.answer_done)
            task.fsm_worksheet_done = not outstanding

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
            outstanding = task.fsm_worksheet_line_ids.filtered(
                lambda l: l.required and not l.answer_done)
            if outstanding:
                raise UserError(_(
                    "%(task)s still has %(count)s worksheet check(s) outstanding: "
                    "%(items)s", task=task.name, count=len(outstanding),
                    items=", ".join(outstanding.mapped('name')[:5])))
            if not task.fsm_signature:
                raise UserError(_(
                    "%s has not been signed by the customer. The signature is "
                    "the evidence the visit happened.", task.name))
            task.fsm_material_ids._post_cost()
            task.write({'fsm_state': 'done',
                        'fsm_ended_on': task.fsm_ended_on or fields.Datetime.now()})

    def action_cancel(self):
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
