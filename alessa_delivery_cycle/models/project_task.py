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
    certificate_id = fields.Many2one(
        'construction.payment.certificate', readonly=True, copy=False)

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
                task.certificate_id = task._raise_certificate()
        return True

    def _raise_certificate(self):
        """A draft certificate for this stage's share of the contract.

        Draft, not posted: the quantity surveyor still measures it. The stage
        says what is due, not what is certified.
        """
        self.ensure_one()
        contract = self.env['construction.contract'].search(
            [('project_id', '=', self.project_id.id),
             ('state', '=', 'open')], limit=1)
        if not contract:
            raise UserError(_(
                "No open contract on %s, so the stage cannot be certified.",
                self.project_id.display_name))
        # cumulative, because a certificate measures value to date
        reached = self.project_id.task_ids.filtered(
            lambda t: t.stage_reached and t.is_payment_stage)
        cumulative = contract.contract_value * sum(
            reached.mapped('payment_percent')) / 100.0
        return self.env['construction.payment.certificate'].create({
            'contract_id': contract.id,
            'date': fields.Date.context_today(self),
            'cumulative_amount': cumulative,
        })
