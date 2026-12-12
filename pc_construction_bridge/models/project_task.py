from odoo import _, models
from odoo.exceptions import UserError


class ProjectTask(models.Model):
    """A phase card is the phase, and cannot be billed as the work.

    The bridge gives each work order a card of its own and puts the
    stage's items under it, so the board shows the work beneath its order
    instead of a card repeating the column heading. To sit in the right
    column that card carries the stage - and carrying the stage is what
    makes a card billable, so marking the phase reached certified the
    stage a second time. A contract worth 120,000 certified 144,000 that
    way, and only the cumulative guard stopped it.

    The card keeps its stage, because the column is where it belongs. It
    refuses to be marked reached instead: the stage is reached by the work
    inside it, which is what is measured and what the certificate is
    raised from.
    """
    _inherit = 'project.task'

    def _is_construction_phase(self):
        """Is this card a work order's own, rather than a piece of work?"""
        self.ensure_one()
        if 'job.order' not in self.env:
            return False
        return bool(self.env['job.order'].sudo().search_count(
            [('task_id', '=', self.id)]))

    def action_stage_reached(self):
        for task in self:
            if task._is_construction_phase():
                raise UserError(_(
                    "%(task)s is the work order for this phase, not work in "
                    "it. The phase is reached by the items underneath it: "
                    "mark those, and the stage is certified once, from what "
                    "was measured.", task=task.display_name))
        return super().action_stage_reached()
