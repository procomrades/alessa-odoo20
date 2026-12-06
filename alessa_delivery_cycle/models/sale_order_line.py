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
    boq_code = fields.Char(
        string="Item", copy=True,
        help="The bill of quantities reference the customer sees, such as A1 "
             "or 2.3. The quantity, unit, rate and amount are the order "
             "line's own: there is no second price table to disagree with "
             "the total.")

    def _compute_price_unit(self):
        """A bill of quantities rate is agreed; it is not re-priced.

        Odoo re-reads the price from the pricelist when the quantity changes,
        unless the price was set by hand - and a price given at creation does
        not count as set by hand. On a bill of quantities that is a money
        defect: raising a measured quantity from 400 to 450 silently repriced
        the item from 50 to the product's list price of 8,125, turning a
        20,000 quotation into 3,656,250.

        Only lines carrying an item reference are held: an ordinary sale
        order behaves exactly as it did.
        """
        priced = self.filtered(lambda l: l.boq_code)
        return super(SaleOrderLine, self - priced)._compute_price_unit()

    @api.model
    def _cycle_stage_label(self, stage):
        """Name the instalment after the work it pays for.

        Odoo calls every instalment "Down Payment", so a contract billed in
        five stages shows five identical lines, none naming the work. The
        customer reads the order and cannot tell which payment is which.
        """
        return _("%(stage)s — %(pct).0f%% of the contract",
                 stage=stage.name, pct=stage.payment_percent)
