"""محضر فتح المظاريف - who else bid, and what they bid.

In a Kuwaiti public tender the envelopes are opened in front of the
bidders and the figures are read out. Writing them down is the single most
useful thing a contractor can do with that hour: it is the only place he
learns what the market actually charges, and three openings of it tell him
more about his own overhead than a year of his own cost sheets.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_is_zero


class ConstructionTenderCompetitor(models.Model):
    _name = 'construction.tender.competitor'
    _description = "Tender Bid Opening Result"
    _order = 'amount, id'

    tender_id = fields.Many2one('construction.tender', required=True,
                                ondelete='cascade', index=True,
                                string="المناقصة")
    company_id = fields.Many2one(related='tender_id.company_id', store=True)
    currency_id = fields.Many2one(related='tender_id.currency_id')
    partner_id = fields.Many2one(
        'res.partner', string="المقاول",
        help="المنافس إن كان مسجَّلاً عندنا. وإلا فالاسم يكفي.")
    name = fields.Char(required=True, string="الاسم")
    amount = fields.Monetary(required=True, string="قيمة العطاء")
    rank = fields.Integer(
        compute='_compute_rank', store=True, string="الترتيب",
        help="محسوب من القيم تصاعدياً، عطاؤنا محسوباً معها. ولا يُكتب "
             "باليد: ترتيبٌ مكتوب يخالف القيم أول ما تُصحَّح قيمة.")
    is_lowest = fields.Boolean(compute='_compute_rank', store=True,
                               string="الأقل")
    # Its own compute, not the rank's. A non-stored field sharing a method
    # with stored ones makes Odoo warn that reading this may silently
    # rewrite those - "inconsistent 'store' for computed fields" - and it
    # is right: one method cannot be both recomputed on read and frozen.
    gap_to_ours = fields.Monetary(
        compute='_compute_gap_to_ours', string="الفرق عن عطائنا",
        help="كم كان هذا العطاء أقل من عطائنا. موجَبٌ إن كان أقل.")
    remarks = fields.Char(string="ملاحظات")

    @api.depends('amount', 'tender_id.competitor_ids.amount',
                 'tender_id.our_bid_amount')
    def _compute_rank(self):
        """Rank among all the bids read out, ours included.

        Ours is in the ladder rather than beside it: a rank that counts
        only the others would call us first when the lowest bid was our own
        and when it was not, which is the one thing the rank is read for.
        """
        for line in self:
            tender = line.tender_id
            amounts = sorted(
                a for a in (tender.competitor_ids.mapped('amount')
                            + [tender.our_bid_amount])
                if not float_is_zero(a, precision_digits=3))
            if amounts and not float_is_zero(line.amount, precision_digits=3):
                line.rank = amounts.index(line.amount) + 1
                line.is_lowest = float_compare(
                    line.amount, amounts[0], precision_digits=3) == 0
            else:
                line.rank = 0
                line.is_lowest = False

    @api.depends('amount', 'tender_id.our_bid_amount')
    def _compute_gap_to_ours(self):
        for line in self:
            line.gap_to_ours = line.tender_id.our_bid_amount - line.amount

    @api.constrains('amount')
    def _check_amount_is_positive(self):
        for line in self:
            if float_compare(line.amount, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_(
                    "عطاء %s بلا قيمة. محضر الفتح يقرأ أرقاماً.", line.name))

    @api.onchange('partner_id')
    def _onchange_partner_name(self):
        for line in self:
            if line.partner_id and not line.name:
                line.name = line.partner_id.display_name
