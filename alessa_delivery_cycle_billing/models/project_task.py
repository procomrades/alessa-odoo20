from odoo import _, fields, models
from odoo.exceptions import UserError


class ProjectTask(models.Model):
    _inherit = 'project.task'

    certificate_id = fields.Many2one(
        'construction.payment.certificate', readonly=True, copy=False)

    def _bill_payment_stage(self):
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
        self.certificate_id = self.env['construction.payment.certificate'].create({
            'contract_id': contract.id,
            'date': fields.Date.context_today(self),
            'cumulative_amount': cumulative,
        })
        return self.certificate_id
