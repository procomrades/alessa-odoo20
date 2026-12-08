from odoo import api, fields, models
from odoo.tools import float_is_zero, float_round


class ConstructionContract(models.Model):
    """What the whole contract was priced to earn.

    Per-item figures are what a manager acts on, but the one number a
    contract is judged by is the margin it was signed at, and nobody adds
    thirty-eight rows in his head to find it.

    Items with no estimate behind them are left out of both sides rather
    than counted as free work. A contract that was never estimated reports
    nothing here, which is the truth; a contract that was estimated in part
    reports the margin of the part that was, and the schedule says which
    rows those are.
    """
    _inherit = 'construction.contract'

    estimated_cost_total = fields.Monetary(
        compute='_compute_estimated_totals', string="التكلفة المقدَّرة")
    estimated_margin_total = fields.Monetary(
        compute='_compute_estimated_totals', string="الربح المقدَّر")
    estimated_margin_percent = fields.Float(
        compute='_compute_estimated_totals', string="هامش الربح المقدَّر %")

    @api.depends('boq_line_ids.estimated_cost',
                 'boq_line_ids.estimated_margin',
                 'boq_line_ids.amount')
    def _compute_estimated_totals(self):
        for contract in self:
            estimated = contract.boq_line_ids.filtered('estimated_unit_cost')
            rounding = contract.currency_id.rounding or 0.001
            cost = float_round(sum(estimated.mapped('estimated_cost')),
                               precision_rounding=rounding)
            # the selling side of the estimated items only, so the
            # percentage is of comparable money on both sides
            sold = float_round(sum(estimated.mapped('amount')),
                               precision_rounding=rounding)
            contract.estimated_cost_total = cost
            contract.estimated_margin_total = float_round(
                sold - cost, precision_rounding=rounding)
            contract.estimated_margin_percent = (
                (sold - cost) / sold * 100.0
                if not float_is_zero(sold, precision_rounding=rounding)
                else 0.0)
