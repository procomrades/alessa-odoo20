from odoo import fields, models


class ProjectMilestone(models.Model):
    """A certificate cycle bills through a payment certificate."""
    _inherit = 'project.milestone'

    certificate_id = fields.Many2one(
        'construction.payment.certificate', readonly=True, copy=False)

    def _cycle_billing_move(self):
        self.ensure_one()
        if self.certificate_id:
            return self.certificate_id.move_id
        return super()._cycle_billing_move()

    def _cycle_bill(self):
        """Raise the certificate for what this stage's line is worth.

        Cumulative, because a certificate measures value to date, and in
        draft, because the quantity surveyor still measures it. The amount
        comes from the order lines the stages are paid on, not from a
        percentage on the template: the line is what the customer agreed to.
        """
        self.ensure_one()
        stage = self.cycle_stage_id
        if not stage or stage.cycle_id.billing_mode != 'certificate':
            return super()._cycle_bill()
        order = self.sale_line_id.order_id or self.env['sale.order'].search(
            [('project_id', '=', self.project_id.id)], limit=1)
        contract = self.env['construction.contract'].search(
            [('project_id', '=', self.project_id.id), ('state', '=', 'open')], limit=1)
        if not contract:
            return super()._cycle_bill()
        reached = self.search([('project_id', '=', self.project_id.id),
                               ('cycle_stage_id', '!=', False),
                               ('is_reached', '=', True)])
        cumulative = sum(
            m.sale_line_id.price_subtotal or
            contract.contract_value * m.cycle_stage_id.payment_percent / 100.0
            for m in reached)
        self.certificate_id = self.env['construction.payment.certificate'].create({
            'contract_id': contract.id,
            'date': fields.Date.context_today(self),
            'cumulative_amount': cumulative,
        })
        return self.certificate_id
