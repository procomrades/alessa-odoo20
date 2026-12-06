from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ProjectTask(models.Model):
    _inherit = 'project.task'

    cycle_stage_id = fields.Many2one(
        'construction.cycle.stage', readonly=True, copy=False,
        help="The delivery cycle stage this task carries out.")
    is_payment_stage = fields.Boolean(related='cycle_stage_id.is_payment_stage')
    payment_percent = fields.Float(related='cycle_stage_id.payment_percent')
    stage_reached = fields.Boolean(readonly=True, copy=False, tracking=True)

    def action_stage_reached(self):
        """Mark the stage reached by hand, where the cycle is not automatic.

        It goes through the same milestone the automatic path uses, so a
        stage marked by hand bills exactly what a stage that reached itself
        would. Two routes that each worked out the amount their own way
        could bill the same stage differently.
        """
        for task in self:
            if not task.cycle_stage_id:
                raise UserError(_(
                    "%s is not a delivery cycle stage.", task.display_name))
            if task.stage_reached:
                raise UserError(_(
                    "%s is already marked reached.", task.display_name))
            if task.is_payment_stage and not self.env.user.has_group(
                    'project.group_project_manager'):
                # all-keyword: Odoo's _() refuses a mix of positional and
                # keyword arguments, and would raise here instead of explaining
                raise UserError(_(
                    "Marking %(task)s reached certifies %(pct).2f%% of the "
                    "contract, so it is a project manager's to mark.",
                    task=task.display_name, pct=task.payment_percent))
            task.stage_reached = True
            if task.milestone_id and task.milestone_id.cycle_stage_id:
                task.milestone_id.action_cycle_reach()
            elif task.is_payment_stage:
                task._bill_payment_stage()
        return True

    def _bill_payment_stage(self):
        """Bill the stage. Nothing to bill without contracting billing.

        A company that plans its work this way need not bill it this way: a
        kitchen fit-out runs the same stages and invoices from the order.
        """
        return False


    def write(self, vals):
        """Reach a stage once its last task closes.

        The schedule is only worth writing down if the site respects it, and
        a stage that has to be marked by hand is a stage somebody forgets.
        """
        result = super().write(vals)
        if 'state' in vals:
            self._cycle_reach_finished_stages()
        return result

    def _cycle_reach_finished_stages(self):
        milestones = self.milestone_id.filtered(
            lambda m: m.cycle_stage_id and not m.is_reached
            and m.cycle_stage_id.cycle_id.auto_reach)
        for milestone in milestones:
            open_tasks = milestone.task_ids.filtered(
                lambda t: t.state not in ('1_done', '1_canceled'))
            if open_tasks:
                continue
            milestone.action_cycle_reach()
