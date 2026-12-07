from odoo import _, api, fields, models

DRAWING_TYPES = [
    ('shop', "Shop Drawing"),
    ('ifc', "Issued for Construction"),
    ('asbuilt', "As-Built"),
]


class ConstructionDrawingRequirement(models.Model):
    """A drawing a job of this kind always needs, before anybody forgets.

    Nothing was telling a project manager which drawings his villa
    required: he raised the ones he remembered, and the ones he did not
    remember simply never blocked anything - the gate only holds work when
    a drawing exists to hold it. So the requirement belongs to the cycle,
    which already knows what kind of job this is, and confirming raises
    them as drafts for somebody to submit.
    """
    _name = 'construction.drawing.requirement'
    _description = "Drawing Required by a Delivery Stage"
    _order = 'stage_id, sequence, id'

    stage_id = fields.Many2one('construction.cycle.stage', required=True,
                               ondelete='cascade', index=True)
    cycle_id = fields.Many2one(related='stage_id.cycle_id', store=True)
    sequence = fields.Integer(default=10)
    code = fields.Char(
        string="Drawing No.", required=True,
        help="The reference this drawing carries on every job, such as "
             "STR-101. The job's own prefix is not added: a register is "
             "read across jobs as well as within one.")
    name = fields.Char(string="Title", required=True, translate=True)
    discipline_id = fields.Many2one('construction.drawing.discipline',
                                    string="Discipline", required=True)
    drawing_type = fields.Selection(DRAWING_TYPES, required=True,
                                    default='shop')
    is_mandatory = fields.Boolean(
        string="Required to build", default=True,
        help="A mandatory drawing holds its stage's work until it comes "
             "back approved.")
    lead_days = fields.Integer(
        string="Submit within (days)", default=21,
        help="Days from the job starting by which this should be with the "
             "consultant. It sets the planned submission date, which is "
             "what the register measures lateness against.")


class ConstructionCycleStage(models.Model):
    _inherit = 'construction.cycle.stage'

    drawing_requirement_ids = fields.One2many(
        'construction.drawing.requirement', 'stage_id',
        string="Drawings Required", copy=True)
    drawing_requirement_count = fields.Integer(
        compute='_compute_drawing_requirement_count')

    @api.depends('drawing_requirement_ids')
    def _compute_drawing_requirement_count(self):
        for stage in self:
            stage.drawing_requirement_count = len(
                stage.drawing_requirement_ids)


class SaleOrder(models.Model):
    """Confirming raises the register the job is required to produce."""
    _inherit = 'sale.order'

    def _write_delivery_plan(self):
        contract = super()._write_delivery_plan()
        self._write_required_drawings()
        return contract

    def _write_required_drawings(self):
        """One draft per requirement, found again rather than duplicated."""
        self.ensure_one()
        project = self.project_id or self.order_line.mapped('project_id')[:1]
        if not project:
            return False
        Drawing = self.env['construction.drawing'].sudo()
        start = fields.Date.context_today(self)
        made = 0
        for stage in self.cycle_id.stage_ids:
            for requirement in stage.drawing_requirement_ids:
                existing = Drawing.search([
                    ('project_id', '=', project.id),
                    ('code', '=', requirement.code)], limit=1)
                if existing:
                    continue
                Drawing.create({
                    'code': requirement.code,
                    'name': requirement.name,
                    'project_id': project.id,
                    'discipline_id': requirement.discipline_id.id,
                    'drawing_type': requirement.drawing_type,
                    'cycle_stage_id': stage.id,
                    'is_mandatory': requirement.is_mandatory,
                    'planned_submission_date': fields.Date.add(
                        start, days=requirement.lead_days),
                })
                made += 1
        if made:
            self.message_post(body=_(
                "<p>%(count)s drawing(s) raised as drafts, from what a job "
                "on %(cycle)s is required to produce. Each one holds its "
                "stage's work until it comes back approved.</p>",
                count=made, cycle=self.cycle_id.name))
        return made
