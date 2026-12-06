from odoo import _, api, fields, models
from odoo.exceptions import UserError

DRAWING_TYPES = [
    ('shop', "Shop Drawing"),
    ('ifc', "Issued for Construction"),
    ('asbuilt', "As-Built"),
]

# The outcome of the latest revision drives the drawing's status, so the
# register always shows where each drawing actually stands.
DRAWING_STATES = [
    ('draft', "Draft"),
    ('submitted', "Submitted"),
    ('approved', "Approved"),
    ('approved_comments', "Approved with Comments"),
    ('rejected', "Rejected"),
]


class ConstructionDrawing(models.Model):
    _name = 'construction.drawing'
    _description = "Drawing Register Entry"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'project_id, code'

    name = fields.Char(string="Title", required=True, tracking=True)
    code = fields.Char(string="Drawing No.", required=True, tracking=True,
                       help="The drawing number as it appears on the sheet.")
    project_id = fields.Many2one('project.project', required=True,
                                 ondelete='cascade', tracking=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True)
    discipline_id = fields.Many2one('construction.drawing.discipline',
                                    required=True, tracking=True)
    drawing_type = fields.Selection(DRAWING_TYPES, required=True,
                                    default='shop', tracking=True)
    scale = fields.Char()
    sheet_size = fields.Char(string="Sheet Size")
    notes = fields.Text()
    active = fields.Boolean(default=True)

    revision_ids = fields.One2many('construction.drawing.revision', 'drawing_id',
                                  string="Revisions")
    revision_count = fields.Integer(compute='_compute_revision_info', store=True)
    current_revision_id = fields.Many2one('construction.drawing.revision',
                                          compute='_compute_revision_info', store=True)
    current_revision = fields.Char(compute='_compute_revision_info', store=True,
                                   string="Revision")
    state = fields.Selection(DRAWING_STATES, compute='_compute_revision_info',
                             store=True, tracking=True, default='draft')

    planned_submission_date = fields.Date(tracking=True,
                                          help="When this drawing is due to be submitted.")
    first_submitted_date = fields.Date(compute='_compute_revision_info', store=True)
    approved_date = fields.Date(compute='_compute_revision_info', store=True)
    is_overdue = fields.Boolean(compute='_compute_is_overdue', search='_search_is_overdue',
                                string="Submission Overdue")

    @api.depends('revision_ids.sequence', 'revision_ids.state',
                 'revision_ids.submitted_date', 'revision_ids.returned_date')
    def _compute_revision_info(self):
        for drawing in self:
            revisions = drawing.revision_ids.sorted('sequence')
            latest = revisions[-1:] if revisions else revisions
            drawing.revision_count = len(revisions)
            drawing.current_revision_id = latest.id if latest else False
            drawing.current_revision = latest.name if latest else False
            drawing.state = latest.state if latest else 'draft'
            submitted = revisions.filtered('submitted_date')
            drawing.first_submitted_date = (
                min(submitted.mapped('submitted_date')) if submitted else False)
            approved = revisions.filtered(
                lambda r: r.state in ('approved', 'approved_comments') and r.returned_date)
            drawing.approved_date = (
                max(approved.mapped('returned_date')) if approved else False)

    @api.depends('planned_submission_date', 'first_submitted_date', 'state')
    def _compute_is_overdue(self):
        today = fields.Date.context_today(self)
        for drawing in self:
            drawing.is_overdue = bool(
                drawing.planned_submission_date
                and not drawing.first_submitted_date
                and drawing.planned_submission_date < today)

    def _search_is_overdue(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            raise UserError(_("Unsupported search on Submission Overdue."))
        today = fields.Date.context_today(self)
        overdue = self.search([
            ('planned_submission_date', '<', today),
            ('first_submitted_date', '=', False),
        ])
        positive = (operator == '=') == value
        return [('id', 'in' if positive else 'not in', overdue.ids)]

    _unique_code_per_project = models.Constraint(
        'unique(project_id, code)',
        "That drawing number is already used on this project.")

    def action_new_revision(self):
        """Open a form for the next revision of this drawing."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("New Revision"),
            'res_model': 'construction.drawing.revision',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_drawing_id': self.id},
        }

    def action_view_revisions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Revisions of %s", self.code),
            'res_model': 'construction.drawing.revision',
            'view_mode': 'list,form',
            'domain': [('drawing_id', '=', self.id)],
            'context': {'default_drawing_id': self.id},
        }

    # ------------------------------------------------------------------
    @api.model
    def _cron_check_overdue(self):
        """Raise an activity on drawings that have missed their submission date."""
        today = fields.Date.context_today(self)
        late = self.search([
            ('planned_submission_date', '<', today),
            ('first_submitted_date', '=', False),
            ('active', '=', True),
        ])
        activity_type = self.env.ref('mail.mail_activity_data_todo',
                                     raise_if_not_found=False)
        for drawing in late:
            already = self.env['mail.activity'].search_count([
                ('res_model', '=', self._name), ('res_id', '=', drawing.id),
                ('summary', '=', "Drawing submission overdue"),
            ])
            if already:
                continue
            days = (today - drawing.planned_submission_date).days
            drawing.activity_schedule(
                activity_type_id=activity_type.id if activity_type else False,
                summary="Drawing submission overdue",
                note=_("%(code)s was due on %(due)s and has not been submitted "
                       "(%(days)s days late).",
                       code=drawing.code, due=drawing.planned_submission_date, days=days),
                user_id=drawing.project_id.user_id.id or self.env.uid,
            )
        return len(late)
