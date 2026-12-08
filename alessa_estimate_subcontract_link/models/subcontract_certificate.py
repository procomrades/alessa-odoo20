from odoo import api, fields, models
from odoo.tools import float_is_zero, float_round


class ConstructionSubcontractCertificateLine(models.Model):
    """The allowance for the quantity being certified, on the line itself.

    Not the whole line's allowance: the allowance for what has actually been
    measured. A line 40% built is asked about at 40% of its allowance, which
    is the only comparison that means anything mid-job - a claim of 8,000
    against a 20,000 allowance says nothing until it is known that the work
    claimed is a third of the line.
    """
    _inherit = 'construction.subcontract.certificate.line'

    estimated_unit_cost = fields.Monetary(
        related='boq_line_id.estimated_unit_cost', string="مخصّص الوحدة")
    estimate_item_id = fields.Many2one(
        related='boq_line_id.estimate_item_id', string="بند التقدير")

    estimated_cost = fields.Monetary(
        compute='_compute_allowance', store=True,
        string="مخصّص المشهود")
    estimated_variance = fields.Monetary(
        compute='_compute_allowance', store=True, string="الفرق عن المخصّص")

    @api.depends('cumulative_qty', 'boq_line_id.estimated_unit_cost',
                 'boq_line_id.estimate_share_percent', 'cumulative_amount',
                 'state')
    def _compute_allowance(self):
        for line in self:
            # a posted certificate does not re-value itself, and neither
            # does the comparison printed on it
            if line.state in ('posted', 'cancel') and line.estimated_cost:
                continue
            boq = line.boq_line_id
            rounding = line.currency_id.rounding or 0.001
            share = (boq.estimate_share_percent or 100.0) / 100.0
            allowance = float_round(
                boq.estimated_unit_cost * line.cumulative_qty * share,
                precision_rounding=rounding)
            if float_is_zero(boq.estimated_unit_cost,
                             precision_rounding=rounding):
                line.estimated_cost = 0.0
                line.estimated_variance = 0.0
                continue
            line.estimated_cost = allowance
            line.estimated_variance = float_round(
                allowance - line.cumulative_amount,
                precision_rounding=rounding)


class ConstructionSubcontractCertificate(models.Model):
    """Is this trade still inside what it was priced at?

    The certificate answered one question - has he done this much work - and
    an approver had no way to ask the other. Both are now on the document he
    approves, because an overrun found in next month's cost report is an
    overrun that is already built and paid.
    """
    _inherit = 'construction.subcontract.certificate'

    estimated_cost = fields.Monetary(
        compute='_compute_allowance_position', store=True,
        string="مخصّص الأعمال المشهودة",
        help="ما كانت هذه الكميات مسعَّرة به في التقدير.")
    estimated_variance = fields.Monetary(
        compute='_compute_allowance_position', store=True,
        string="الفرق عن المخصّص",
        help="المخصّص ناقص العمل المعتمد تراكمياً. سالبٌ يعني أن الأعمال "
             "المنفَّذة تكلّف أكثر مما سُعّرت به.")
    estimated_variance_percent = fields.Float(
        compute='_compute_allowance_position', store=True, string="الفرق %")
    is_over_allowance = fields.Boolean(
        compute='_compute_allowance_position', store=True,
        string="خارج المخصّص")

    @api.depends('line_ids.estimated_cost', 'line_ids.cumulative_amount',
                 'cumulative_work', 'state')
    def _compute_allowance_position(self):
        for cert in self:
            if cert.state in ('posted', 'cancel') and cert.estimated_cost:
                continue
            rounding = cert.currency_id.rounding or 0.001
            priced = cert.line_ids.filtered(
                lambda l: l.boq_line_id.estimated_unit_cost)
            allowance = float_round(sum(priced.mapped('estimated_cost')),
                                    precision_rounding=rounding)
            # compared against the certified value of the priced lines only,
            # so both sides of the difference cover the same work
            certified = float_round(sum(priced.mapped('cumulative_amount')),
                                    precision_rounding=rounding)
            cert.estimated_cost = allowance
            if float_is_zero(allowance, precision_rounding=rounding):
                cert.estimated_variance = 0.0
                cert.estimated_variance_percent = 0.0
                cert.is_over_allowance = False
                continue
            cert.estimated_variance = float_round(
                allowance - certified, precision_rounding=rounding)
            cert.estimated_variance_percent = (
                cert.estimated_variance / allowance * 100.0)
            cert.is_over_allowance = cert.estimated_variance < 0
