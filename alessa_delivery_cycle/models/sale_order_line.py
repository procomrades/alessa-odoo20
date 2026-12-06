from odoo import _, api, fields, models


class SaleOrderLine(models.Model):
    """The line carries the stage it is paid on.

    This is where the money lives. The cycle says what the stages are and
    proposes how the contract divides between them; the line says what the
    customer actually agreed to pay for that stage. Reaching the stage bills
    this line, for this amount - not a percentage read back off a template
    the customer never saw.
    """
    _inherit = 'sale.order.line'

    cycle_stage_id = fields.Many2one(
        'construction.cycle.stage', string="Payment Stage", copy=True,
        help="The delivery stage this line is paid on. Reaching that stage "
             "bills the line.")
    cycle_id = fields.Many2one(related='order_id.cycle_id')

    @api.model
    def _cycle_stage_label(self, stage):
        """Name the instalment after the work it pays for.

        Odoo calls every instalment "Down Payment", so a contract billed in
        five stages shows five identical lines, none naming the work. The
        customer reads the order and cannot tell which payment is which.
        """
        return _("%(stage)s — %(pct).0f%% of the contract",
                 stage=stage.name, pct=stage.payment_percent)
