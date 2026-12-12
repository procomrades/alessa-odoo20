from odoo import _, api, fields, models
from odoo.exceptions import UserError

# approved with comments is approved on site: the work goes ahead and the
# comments are carried into the next revision
RELEASED = ('approved', 'approved_comments')
FINISHED = ('1_done',)


class ConstructionDrawing(models.Model):
    """A drawing says which stage it releases."""
    _inherit = 'construction.drawing'

    cycle_stage_id = fields.Many2one(
        'construction.cycle.stage', string="Releases Stage", index=True,
        help="The delivery stage this drawing lets the site build. A stage "
             "with no drawing against it is not held by any.")
    is_mandatory = fields.Boolean(
        string="Required to build", default=True,
        help="A mandatory drawing holds its stage until it comes back "
             "approved. An information drawing does not.")
    is_released = fields.Boolean(compute='_compute_is_released', store=True,
                                 string="Released for construction")

    @api.depends('state')
    def _compute_is_released(self):
        for drawing in self:
            drawing.is_released = drawing.state in RELEASED


class ProjectTask(models.Model):
    """A stage's work waits for the drawings that release it."""
    _inherit = 'project.task'

    blocking_drawing_ids = fields.Many2many(
        'construction.drawing', string="Drawings awaited",
        compute='_compute_blocking_drawings')
    blocking_drawing_count = fields.Integer(
        compute='_compute_blocking_drawings', string="Drawings not approved",
        search='_search_blocking_drawing_count')

    def _search_blocking_drawing_count(self, operator, value):
        """Make "show me what the drawings are holding" a filter.

        The count is deliberately not stored: it would go stale, because it
        does not depend on the drawings' own state - approving a drawing
        would leave a stored count claiming the work is still held. The
        price of that is a field with no SQL behind it, which a domain
        cannot touch: filtering on it raised rather than filtered, the same
        trap that stopped the MoCI pack generating. So the search is written
        out, over the drawings themselves.
        """
        if operator not in ('=', '!=', '>', '<=') or value not in (0, False):
            raise NotImplementedError(
                "blocking_drawing_count can only be filtered against zero")
        Drawing = self.env['construction.drawing'].sudo()
        pairs = {(d.project_id.id, d.cycle_stage_id.id)
                 for d in Drawing.search([('is_mandatory', '=', True),
                                          ('is_released', '=', False),
                                          ('cycle_stage_id', '!=', False)])}
        blocked = self.sudo().browse()
        for project_id, stage_id in pairs:
            blocked |= self.sudo().search([('project_id', '=', project_id),
                                           ('cycle_stage_id', '=', stage_id)])
        has_some = operator in ('>', '!=')
        return [('id', 'in' if has_some else 'not in', blocked.ids)]

    @api.depends('cycle_stage_id', 'project_id')
    def _compute_blocking_drawings(self):
        # read as the system: being told that a drawing is not approved
        # does not require the right to open the register, and demanding it
        # made the gate silently let everything through for anybody without
        # that right - which is most of the site
        Drawing = self.env['construction.drawing'].sudo()
        for task in self:
            drawings = Drawing.browse()
            if task.cycle_stage_id and task.project_id:
                drawings = Drawing.search([
                    ('project_id', '=', task.project_id.id),
                    ('cycle_stage_id', '=', task.cycle_stage_id.id),
                    ('is_mandatory', '=', True),
                    ('is_released', '=', False),
                ])
            task.blocking_drawing_ids = [fields.Command.set(drawings.ids)]
            task.blocking_drawing_count = len(drawings)

    @api.model
    def _finished_in_stage(self, project, stage):
        """The finished work a drawing's release stands behind.

        Read as the system, like the gate above it: whether work has been
        closed is not a fact about who is asking.
        """
        if not (project and stage):
            return self.browse()
        return self.sudo().search([
            ('project_id', '=', project.id),
            ('cycle_stage_id', '=', stage.id),
            ('state', 'in', FINISHED),
        ])

    def _assert_drawings_released(self):
        """Work that was never released to be built is not finished work.

        The columns are not poured until the reinforcement drawing comes
        back approved. A board that records the pour while the register
        records the approval, with nothing between them, lets a crew close
        exactly that.
        """
        for task in self:
            blocking = task.blocking_drawing_ids
            if not blocking:
                continue
            raise UserError(_(
                "%(task)s is in %(stage)s, and %(count)s drawing(s) for that "
                "stage are not approved yet:\n\n%(detail)s\n\n"
                "The work was never released to be built.",
                task=task.display_name, stage=task.cycle_stage_id.name,
                count=len(blocking),
                detail="\n".join(
                    "• %s %s — %s" % (
                        d.code, d.name,
                        dict(d._fields['state'].selection).get(d.state, ''))
                    for d in blocking)))

    def write(self, vals):
        if not self.env.su and self._is_finishing(vals):
            self.filtered(
                lambda t: t.state not in FINISHED)._assert_drawings_released()
        return super().write(vals)


class ConstructionDrawingRevision(models.Model):
    """What a revision's answer is holding up, before it is reopened.

    The register knows the consultant answered. Only the cycle knows that
    nine columns were poured on the strength of that answer, so the rule
    lives here and reaches the register through the hook it publishes.
    """
    _inherit = 'construction.drawing.revision'

    def _reset_blockers(self):
        blockers = super()._reset_blockers()
        if self.state not in RELEASED:
            return blockers
        drawing = self.drawing_id
        if not drawing.is_mandatory or drawing.current_revision_id != self:
            # an old revision is history, and an information drawing
            # releases nothing: neither holds any work up
            return blockers
        finished = self.env['project.task']._finished_in_stage(
            drawing.project_id, drawing.cycle_stage_id)
        if finished:
            blockers.append(_(
                "%(count)s task(s) in %(stage)s have already been closed on "
                "the strength of this approval: %(names)s. Reopening it would "
                "say that finished work was never released to be built. Raise "
                "the next revision instead.",
                count=len(finished), stage=drawing.cycle_stage_id.name,
                names=", ".join(finished.mapped('display_name')[:5])))
        return blockers
