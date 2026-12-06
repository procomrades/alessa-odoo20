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
        """Mark the stage reached, and bill it if it is a payment stage.

        Marking a payment stage is what bills the customer, so it is a project
        manager's to mark. Anyone else is stopped and told why, rather than
        finding out when the certificate appears.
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
            if task.is_payment_stage:
                task._bill_payment_stage()
        return True

    def _bill_payment_stage(self):
        """Bill the stage. Nothing to bill without contracting billing.

        A company that plans its work this way need not bill it this way: a
        kitchen fit-out runs the same stages and invoices from the order.
        """
        return False
