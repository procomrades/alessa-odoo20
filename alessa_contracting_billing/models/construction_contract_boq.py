from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_round


class ConstructionContractBoq(models.Model):
    """The priced schedule of values the customer's contract is measured on.

    A lump sum contract is still measured item by item: the sum is fixed, but
    what is certified each month is the work actually done against each item.
    Without the schedule the interim certificate is one figure somebody types,
    and nothing says how it was arrived at or whether it has been claimed
    before.

    The subcontracts have carried a bill of quantities from the start. The
    customer's contract did not, so the company measured the money it paid out
    far more carefully than the money it billed.
    """
    _name = 'construction.contract.boq'
    _description = "Contract Bill of Quantities"
    _order = 'contract_id, sequence, id'

    contract_id = fields.Many2one('construction.contract', required=True,
                                  ondelete='cascade', index=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='contract_id.currency_id')
    sequence = fields.Integer(default=10)
    code = fields.Char(string="Item", help="Bill of quantities item reference.")
    name = fields.Char(string="Description", required=True)
    uom_id = fields.Many2one('uom.uom', string="Unit")
    quantity = fields.Float(digits='Product Unit', default=1.0)
    rate = fields.Monetary(string="Rate")
    amount = fields.Monetary(compute='_compute_amount', store=True)

    certified_qty = fields.Float(compute='_compute_certified',
                                 digits='Product Unit')
    certified_amount = fields.Monetary(compute='_compute_certified')
    certified_percent = fields.Float(compute='_compute_certified',
                                     string="Certified %")
    remaining_amount = fields.Monetary(compute='_compute_certified')

    @api.depends('quantity', 'rate')
    def _compute_amount(self):
        for line in self:
            rounding = line.currency_id.rounding or 0.001
            line.amount = float_round(line.quantity * line.rate,
                                      precision_rounding=rounding)

    @api.depends('contract_id.certificate_ids.state',
                 'contract_id.certificate_ids.line_ids.cumulative_qty')
    def _compute_certified(self):
        """What has been certified against this item, on posted certificates.

        Read from the certificates rather than stored on the item: a stored
        figure drifts the moment a certificate is cancelled.
        """
        for line in self:
            posted = line.contract_id.certificate_ids.filtered(
                lambda c: c.state == 'posted')
            measured = posted.line_ids.filtered(lambda l: l.boq_line_id == line)
            # the latest measure, not the largest: a correction reduces the
            # cumulative figure, and taking the maximum would hide it, leaving
            # the item claiming work that was credited back
            latest = measured.sorted(
                key=lambda l: l.certificate_id._sort_key())[-1:]
            qty = latest.cumulative_qty if latest else 0.0
            line.certified_qty = qty
            # the value on the certificate, not this item's value at today's
            # rate. It was qty times line.rate, and the rate is editable:
            # measured on a live contract, doubling a rate of 3,500 left the
            # item claiming 7,000 certified against a posted certificate
            # frozen at 3,500 and a customer invoice raised for 3,500.
            line.certified_amount = (
                latest.cumulative_amount if latest else 0.0)
            line.certified_percent = (
                qty / line.quantity * 100.0 if line.quantity else 0.0)
            line.remaining_amount = line.amount - line.certified_amount

    @api.constrains('quantity', 'rate')
    def _check_positive(self):
        for line in self:
            if float_compare(line.quantity, 0.0, precision_digits=3) < 0:
                raise ValidationError(_(
                    "%s cannot carry a negative quantity.", line.name))
            # a quantity below what has been certified leaves the item
            # claiming more than 100% complete and a negative balance
            if float_compare(line.quantity, line.certified_qty,
                             precision_digits=3) < 0:
                raise ValidationError(_(
                    "%(item)s: the contract quantity cannot be cut to "
                    "%(qty)s when %(certified)s has already been certified "
                    "to the customer. Raise a variation instead.",
                    item=line.name, qty=line.quantity,
                    certified=line.certified_qty))

    @api.constrains('rate')
    def _check_rate_not_moved_under_certified_work(self):
        """A rate certified to the customer is in an invoice, so it is fixed.

        The certificate freezes its own amounts and posts a customer
        invoice. Re-rating the item afterwards moved only the schedule, so
        the contract's certified position and the revenue in the ledger
        disagreed - and the posted certificate showed the new rate beside
        the old amount. A re-rate is a variation, which raises the contract
        through its own route.
        """
        for line in self:
            if float_compare(line.certified_qty, 0.0, precision_digits=3) > 0:
                raise ValidationError(_(
                    "%(item)s: the rate cannot be changed once %(certified)s "
                    "has been certified to the customer. Raise a variation, "
                    "which keeps what was billed at the rate it was billed "
                    "at.", item=line.name, certified=line.certified_qty))
