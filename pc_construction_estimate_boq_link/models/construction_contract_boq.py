from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_is_zero, float_round


class ConstructionContractBoq(models.Model):
    """What this item was estimated to cost, beside what it sells for.

    The estimate is the only place the company ever works out what an item
    costs before it is built. Once the order is confirmed that work used to
    stop being reachable: the schedule of values knew the rate and nothing
    knew the cost, so the margin the villa was priced on could not be
    checked against the villa being built until the job was over.

    The estimated cost is frozen here rather than read through to the
    estimate. The estimate can be copied, superseded, or priced again for
    the next villa; what the contract was signed on does not change when it
    is. A figure a dispute may turn on is not read through a live link.
    """
    _inherit = 'construction.contract.boq'

    estimate_item_id = fields.Many2one(
        'construction.estimate.item', string="بند التقدير", readonly=True,
        copy=False, index='btree_not_null', ondelete='set null',
        help="البند الذي بُني منه سعر هذا البند في مرحلة التقدير.")
    estimate_id = fields.Many2one(
        related='estimate_item_id.estimate_id', string="التقدير", store=True)

    estimated_unit_cost = fields.Monetary(
        string="تكلفة الوحدة في التقدير", readonly=True, copy=False,
        help="التكلفة التي قُدِّرت للوحدة الواحدة عند التسعير. محفوظة كما "
             "كانت يوم التوقيع، لا مقروءة من التقدير: التقدير يُنسخ ويُعاد "
             "تسعيره، وما وُقِّع عليه العقد لا يتغيّر معه.")
    estimated_quantity = fields.Float(
        string="الكمية المقدَّرة", digits='Product Unit', readonly=True,
        copy=False, help="الكمية التي كانت في التقدير قبل التفاوض.")

    # not "التكلفة المقدَّرة": the contract already carries a field of that
    # name - the project manager's forecast of what the whole job will cost,
    # which drives cost-to-cost revenue. This is the estimator's build-up for
    # one item. Two figures a line apart, meaning different things, must not
    # read as the same words.
    estimated_cost = fields.Monetary(
        compute='_compute_estimated', store=True, string="تكلفة التقدير")
    estimated_margin = fields.Monetary(
        compute='_compute_estimated', store=True, string="الربح المقدَّر")
    estimated_margin_percent = fields.Float(
        compute='_compute_estimated', store=True, string="هامش الربح %")
    is_quantity_renegotiated = fields.Boolean(
        compute='_compute_estimated', store=True,
        string="الكمية تغيّرت بعد التقدير")

    @api.depends('estimated_unit_cost', 'estimated_quantity', 'quantity',
                 'amount')
    def _compute_estimated(self):
        """The estimate applied to the quantity the contract actually holds.

        Unit cost times the contract's own quantity, not the estimate's: the
        contract is what will be built. When the two quantities differ the
        figure is an extrapolation of the estimator's rate rather than
        anything he priced, so it is flagged rather than quietly shown as
        his work.

        The margin percentage is of the selling amount, which is how a
        contractor reads it - a quarter of what the customer pays is ours -
        and not of cost. Markup on cost and margin on sales are different
        numbers, and reporting one under the other's name is how a 25%
        markup gets presented to a board as a 25% margin.
        """
        for line in self:
            rounding = line.currency_id.rounding or 0.001
            cost = float_round(line.estimated_unit_cost * line.quantity,
                              precision_rounding=rounding)
            line.estimated_cost = cost
            # no estimate behind this item: it carries no margin claim at
            # all. Reporting the whole amount as margin because no cost was
            # recorded is worse than reporting nothing.
            if float_is_zero(line.estimated_unit_cost,
                             precision_rounding=rounding):
                line.estimated_cost = 0.0
                line.estimated_margin = 0.0
                line.estimated_margin_percent = 0.0
                line.is_quantity_renegotiated = False
                continue
            line.estimated_margin = float_round(line.amount - cost,
                                                precision_rounding=rounding)
            line.estimated_margin_percent = (
                line.estimated_margin / line.amount * 100.0
                if not float_is_zero(line.amount, precision_rounding=rounding)
                else 0.0)
            line.is_quantity_renegotiated = bool(
                line.estimated_quantity
                and float_compare(line.quantity, line.estimated_quantity,
                                  precision_digits=3))

    @api.constrains('estimated_unit_cost')
    def _check_estimated_unit_cost(self):
        for line in self:
            if line.estimated_unit_cost < 0:
                raise ValidationError(_(
                    "%s لا تحمل تكلفة وحدة سالبة.", line.name))
