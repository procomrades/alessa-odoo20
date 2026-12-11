"""سجل المناقصات والعطاءات - the register of what we are bidding for.

Everything before a contract exists. A Kuwaiti contractor buys documents
for a tender he may not bid, bids a figure he may not win, and keeps the
bid open for ninety days during which his costs move and his bond sits
with the bank. The register's job is to make all four of those visible
while there is still a decision to make: what closes when, what we put in,
what the others put in, and what it cost us to find out.

Two shapes chosen on purpose:

* The bid amount is typed, not computed from the estimate. What went into
  the envelope is a fact, and it is routinely not the estimate's figure -
  a discount is decided in the last hour, by people looking at the
  competition rather than at the cost sheet. So the estimate is where the
  figure came from and the bid is what was submitted, and when they differ
  the register says so instead of quietly showing one as the other.
* The rank is computed from the amounts. A typed rank is a second fact
  that disagrees with the first the moment a figure is corrected, and the
  question a contractor actually asks after an opening - where did we come
  - is arithmetic, not data entry.
"""
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero, formatLang

UNNUMBERED = ('/', 'New', "جديد")

# How a Kuwaiti contractor is invited to price work.
TENDER_TYPES = [
    ('public_capt', "مناقصة عامة - الجهاز المركزي للمناقصات"),
    ('limited', "مناقصة محدودة"),
    ('direct', "ممارسة / أمر مباشر"),
    ('private', "قطاع خاص / قسائم"),
]

LOSS_REASONS = [
    ('price', "السعر أعلى من الفائز"),
    ('prequalification', "لم نجتز التأهيل"),
    ('documents', "نقص في مستندات التقديم"),
    ('late', "تقديم متأخر عن موعد الإغلاق"),
    ('technical', "رفض فني للعرض"),
    ('cancelled_by_client', "ألغى صاحب العمل المناقصة"),
    ('withdrew', "انسحبنا"),
]

# Notice periods. Five days before the envelopes close is the last point at
# which a missing certificate can still be fetched; fourteen before the bid
# validity lapses is the notice a bank wants to extend the bond with it.
SUBMISSION_NOTICE_DAYS = 5
VALIDITY_NOTICE_DAYS = 14


class ConstructionTender(models.Model):
    _name = 'construction.tender'
    _description = "Construction Tender"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'submission_deadline desc, id desc'

    name = fields.Char(
        required=True, copy=False, default=lambda s: _("جديد"), tracking=True,
        string="رقم المناقصة",
        help="رقم المناقصة كما أعلنته الجهة. وهو المرجع الذي تُراجَع به، "
             "فلا يُخترع ولا يتكرّر.")
    title = fields.Char(required=True, tracking=True, string="اسم المشروع")
    tender_type = fields.Selection(
        TENDER_TYPES, required=True, default='public_capt', tracking=True,
        string="نوع المناقصة")
    client_id = fields.Many2one('res.partner', required=True, tracking=True,
                                string="صاحب العمل")
    consultant_id = fields.Many2one('res.partner', tracking=True,
                                    string="الاستشاري")
    lead_id = fields.Many2one('crm.lead', tracking=True, string="الفرصة",
                              help="الفرصة التي جاءت منها المناقصة، إن وُجدت.")
    estimate_id = fields.Many2one(
        'construction.estimate', tracking=True, copy=False,
        string="التقدير",
        help="التقدير الذي سُعِّر منه العطاء. العطاء المقدَّم قد يخالفه، "
             "وذلك ما يُقال لا ما يُخفى.")
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company,
                                 string="الشركة")
    currency_id = fields.Many2one(related='company_id.currency_id')

    document_fee = fields.Monetary(
        tracking=True, string="رسوم وثائق المناقصة",
        help="ما دُفع لشراء الوثائق. مصروف لا يُسترد، ويُحسب في تكلفة "
             "المناقصات الخاسرة.")
    announcement_date = fields.Date(tracking=True, string="تاريخ الإعلان")
    site_visit_date = fields.Datetime(tracking=True, string="موعد زيارة الموقع")
    clarification_deadline = fields.Date(
        tracking=True, string="آخر موعد للاستفسارات",
        help="بعده لا يُقبل استفسار، فما لم يُسأل عنه يُسعَّر على المسؤولية.")
    submission_deadline = fields.Datetime(
        required=True, tracking=True, index=True,
        string="موعد إغلاق المظاريف",
        help="ساعة إغلاق المظاريف. دقيقة بعدها ترفض المظروف كاملاً.")
    validity_days = fields.Integer(
        default=90, required=True, tracking=True, string="مدة سريان العطاء",
        help="المدة التي يبقى العطاء ملزِماً لنا بعد الإغلاق. تسعون يوماً "
             "هي المعتاد في مناقصات الجهاز المركزي.")
    validity_expiry_date = fields.Date(
        compute='_compute_validity_expiry', store=True, index=True,
        string="انتهاء سريان العطاء",
        help="محسوب من الإغلاق زائداً مدة السريان، فلا يُكتب رقمان "
             "لحقيقة واحدة.")
    days_to_submission = fields.Integer(
        compute='_compute_countdowns', search='_search_days_to_submission',
        string="الأيام حتى الإغلاق")
    days_to_validity_expiry = fields.Integer(
        compute='_compute_countdowns', string="الأيام حتى انتهاء السريان")

    our_bid_amount = fields.Monetary(tracking=True, string="قيمة عطائنا",
                                     help="ما كُتب في المظروف.")
    winning_bid_amount = fields.Monetary(tracking=True,
                                         string="قيمة العطاء الفائز")
    winner_name = fields.Char(tracking=True, string="المقاول الفائز")
    loss_reason = fields.Selection(LOSS_REASONS, tracking=True,
                                   string="سبب الخسارة")
    loss_note = fields.Text(string="تفصيل الخسارة")

    competitor_ids = fields.One2many(
        'construction.tender.competitor', 'tender_id', string="المنافسون")
    checklist_ids = fields.One2many(
        'construction.tender.checklist', 'tender_id', string="مستندات التقديم")

    lowest_bid_amount = fields.Monetary(
        compute='_compute_standing', string="أقل عطاء",
        help="أقل عطاء في محضر الفتح، عطاؤنا محسوباً معه.")
    our_rank = fields.Integer(
        compute='_compute_standing', string="ترتيبنا",
        help="ترتيب عطائنا بين العطاءات المفتوحة تصاعدياً. صفرٌ قبل الفتح.")
    bid_count = fields.Integer(compute='_compute_standing',
                               string="عدد العطاءات")
    gap_to_lowest = fields.Monetary(
        compute='_compute_standing', string="الفرق عن أقل عطاء",
        help="كم كان عطاؤنا أعلى من أقل عطاء. الرقم الذي يُتعلَّم منه.")
    estimate_sell_total = fields.Monetary(
        related='estimate_id.sell_total', string="سعر التقدير")
    bid_vs_estimate = fields.Monetary(
        compute='_compute_standing', string="فرق العطاء عن التقدير")
    documents_ready = fields.Boolean(compute='_compute_documents',
                                     string="المستندات جاهزة")
    documents_outstanding = fields.Integer(compute='_compute_documents',
                                           string="مستندات ناقصة")

    state = fields.Selection(
        [('identified', "مرصودة"),
         ('docs_purchased', "الوثائق مُشتراة"),
         ('estimating', "تحت التسعير"),
         ('submitted', "مُقدَّمة"),
         ('under_evaluation', "تحت التقييم"),
         ('awarded', "فُزنا بها"),
         ('lost', "خسرناها"),
         ('cancelled', "ملغاة")],
        default='identified', required=True, tracking=True, copy=False,
        string="الحالة")
    submitted_on = fields.Datetime(readonly=True, copy=False,
                                   string="وقت التقديم")
    submit_blockers = fields.Html(
        compute='_compute_submit_blockers', string="ما يمنع التقديم",
        help="ما يرفضه التقديم، مقروءاً من المصدر نفسه الذي يرفع منه الرفض.")

    _name_unique = models.Constraint(
        'unique(name, company_id)',
        "رقم المناقصة مُسجَّل مرتين في الشركة نفسها.")

    # ------------------------------------------------------------------
    # computes
    # ------------------------------------------------------------------
    @api.depends('submission_deadline', 'validity_days')
    def _compute_validity_expiry(self):
        for tender in self:
            tender.validity_expiry_date = (
                (tender.submission_deadline.date()
                 + relativedelta(days=tender.validity_days or 0))
                if tender.submission_deadline else False)

    @api.depends('submission_deadline', 'validity_expiry_date')
    def _compute_countdowns(self):
        today = fields.Date.context_today(self)
        for tender in self:
            tender.days_to_submission = (
                (tender.submission_deadline.date() - today).days
                if tender.submission_deadline else 0)
            tender.days_to_validity_expiry = (
                (tender.validity_expiry_date - today).days
                if tender.validity_expiry_date else 0)

    def _search_days_to_submission(self, operator, value):
        today = fields.Date.context_today(self)
        if operator not in ('<', '<=', '>', '>=', '=', '!='):
            raise UserError(_("لا يمكن البحث بهذه الطريقة في الأيام المتبقية."))
        # days = deadline - today, so the operator carries over unchanged.
        return [('submission_deadline', operator,
                 fields.Datetime.to_datetime(
                     today + relativedelta(days=value + 1)))]

    @api.depends('competitor_ids.amount', 'our_bid_amount')
    def _compute_standing(self):
        """Where our bid came, counting it among the others.

        Our own bid is in the ranking rather than beside it. A list of
        competitors that leaves us out answers "who bid what" and not "did
        we win", and the second is the question the opening is attended
        for.
        """
        for tender in self:
            amounts = [a for a in tender.competitor_ids.mapped('amount')
                       if not float_is_zero(a, precision_digits=3)]
            ours = tender.our_bid_amount
            if not float_is_zero(ours, precision_digits=3):
                amounts.append(ours)
            tender.bid_count = len(amounts)
            tender.lowest_bid_amount = min(amounts) if amounts else 0.0
            tender.our_rank = (
                sorted(amounts).index(ours) + 1
                if amounts and not float_is_zero(ours, precision_digits=3)
                else 0)
            tender.gap_to_lowest = (
                ours - tender.lowest_bid_amount
                if tender.our_rank else 0.0)
            tender.bid_vs_estimate = (
                ours - tender.estimate_sell_total
                if tender.estimate_id else 0.0)

    @api.depends('checklist_ids.is_ready', 'checklist_ids.is_mandatory',
                 'checklist_ids.is_expired')
    def _compute_documents(self):
        for tender in self:
            missing = tender._outstanding_documents()
            tender.documents_outstanding = len(missing)
            tender.documents_ready = not missing

    @api.depends('state', 'checklist_ids.is_ready', 'checklist_ids.is_expired',
                 'our_bid_amount', 'submission_deadline')
    def _compute_submit_blockers(self):
        for tender in self:
            blockers = (tender._submit_blockers()
                        if tender.state in ('identified', 'docs_purchased',
                                            'estimating') else [])
            tender.submit_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    # ------------------------------------------------------------------
    # constraints
    # ------------------------------------------------------------------
    @api.constrains('validity_days')
    def _check_validity_is_positive(self):
        for tender in self:
            if tender.validity_days <= 0:
                raise ValidationError(_(
                    "مدة سريان العطاء تكون أياماً موجبة، لا %(days)s.",
                    days=tender.validity_days))

    @api.constrains('our_bid_amount', 'winning_bid_amount', 'document_fee')
    def _check_amounts_are_not_negative(self):
        for tender in self:
            for value, label in ((tender.our_bid_amount, _("قيمة عطائنا")),
                                 (tender.winning_bid_amount,
                                  _("قيمة العطاء الفائز")),
                                 (tender.document_fee,
                                  _("رسوم وثائق المناقصة"))):
                if float_compare(value, 0.0, precision_digits=3) < 0:
                    raise ValidationError(_("%s لا تكون سالبة.", label))

    @api.constrains('announcement_date', 'clarification_deadline',
                    'submission_deadline')
    def _check_dates_run_in_order(self):
        for tender in self:
            if (tender.clarification_deadline and tender.submission_deadline
                    and tender.clarification_deadline
                    > tender.submission_deadline.date()):
                raise ValidationError(_(
                    "آخر موعد للاستفسارات بعد إغلاق المظاريف. الاستفسار "
                    "يُسأل قبل التسعير لا بعد التقديم."))
            if (tender.announcement_date and tender.submission_deadline
                    and tender.announcement_date
                    > tender.submission_deadline.date()):
                raise ValidationError(_(
                    "%s تُغلق قبل أن تُعلن.", tender.name))

    @api.constrains('estimate_id', 'company_id')
    def _check_estimate_company(self):
        for tender in self:
            estimate = tender.estimate_id
            if estimate and estimate.company_id != tender.company_id:
                raise ValidationError(_(
                    "%(estimate)s تقدير تابع لـ%(owner)s، والمناقصة على "
                    "%(company)s.",
                    estimate=estimate.display_name,
                    owner=estimate.company_id.display_name,
                    company=tender.company_id.display_name))

    # ------------------------------------------------------------------
    # the rules, in one place
    # ------------------------------------------------------------------
    def _money(self, amount):
        self.ensure_one()
        return formatLang(self.env, amount, currency_obj=self.currency_id)

    def _outstanding_documents(self):
        """The mandatory papers that are not ready, or are out of date."""
        self.ensure_one()
        return self.checklist_ids.filtered(
            lambda d: d.is_mandatory and (not d.is_ready or d.is_expired))

    def _submit_blockers(self):
        """What refuses the submission of this tender, in plain words.

        A tender refused at the window is refused whole: the envelope comes
        back unopened and the document fee and the weeks of pricing are
        gone. So everything that would cause that is said here, on the
        screen, while there is still time to fetch a certificate.
        """
        self.ensure_one()
        blockers = []
        if self.state not in ('identified', 'docs_purchased', 'estimating'):
            blockers.append(_("المناقصة ليست في مرحلة تسبق التقديم."))
        if float_is_zero(self.our_bid_amount, precision_digits=3):
            blockers.append(_(
                "لا قيمة للعطاء. المظروف بلا سعر يُرفض عند الفتح."))
        if not self.submission_deadline:
            blockers.append(_("لا موعد إغلاق مسجَّل."))
        missing = self._outstanding_documents()
        if missing:
            blockers.append(_(
                "%(count)s من المستندات الإلزامية غير جاهزة أو منتهية: "
                "%(names)s.",
                count=len(missing),
                names="، ".join(missing.mapped('display_name'))))
        if not self.checklist_ids:
            blockers.append(_(
                "لا قائمة مستندات. أضف القائمة الإلزامية قبل التقديم."))
        return blockers

    def _warnings(self):
        """Said, not refused: facts worth reading before pressing."""
        self.ensure_one()
        said = []
        if self.submission_deadline and self.state in (
                'identified', 'docs_purchased', 'estimating'):
            days = self.days_to_submission
            if days < 0:
                said.append(_(
                    "مضى موعد الإغلاق منذ %(days)s يوماً.", days=abs(days)))
            elif days <= SUBMISSION_NOTICE_DAYS:
                said.append(_(
                    "يُغلق المظروف بعد %(days)s يوماً.", days=days))
        if self.estimate_id and not float_is_zero(
                self.bid_vs_estimate, precision_digits=3):
            said.append(_(
                "العطاء يخالف التقدير بـ%(amount)s. وهذا مقصود عادةً - "
                "الخصم يُقرَّر في الساعة الأخيرة - لكنه يُقال.",
                amount=self._money(self.bid_vs_estimate)))
        if self.state in ('submitted', 'under_evaluation') \
                and self.validity_expiry_date:
            days = self.days_to_validity_expiry
            if days <= VALIDITY_NOTICE_DAYS:
                said.append(_(
                    "سريان العطاء ينتهي بعد %(days)s يوماً، في %(date)s.",
                    days=days, date=self.validity_expiry_date))
        return said

    def _refuse(self, blockers):
        self.ensure_one()
        if blockers:
            raise UserError(_(
                "%(name)s:\n\n%(blockers)s", name=self.name,
                blockers="\n".join("• %s" % b for b in blockers)))

    # ------------------------------------------------------------------
    # the lifecycle
    # ------------------------------------------------------------------
    def _draw_number(self):
        self.ensure_one()
        if not self.name or self.name in UNNUMBERED:
            self.name = self.env['ir.sequence'].next_by_code(
                'construction.tender') or _("جديد")

    def action_purchase_documents(self):
        """The documents are bought; the mandatory checklist comes with them."""
        for tender in self:
            if tender.state != 'identified':
                raise UserError(_("%s ليست مرصودة.", tender.name))
            tender._draw_number()
            tender.state = 'docs_purchased'
            tender._seed_checklist()
            tender.message_post(body=_(
                "<p>شُتريت الوثائق بـ%(fee)s.</p>",
                fee=tender._money(tender.document_fee)))

    def action_start_estimating(self):
        for tender in self:
            if tender.state not in ('identified', 'docs_purchased'):
                raise UserError(_(
                    "%s تجاوزت مرحلة التسعير.", tender.name))
            tender._draw_number()
            tender.state = 'estimating'

    def action_submit(self):
        for tender in self:
            tender._refuse(tender._submit_blockers())
            tender._draw_number()
            tender.write({'state': 'submitted',
                          'submitted_on': fields.Datetime.now()})
            tender.message_post(body=_(
                "<p>قُدِّم العطاء بـ%(amount)s، وسريانه حتى %(date)s.</p>",
                amount=tender._money(tender.our_bid_amount),
                date=tender.validity_expiry_date))

    def action_open_envelopes(self):
        """Envelopes opened: the tender is now being evaluated."""
        for tender in self:
            if tender.state != 'submitted':
                raise UserError(_("%s غير مُقدَّمة.", tender.name))
            tender.state = 'under_evaluation'

    def action_award(self):
        for tender in self:
            if tender.state not in ('submitted', 'under_evaluation'):
                raise UserError(_(
                    "%s لم تُقدَّم، فلا تُرسى علينا.", tender.name))
            tender.write({'state': 'awarded', 'loss_reason': False,
                          'winner_name': tender.company_id.display_name,
                          'winning_bid_amount': tender.our_bid_amount})
            tender.message_post(body=_(
                "<p>أُرسيت علينا بـ%(amount)s.</p>",
                amount=tender._money(tender.our_bid_amount)))

    def action_lose(self):
        for tender in self:
            tender._refuse(tender._lose_blockers())
            tender.state = 'lost'
            tender.message_post(body=_(
                "<p>خسرناها: %(reason)s. الفائز %(winner)s بـ%(amount)s، "
                "وعطاؤنا كان %(ours)s.</p>",
                reason=dict(LOSS_REASONS).get(tender.loss_reason,
                                              tender.loss_reason),
                winner=tender.winner_name or _("غير معروف"),
                amount=tender._money(tender.winning_bid_amount),
                ours=tender._money(tender.our_bid_amount)))

    def _lose_blockers(self):
        """A loss with no reason teaches nothing, so the reason is required."""
        self.ensure_one()
        blockers = []
        if self.state in ('awarded', 'lost', 'cancelled'):
            blockers.append(_("المناقصة مُقفلة بالفعل."))
        if not self.loss_reason:
            blockers.append(_(
                "لا سبب للخسارة. المناقصة الخاسرة بلا سبب لا يُتعلَّم منها "
                "شيء، وهذا السجل يُقرأ لهذا."))
        return blockers

    def action_cancel(self):
        for tender in self:
            if tender.state == 'awarded':
                raise UserError(_(
                    "%s أُرسيت علينا، فلا تُلغى. سجّل الإلغاء على العقد.",
                    tender.name))
            tender.state = 'cancelled'

    def action_reset(self):
        for tender in self:
            if tender.state == 'awarded':
                raise UserError(_(
                    "%s أُرسيت علينا، ولا تُعاد. العقد قائم عليها.",
                    tender.name))
            tender.state = 'identified'

    # ------------------------------------------------------------------
    # the checklist
    # ------------------------------------------------------------------
    def _seed_checklist(self):
        """The papers a Kuwaiti tender is refused without, once each."""
        Checklist = self.env['construction.tender.checklist']
        for tender in self:
            have = set(tender.checklist_ids.mapped('document_type'))
            Checklist.create([
                {'tender_id': tender.id, 'document_type': kind}
                for kind, _label in Checklist._mandatory_types()
                if kind not in have
            ])

    def action_seed_checklist(self):
        self._seed_checklist()
        return True

    # ------------------------------------------------------------------
    # the estimate
    # ------------------------------------------------------------------
    def action_open_estimate(self):
        """Open the tender's estimate, making one if there is none yet."""
        self.ensure_one()
        if not self.estimate_id:
            self.estimate_id = self.env['construction.estimate'].create({
                'title': self.title,
                'partner_id': self.client_id.id,
                'opportunity_id': self.lead_id.id,
                'company_id': self.company_id.id,
            })
            if self.state == 'docs_purchased':
                self.state = 'estimating'
        return {
            'type': 'ir.actions.act_window',
            'name': _("تقدير %s", self.name),
            'res_model': 'construction.estimate',
            'res_id': self.estimate_id.id,
            'view_mode': 'form',
        }

    def action_pull_bid_from_estimate(self):
        """Copy the estimate's selling total into the bid, once, on request.

        Not a compute and not automatic. What goes into the envelope is a
        decision somebody makes and signs for, and an amount that silently
        followed the estimate would change after submission the moment an
        item was re-priced - rewriting what we are recorded as having bid.
        """
        for tender in self:
            if not tender.estimate_id:
                raise UserError(_(
                    "%s بلا تقدير، فلا يُنقل منه سعر.", tender.name))
            tender.our_bid_amount = tender.estimate_id.sell_total
            tender.message_post(body=_(
                "<p>نُقلت قيمة العطاء من %(estimate)s: %(amount)s.</p>",
                estimate=tender.estimate_id.display_name,
                amount=tender._money(tender.our_bid_amount)))
        return True

    # ------------------------------------------------------------------
    # the daily round
    # ------------------------------------------------------------------
    @api.model
    def _cron_check_deadlines(self):
        """Ask about what closes soon, and about bids about to lapse.

        One activity per tender per deadline, not one a day: a daily cron
        that raises a fresh activity every morning is a cron everybody
        learns to ignore, and then the one that mattered is ignored too.
        """
        today = fields.Date.context_today(self)
        raised = 0

        closing = self.search([
            ('state', 'in', ('identified', 'docs_purchased', 'estimating')),
            ('submission_deadline', '>=', fields.Datetime.to_datetime(today)),
            ('submission_deadline', '<=', fields.Datetime.to_datetime(
                today + relativedelta(days=SUBMISSION_NOTICE_DAYS + 1))),
        ])
        for tender in closing:
            if tender._schedule_activity(
                    _("إغلاق مظاريف مناقصة قارب"),
                    tender.submission_deadline.date(),
                    _("%(name)s - %(title)s تُغلق في %(date)s. "
                      "والناقص اليوم: %(missing)s.",
                      name=tender.name, title=tender.title,
                      date=tender.submission_deadline,
                      missing=("، ".join(
                          tender._outstanding_documents()
                          .mapped('display_name'))
                          or _("لا شيء")))):
                raised += 1

        lapsing = self.search([
            ('state', 'in', ('submitted', 'under_evaluation')),
            ('validity_expiry_date', '>=', today),
            ('validity_expiry_date', '<=',
             today + relativedelta(days=VALIDITY_NOTICE_DAYS)),
        ])
        for tender in lapsing:
            if tender._schedule_activity(
                    _("سريان عطاء قارب الانتهاء"),
                    tender.validity_expiry_date,
                    _("%(name)s - سريان عطائنا بـ%(amount)s ينتهي في "
                      "%(date)s. بعده لا نكون ملزَمين، وتمديده قرار "
                      "يُتخذ لا يُترك.",
                      name=tender.name,
                      amount=tender._money(tender.our_bid_amount),
                      date=tender.validity_expiry_date)):
                raised += 1
        return raised

    def _schedule_activity(self, summary, deadline, note):
        self.ensure_one()
        if not deadline:
            return False
        already = self.env['mail.activity'].sudo().search_count([
            ('res_model', '=', self._name), ('res_id', '=', self.id),
            ('summary', '=', summary), ('date_deadline', '=', deadline),
        ])
        if already:
            return False
        activity_type = self.env.ref('mail.mail_activity_data_todo',
                                     raise_if_not_found=False)
        self.activity_schedule(
            activity_type_id=activity_type.id if activity_type else False,
            summary=summary, date_deadline=deadline, note=note,
            user_id=self.create_uid.id or self.env.uid)
        return True
