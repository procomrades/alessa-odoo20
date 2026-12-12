from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_is_zero, float_round


class ConstructionSubcontractBoq(models.Model):
    """What this line of subcontracted work was priced at.

    The estimate holds it as a cost element inside the item it belongs to:
    the block work item carries its own subcontract figure, the paint item
    carries another. A subcontract is engaged against those figures, so the
    figure belongs on the subcontract's own schedule, where the engaged rate
    can be read against it.

    Frozen, like the customer side: what the subcontract was signed against
    does not move when the estimate is repriced for the next villa.
    """
    _inherit = 'construction.subcontract.boq'

    estimate_item_id = fields.Many2one(
        'construction.estimate.item', string="بند التقدير", readonly=True,
        copy=False, index='btree_not_null', ondelete='set null',
        help="البند الذي حمل مخصّص هذه الأعمال في التقدير.")
    estimate_id = fields.Many2one(
        related='estimate_item_id.estimate_id', string="التقدير", store=True)

    estimate_share_percent = fields.Float(
        string="حصّة هذا العقد من المخصّص %", default=100.0,
        help="ما يغطّيه هذا البند من مخصّص بند التقدير. تجزئة العمل بين "
             "مقاولَين من الباطن تعني أن لكل منهما حصّة، ومجموع الحصص على "
             "بند تقدير واحد لا يزيد على مئة: وإلا طالب كلٌّ منهما بالمخصّص "
             "كاملاً وبدا العقدان داخل المخصّص وهما خارجه.")

    estimated_unit_cost = fields.Monetary(
        string="مخصّص الوحدة", readonly=True, copy=False,
        help="تكلفة الوحدة المخصَّصة لهذه الأعمال وقت التسعير، محفوظة كما "
             "كانت لا مقروءة من التقدير.")
    estimated_quantity = fields.Float(
        string="الكمية المخصَّصة", digits='Product Unit', readonly=True,
        copy=False)

    estimated_cost = fields.Monetary(
        compute='_compute_allowance', store=True, string="المخصّص")
    estimated_variance = fields.Monetary(
        compute='_compute_allowance', store=True, string="الفرق عن المخصّص",
        help="المخصّص ناقص قيمة العقد. سالبٌ يعني أن ما تعاقدنا عليه يزيد "
             "على ما سعّرنا الأعمال به.")
    estimated_variance_percent = fields.Float(
        compute='_compute_allowance', store=True, string="الفرق %")
    is_quantity_renegotiated = fields.Boolean(
        compute='_compute_allowance', store=True,
        string="الكمية تغيّرت بعد التقدير")

    @api.depends('estimated_unit_cost', 'estimated_quantity', 'quantity',
                 'amount', 'estimate_share_percent')
    def _compute_allowance(self):
        for line in self:
            rounding = line.currency_id.rounding or 0.001
            share = (line.estimate_share_percent or 100.0) / 100.0
            allowance = float_round(
                line.estimated_unit_cost * line.quantity * share,
                precision_rounding=rounding)
            if float_is_zero(line.estimated_unit_cost,
                             precision_rounding=rounding):
                # no allowance behind this line: it makes no claim either way.
                # Reporting the engaged value as a whole overrun because
                # nothing was priced is worse than reporting nothing.
                line.estimated_cost = 0.0
                line.estimated_variance = 0.0
                line.estimated_variance_percent = 0.0
                line.is_quantity_renegotiated = False
                continue
            line.estimated_cost = allowance
            line.estimated_variance = float_round(
                allowance - line.amount, precision_rounding=rounding)
            line.estimated_variance_percent = (
                line.estimated_variance / allowance * 100.0
                if not float_is_zero(allowance, precision_rounding=rounding)
                else 0.0)
            line.is_quantity_renegotiated = bool(
                line.estimated_quantity
                and float_compare(line.quantity, line.estimated_quantity,
                                  precision_digits=3))

    @api.constrains('estimate_share_percent')
    def _check_share(self):
        for line in self:
            if not 0.0 < line.estimate_share_percent <= 100.0:
                raise ValidationError(_(
                    "%s: حصّة العقد من المخصّص تكون بين صفر ومئة.", line.name))

    @api.constrains('estimate_item_id', 'estimate_share_percent')
    def _check_share_not_overcommitted(self):
        """One allowance cannot be spent twice.

        A trade split between two subcontractors is ordinary; the same
        allowance counted in full against both is how two subcontracts each
        look comfortably inside a figure they jointly exceed.
        """
        for line in self:
            item = line.estimate_item_id
            if not item:
                continue
            siblings = self.sudo().search([
                ('estimate_item_id', '=', item.id), ('id', '!=', line.id)])
            total = line.estimate_share_percent + sum(
                siblings.mapped('estimate_share_percent'))
            if float_compare(total, 100.0, precision_digits=2) > 0:
                raise ValidationError(_(
                    "مخصّص %(item)s موزّع بالفعل على %(others)s بما مجموعه "
                    "%(spent)s%%. إضافة %(share)s%% تجعله %(total)s%%، "
                    "فيُحسب المخصّص الواحد مرتين.",
                    item=item.name,
                    others=", ".join(
                        siblings.mapped('subcontract_id.name')) or "-",
                    spent=f"{total - line.estimate_share_percent:,.2f}",
                    share=f"{line.estimate_share_percent:,.2f}",
                    total=f"{total:,.2f}"))
