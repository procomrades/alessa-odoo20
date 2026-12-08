from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, float_round


class ConstructionSubcontract(models.Model):
    """The trade's allowance, carried onto the engagement.

    A subcontract was typed from nothing, which is why the allowance never
    arrived: the estimate already names every item whose work is to be let
    out and what each was priced at, and that list is exactly the scope
    somebody was retyping from a printout.
    """
    _inherit = 'construction.subcontract'

    estimate_id = fields.Many2one(
        'construction.estimate', string="التقدير", copy=False,
        domain="[('state', 'in', ('approved', 'quoted'))]",
        help="تقدير هذا المشروع. بنوده التي تحمل عنصر «مقاولات من الباطن» "
             "هي ما يمكن تحميله كجدول كميات لهذا العقد.")

    allowance_total = fields.Monetary(
        compute='_compute_allowance_totals', string="إجمالي المخصّص")
    allowance_variance = fields.Monetary(
        compute='_compute_allowance_totals', string="الفرق عن المخصّص")
    allowance_variance_percent = fields.Float(
        compute='_compute_allowance_totals', string="الفرق %")
    certified_allowance = fields.Monetary(
        compute='_compute_allowance_totals', string="مخصّص ما تم اعتماده",
        help="المخصّص الخاص بالكميات المشهودة حتى اليوم. يُقرأ بجانب "
             "«المعتمد حتى اليوم»: الفرق بينهما هو ما خرج عن التسعير فعلاً، "
             "لا ما قد يخرج عنه.")

    @api.depends('boq_line_ids.estimated_cost', 'boq_line_ids.amount',
                 'boq_line_ids.certified_qty',
                 'boq_line_ids.estimated_unit_cost',
                 'boq_line_ids.estimate_share_percent')
    def _compute_allowance_totals(self):
        for sub in self:
            rounding = sub.currency_id.rounding or 0.001
            priced = sub.boq_line_ids.filtered('estimated_unit_cost')
            allowance = float_round(sum(priced.mapped('estimated_cost')),
                                    precision_rounding=rounding)
            engaged = float_round(sum(priced.mapped('amount')),
                                  precision_rounding=rounding)
            sub.allowance_total = allowance
            sub.allowance_variance = float_round(
                allowance - engaged, precision_rounding=rounding)
            sub.allowance_variance_percent = (
                (allowance - engaged) / allowance * 100.0
                if not float_is_zero(allowance, precision_rounding=rounding)
                else 0.0)
            sub.certified_allowance = float_round(
                sum(line.estimated_unit_cost * line.certified_qty
                    * (line.estimate_share_percent or 100.0) / 100.0
                    for line in priced),
                precision_rounding=rounding)

    def action_load_from_estimate(self):
        """One line per item of the estimate that lets work out.

        The rate starts at the allowance, because that is what the company
        decided the work is worth; the buyer then negotiates it, and the
        schedule shows what the negotiation did.
        """
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_(
                "%s ليس مسوّدة. جدول كميات عقد قائم لا يُعاد تحميله.",
                self.name))
        if not self.estimate_id:
            raise UserError(_("اختر التقدير أولاً."))
        if self.boq_line_ids:
            raise UserError(_(
                "%s يحمل %s بنداً بالفعل. التحميل فوقها يضاعف نطاق العمل: "
                "امسحها أولاً إن كان هذا هو المقصود.",
                self.name, len(self.boq_line_ids)))

        values = []
        for item in self.estimate_id.item_ids.sorted(
                key=lambda i: (i.sequence, i.id)):
            subs = item.cost_ids.filtered(lambda c: c.element == 'subcontract')
            amount = sum(subs.mapped('amount'))
            if float_is_zero(amount, precision_rounding=0.001):
                continue
            quantity = item.quantity or 1.0
            unit = amount / quantity
            values.append(fields.Command.create({
                'sequence': item.sequence,
                'code': item.code,
                'name': "، ".join(subs.mapped('name')) or item.name,
                'uom_id': item.uom_id.id if item.uom_id else False,
                'quantity': quantity,
                'rate': unit,
                'estimate_item_id': item.id,
                'estimated_unit_cost': unit,
                'estimated_quantity': quantity,
            }))
        if not values:
            raise UserError(_(
                "%s لا يحمل أي بند فيه عنصر «مقاولات من الباطن»، فلا شيء "
                "يُحمَّل منه.", self.estimate_id.name))
        self.boq_line_ids = values
        self.message_post(body=_(
            "حُمِّل %(count)s بنداً من %(estimate)s بمخصّص %(total)s.",
            count=len(values), estimate=self.estimate_id.name,
            total=f"{self.allowance_total:,.3f} {self.currency_id.name}"))
        return True
