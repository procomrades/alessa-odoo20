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
        """Hold an agreed rate against a quantity change, and only that.

        Odoo re-reads the price from the pricelist when the quantity changes,
        unless the price was set by hand - and a price given at creation does
        not count as set by hand. On a bill of quantities that is a money
        defect: raising a measured quantity from 400 to 450 silently repriced
        the item from the agreed 50 to the product's list price of 8,125,
        turning a 20,000 quotation into 3,656,250.

        But holding it against everything is the opposite mistake. Changing
        the product or the unit changes what is being priced, and keeping the
        old number there would leave a rate that belongs to something else -
        50 a unit still showing after the line became a different product
        altogether. Those re-price as Odoo prices them.

        Only lines carrying an item reference are held at all, so an ordinary
        sale order is untouched.
        """
        if self.env.context.get('force_price_recomputation'):
            return super()._compute_price_unit()
        held = self.filtered(lambda l: l.boq_code and l.price_unit)
        return super(SaleOrderLine, self - held)._compute_price_unit()

    def write(self, vals):
        """Re-price an item whose product or unit changed.

        The hold is against a quantity change. Changing the product or the
        unit changes what is being priced, and the old rate would be left
        pointing at something else - 50 a unit still showing after the line
        became a different product. Comparing the record against itself in
        the compute could not see this, because a saved record's origin is
        the record: the change is only visible here, where the new values
        arrive.

        The lines to re-price are chosen after the write, not before: adding
        an item reference in the same write as the product would otherwise
        leave the line out of the selection and then hold its old rate at
        compute time, which is a way of keeping a rate that belongs to a
        different product.
        """
        changes_what_is_priced = (
            ('product_id' in vals or 'product_uom_id' in vals)
            and 'price_unit' not in vals)
        result = super().write(vals)
        reprice = self.filtered('boq_code') if changes_what_is_priced \
            else self.env['sale.order.line']
        if reprice:
            reprice.with_context(
                force_price_recomputation=True)._compute_price_unit()
        return result

    @api.model
    def _cycle_stage_label(self, stage):
        """Name the instalment after the work it pays for.

        Odoo calls every instalment "Down Payment", so a contract billed in
        five stages shows five identical lines, none naming the work. The
        customer reads the order and cannot tell which payment is which.
        """
        return _("%(stage)s — %(pct).0f%% of the contract",
                 stage=stage.name, pct=stage.payment_percent)
