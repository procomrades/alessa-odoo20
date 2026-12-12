from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

REVISION_STATES = [
    ('draft', "Draft"),
    ('submitted', "Submitted"),
    ('approved', "Approved"),
    ('approved_comments', "Approved with Comments"),
    ('rejected', "Rejected"),
]


class ConstructionDrawingRevision(models.Model):
    """One revision of one drawing.

    Revisions are never overwritten: each carries its own attachment, its own
    submission date and the consultant's own answer, so the register can always
    show what was sent, when, and what came back.
    """
    _name = 'construction.drawing.revision'
    _description = "Drawing Revision"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'drawing_id, sequence'

    name = fields.Char(string="Revision", required=True, default='R0', tracking=True)
    sequence = fields.Integer(default=0,
                              help="Order of revisions. The highest is the current one.")
    drawing_id = fields.Many2one('construction.drawing', required=True,
                                 ondelete='cascade', tracking=True)
    project_id = fields.Many2one(related='drawing_id.project_id', store=True)
    company_id = fields.Many2one(related='drawing_id.company_id', store=True)
    discipline_id = fields.Many2one(related='drawing_id.discipline_id', store=True)
    drawing_type = fields.Selection(related='drawing_id.drawing_type', store=True)

    state = fields.Selection(REVISION_STATES, default='draft', required=True, tracking=True)
    attachment_ids = fields.Many2many('ir.attachment', string="Drawing File")
    description = fields.Char(string="Change Description",
                              help="What changed in this revision.")

    submitted_date = fields.Date(tracking=True)
    submitted_by_id = fields.Many2one('res.users', string="Submitted by", readonly=True)
    review_days = fields.Integer(
        string="Review Period (days)", default=14,
        help="Agreed turnaround for the consultant's review.")
    review_due_date = fields.Date(compute='_compute_review_due_date', store=True)
    returned_date = fields.Date(string="Returned", tracking=True)
    reviewer_id = fields.Many2one('res.partner', string="Reviewed by",
                                  help="The consultant or client who answered.")
    comments = fields.Text(string="Consultant's Comments")

    is_review_overdue = fields.Boolean(compute='_compute_is_review_overdue',
                                       string="Review Overdue")
    reset_blockers = fields.Html(
        compute='_compute_reset_blockers', string="Standing in the way",
        help="What reopening this revision will refuse, read from the same "
             "helper the refusal raises from.")

    _unique_revision = models.Constraint(
        'unique(drawing_id, name)',
        "That revision already exists for this drawing.")

    @api.depends('submitted_date', 'review_days')
    def _compute_review_due_date(self):
        for rev in self:
            if rev.submitted_date and rev.review_days:
                rev.review_due_date = fields.Date.add(rev.submitted_date,
                                                      days=rev.review_days)
            else:
                rev.review_due_date = False

    @api.depends('review_due_date', 'state', 'returned_date')
    def _compute_is_review_overdue(self):
        today = fields.Date.context_today(self)
        for rev in self:
            rev.is_review_overdue = bool(
                rev.state == 'submitted' and rev.review_due_date
                and not rev.returned_date and rev.review_due_date < today)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('drawing_id') and not vals.get('sequence'):
                existing = self.search([('drawing_id', '=', vals['drawing_id'])])
                vals['sequence'] = (max(existing.mapped('sequence')) + 1
                                    if existing else 0)
                if not vals.get('name') or vals.get('name') == 'R0':
                    vals['name'] = f"R{vals['sequence']}"
        return super().create(vals_list)

    @api.constrains('returned_date', 'submitted_date')
    def _check_dates(self):
        for rev in self:
            if (rev.returned_date and rev.submitted_date
                    and rev.returned_date < rev.submitted_date):
                raise ValidationError(_(
                    "%(rev)s came back on %(back)s, before it was submitted on "
                    "%(sent)s.", rev=rev.display_name,
                    back=rev.returned_date, sent=rev.submitted_date))

    # ------------------------------------------------------------------
    def action_submit(self):
        for rev in self:
            if rev.state != 'draft':
                raise UserError(_("Only a draft revision can be submitted."))
            if not rev.attachment_ids:
                raise UserError(_(
                    "Attach the drawing file to %s before submitting it.",
                    rev.display_name))
            rev.write({
                'state': 'submitted',
                'submitted_date': rev.submitted_date or fields.Date.context_today(rev),
                'submitted_by_id': self.env.uid,
            })

    def _record_outcome(self, state):
        for rev in self:
            if rev.state != 'submitted':
                raise UserError(_(
                    "%s has not been submitted, so there is nothing to answer.",
                    rev.display_name))
            rev.write({
                'state': state,
                'returned_date': rev.returned_date or fields.Date.context_today(rev),
            })

    def action_approve(self):
        self._record_outcome('approved')

    def action_approve_with_comments(self):
        for rev in self:
            if not rev.comments:
                raise UserError(_(
                    "Record the consultant's comments on %s before approving "
                    "with comments.", rev.display_name))
        self._record_outcome('approved_comments')

    def action_reject(self):
        for rev in self:
            if not rev.comments:
                raise UserError(_(
                    "Record the reason for rejecting %s.", rev.display_name))
        self._record_outcome('rejected')

    def _reset_blockers(self):
        """What refuses a return to draft, in plain words.

        Empty here on purpose. This module knows a revision and the answer
        the consultant gave; what that answer released on site is the
        delivery cycle's business, and pc_construction_drawing_cycle adds its rule
        through this hook rather than the register learning about tasks.
        """
        self.ensure_one()
        return []

    @api.depends('state', 'returned_date')
    def _compute_reset_blockers(self):
        for rev in self:
            blockers = rev._reset_blockers() if rev.state != 'draft' else []
            rev.reset_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    def action_reset_draft(self):
        """Reopen a revision, and say what is being erased.

        It was a bare write. Measured on the live database: an approved
        revision, returned months ago, with nine tasks already closed in
        the stage it released, went back to draft on one press. The date
        the consultant answered was wiped, the drawing stopped being
        released, and the number of tasks the drawings were holding went
        from 34 to 43 - nine of them already finished. The register then
        said work had been built against a drawing that was never released.

        A keying mistake still has to be correctable, so this is not
        refused outright; it is refused where finished work depends on the
        release, and otherwise recorded.
        """
        for rev in self:
            blockers = rev._reset_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s cannot go back to draft:\n\n%(blockers)s",
                    name=rev.display_name,
                    blockers="\n".join("- %s" % b for b in blockers)))
            if rev.state != 'draft':
                rev.message_post(body=_(
                    "Reopened from %(state)s. The answer recorded on "
                    "%(date)s is cleared.",
                    state=dict(REVISION_STATES).get(rev.state, rev.state),
                    date=rev.returned_date or _("no date")))
        self.write({'state': 'draft', 'returned_date': False})

    def action_next_revision(self):
        """Raise the next revision, carrying the drawing and review period over."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Next Revision"),
            'res_model': 'construction.drawing.revision',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_drawing_id': self.drawing_id.id,
                'default_review_days': self.review_days,
            },
        }

    @api.depends('name', 'drawing_id.code')
    def _compute_display_name(self):
        for rev in self:
            rev.display_name = f"{rev.drawing_id.code or ''} {rev.name or ''}".strip()

    # ------------------------------------------------------------------
    @api.model
    def _cron_check_review_overdue(self):
        """Chase revisions the consultant has held past the review period."""
        today = fields.Date.context_today(self)
        late = self.search([
            ('state', '=', 'submitted'),
            ('returned_date', '=', False),
            ('review_due_date', '<', today),
        ])
        activity_type = self.env.ref('mail.mail_activity_data_todo',
                                     raise_if_not_found=False)
        for rev in late:
            already = self.env['mail.activity'].search_count([
                ('res_model', '=', self._name), ('res_id', '=', rev.id),
                ('summary', '=', "Drawing review overdue"),
            ])
            if already:
                continue
            days = (today - rev.review_due_date).days
            rev.activity_schedule(
                activity_type_id=activity_type.id if activity_type else False,
                summary="Drawing review overdue",
                note=_("%(rev)s was due back on %(due)s (%(days)s days late).",
                       rev=rev.display_name, due=rev.review_due_date, days=days),
                user_id=rev.submitted_by_id.id or self.env.uid,
            )
        return len(late)
