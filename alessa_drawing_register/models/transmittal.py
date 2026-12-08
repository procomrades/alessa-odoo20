from odoo import _, api, fields, models
from odoo.exceptions import UserError

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionTransmittal(models.Model):
    """محضر التسليم - the formal note handing drawings to the consultant."""
    _name = 'construction.transmittal'
    _description = "Drawing Transmittal"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    project_id = fields.Many2one('project.project', required=True, tracking=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True)
    partner_id = fields.Many2one('res.partner', string="Issued To", required=True,
                                 tracking=True,
                                 help="The consultant or client receiving the drawings.")
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    purpose = fields.Selection([
        ('approval', "For Approval"),
        ('information', "For Information"),
        ('construction', "For Construction"),
        ('record', "For Record"),
    ], default='approval', required=True, tracking=True)
    line_ids = fields.One2many('construction.transmittal.line', 'transmittal_id')
    drawing_count = fields.Integer(compute='_compute_drawing_count')
    notes = fields.Text()
    state = fields.Selection([
        ('draft', "Draft"),
        ('sent', "Sent"),
        ('acknowledged', "Acknowledged"),
        ('cancel', "Cancelled"),
    ], default='draft', tracking=True)
    acknowledged_date = fields.Date(readonly=True, tracking=True)
    acknowledged_by = fields.Char(string="Acknowledged By", tracking=True)

    @api.depends('line_ids')
    def _compute_drawing_count(self):
        for rec in self:
            rec.drawing_count = len(rec.line_ids)

    def action_send(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only a draft transmittal can be sent."))
            if not rec.line_ids:
                raise UserError(_("Add at least one drawing revision before sending."))
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.transmittal') or _("New")
            # sending a transmittal submits every revision on it that is still draft
            rec.line_ids.revision_ids_to_submit().action_submit()
            rec.state = 'sent'

    def action_acknowledge(self):
        for rec in self:
            if rec.state != 'sent':
                raise UserError(_("Only a sent transmittal can be acknowledged."))
            rec.write({
                'state': 'acknowledged',
                'acknowledged_date': fields.Date.context_today(rec),
            })

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_draft(self):
        self.write({'state': 'draft'})


class ConstructionTransmittalLine(models.Model):
    _name = 'construction.transmittal.line'
    _description = "Drawing Transmittal Line"
    _order = 'transmittal_id, id'

    transmittal_id = fields.Many2one('construction.transmittal', required=True,
                                     ondelete='cascade')
    revision_id = fields.Many2one('construction.drawing.revision', required=True,
                                  ondelete='restrict')
    drawing_id = fields.Many2one(related='revision_id.drawing_id', store=True)
    drawing_code = fields.Char(related='drawing_id.code', store=True, string="Drawing No.")
    drawing_name = fields.Char(related='drawing_id.name', store=True, string="Title")
    discipline_id = fields.Many2one(related='drawing_id.discipline_id', store=True)
    revision_name = fields.Char(related='revision_id.name', store=True, string="Rev.")
    revision_state = fields.Selection(related='revision_id.state', store=True)
    copies = fields.Integer(default=1)

    def revision_ids_to_submit(self):
        return self.mapped('revision_id').filtered(lambda r: r.state == 'draft')
