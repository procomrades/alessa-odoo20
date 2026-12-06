from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_round


class ConstructionPaymentCertificateLine(models.Model):
    """What this certificate claims against one item of the contract's BoQ.

    Measured cumulatively, the way a site measures: the surveyor records the
    quantity executed to date against the item, and the period is the
    difference from what was certified before. Recording the period directly
    would make a correction to an earlier month impossible to express.
    """
    _name = 'construction.payment.certificate.line'
    _description = "Payment Certificate Line"
    _order = 'certificate_id, sequence, id'

    certificate_id = fields.Many2one('construction.payment.certificate',
                                     required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='certificate_id.company_id', store=True)
    currency_id = fields.Many2one(related='certificate_id.currency_id')
    state = fields.Selection(related='certificate_id.state', store=True)
    sequence = fields.Integer(default=10)

    boq_line_id = fields.Many2one('construction.contract.boq', required=True,
                                  string="BoQ Item", ondelete='restrict')
    name = fields.Char(related='boq_line_id.name', string="Description")
    uom_id = fields.Many2one(related='boq_line_id.uom_id')
    contract_qty = fields.Float(related='boq_line_id.quantity',
                                string="Contract Qty")
    rate = fields.Monetary(related='boq_line_id.rate')

    cumulative_qty = fields.Float(string="Cumulative Qty", digits='Product Unit')
    previous_qty = fields.Float(compute='_compute_quantities', store=True,
                                digits='Product Unit')
    period_qty = fields.Float(compute='_compute_quantities', store=True,
                              string="This Period", digits='Product Unit')
    cumulative_amount = fields.Monetary(compute='_compute_quantities', store=True)
    period_amount = fields.Monetary(compute='_compute_quantities', store=True)

    @api.depends('cumulative_qty', 'rate', 'boq_line_id',
                 'certificate_id.date', 'certificate_id.state')
    def _compute_quantities(self):
        for line in self:
            cert = line.certificate_id
            if cert.state in ('posted', 'cancel'):
                # a certified document does not re-value itself
                continue
            rounding = line.currency_id.rounding or 0.001
            earlier = self.search([
                ('boq_line_id', '=', line.boq_line_id.id),
                ('certificate_id.state', '=', 'posted'),
                ('certificate_id', '!=', cert._origin.id),
            ])
            previous = max(earlier.mapped('cumulative_qty') or [0.0])
            line.previous_qty = previous
            line.period_qty = line.cumulative_qty - previous
            line.cumulative_amount = float_round(
                line.cumulative_qty * line.rate, precision_rounding=rounding)
            line.period_amount = float_round(
                line.period_qty * line.rate, precision_rounding=rounding)

    @api.constrains('cumulative_qty', 'boq_line_id')
    def _check_within_contract_qty(self):
        """A lump sum is a lump sum.

        Certifying more of an item than the contract carries is how a fixed
        price quietly stops being fixed. Extra work goes through a variation
        that raises the contract, not through over-measuring an item.
        """
        for line in self:
            boq = line.boq_line_id
            if float_compare(line.cumulative_qty, boq.quantity,
                             precision_digits=3) > 0:
                raise ValidationError(_(
                    "%(item)s: measured %(qty)s against a contract quantity of "
                    "%(contract)s. Raise a variation rather than certifying "
                    "beyond the contract.",
                    item=boq.name, qty=line.cumulative_qty,
                    contract=boq.quantity))

    @api.constrains('cumulative_qty')
    def _check_not_going_backwards(self):
        for line in self:
            if float_compare(line.cumulative_qty, line.previous_qty,
                             precision_digits=3) < 0:
                raise ValidationError(_(
                    "%(item)s: %(qty)s is less than the %(prev)s already "
                    "certified. A cumulative measure cannot go backwards; "
                    "issue a credit instead.",
                    item=line.boq_line_id.name, qty=line.cumulative_qty,
                    prev=line.previous_qty))
