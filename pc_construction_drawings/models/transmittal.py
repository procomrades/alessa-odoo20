from odoo import _, api, fields, models
from odoo.exceptions import UserError

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")

# the consultant has answered: whatever the answer, the drawing was issued
ANSWERED = ('approved', 'approved_comments', 'rejected')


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
    withdraw_blockers = fields.Html(
        compute='_compute_withdraw_blockers', string="Standing in the way",
        help="What cancelling or redrafting this note will refuse, read "
             "from the same helper the refusal raises from.")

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

    def _withdraw_blockers(self):
        """What refuses cancelling or redrafting an issued transmittal.

        The consultant's answer is the proof the issue happened. Once a
        revision on this note has come back approved, approved with
        comments or rejected, the note is history and cannot be made to
        say the drawings were never sent.
        """
        self.ensure_one()
        if self.state == 'draft':
            return []
        answered = self.line_ids.mapped('revision_id').filtered(
            lambda r: r.state in ANSWERED)
        if not answered:
            return []
        return [_(
            "%(count)s revision(s) on this note have been answered by "
            "%(partner)s: %(names)s. The answer is the proof they were "
            "issued, so the note cannot be withdrawn.",
            count=len(answered), partner=self.partner_id.display_name,
            names=", ".join(answered.mapped('display_name')))]

    @api.depends('state', 'line_ids.revision_state')
    def _compute_withdraw_blockers(self):
        for rec in self:
            blockers = rec._withdraw_blockers()
            rec.withdraw_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    def _refuse_withdrawal(self):
        self.ensure_one()
        blockers = self._withdraw_blockers()
        if blockers:
            raise UserError(_(
                "%(name)s cannot be withdrawn:\n\n%(blockers)s",
                name=self.name,
                blockers="\n".join("- %s" % b for b in blockers)))

    def _submitted_revisions(self):
        """Submissions this note accounted for, and still does not undo."""
        self.ensure_one()
        return self.line_ids.mapped('revision_id').filtered(
            lambda r: r.state != 'draft')

    def action_cancel(self):
        """Withdraw the note, and say what it leaves standing.

        It was a bare write. Measured on the live database: TRN/2026/0003,
        sent, two drawings submitted on 3 and 5 December, was cancelled and
        then redrafted by two calls. Both revisions kept their submission
        dates and their running review clocks, so the register said the
        drawings had never been issued while the consultant's time to
        answer was still counting down - and nothing was written anywhere.

        Cancelling does not un-submit the revisions: they may well have
        been handed over, and unpicking that silently would be a second
        wrong. It is recorded instead.
        """
        for rec in self:
            rec._refuse_withdrawal()
            standing = rec._submitted_revisions()
            rec.message_post(body=(
                _("Cancelled from %(state)s. %(count)s revision(s) remain "
                  "submitted and are not withdrawn by this: %(names)s.",
                  state=rec.state, count=len(standing),
                  names=", ".join(standing.mapped('display_name')))
                if standing else _("Cancelled from %s.", rec.state)))
        self.write({'state': 'cancel'})

    def action_draft(self):
        """Back to draft, which no acknowledgement can survive."""
        for rec in self:
            rec._refuse_withdrawal()
            standing = rec._submitted_revisions()
            note = [_("Returned to draft from %s.", rec.state)]
            if rec.acknowledged_date or rec.acknowledged_by:
                note.append(_(
                    "The acknowledgement by %(who)s on %(when)s is cleared: "
                    "a draft note has not been received.",
                    who=rec.acknowledged_by or _("the recipient"),
                    when=rec.acknowledged_date or _("no date")))
            if standing:
                note.append(_(
                    "%(count)s revision(s) remain submitted: %(names)s.",
                    count=len(standing),
                    names=", ".join(standing.mapped('display_name'))))
            rec.message_post(body="<p>%s</p>" % "</p><p>".join(note))
            rec.write({'state': 'draft', 'acknowledged_date': False,
                       'acknowledged_by': False})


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
