"""Project insurance — CAR, workmen's injury, third party, plant.

A Kuwaiti employer will not let a contractor on site without a Contractors'
All Risks policy naming him, and will not certify a payment on a month the
policy did not cover. So the dates matter more than the premium: a gap of
one week between two policies is a week of work nobody will pay for.
"""
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero, formatLang

POLICY_TYPES = [
    ('car', "تأمين شامل للمقاولين"),
    ('workmen', "إصابات عمل"),
    ('third_party', "مسؤولية مدنية تجاه الغير"),
    ('equipment', "تأمين معدات"),
]

WARNING_DAYS = 30


class ConstructionProjectInsurance(models.Model):
    _name = 'construction.project.insurance'
    _description = "Project Insurance Policy"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'expiry_date, id desc'

    name = fields.Char(
        string="رقم الوثيقة", required=True, copy=False, tracking=True,
        help="رقم وثيقة التأمين كما أصدرتها الشركة.")
    contract_id = fields.Many2one(
        'construction.contract', string="العقد", required=True, index=True,
        ondelete='restrict', tracking=True)
    project_id = fields.Many2one(related='contract_id.project_id', store=True,
                                 string="المشروع", index=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    insurer_name = fields.Char(string="شركة التأمين", required=True,
                               tracking=True)
    policy_type = fields.Selection(
        POLICY_TYPES, string="نوع التأمين", required=True, tracking=True)
    insured_amount = fields.Monetary(
        string="مبلغ التأمين", required=True, tracking=True,
        help="الحد الأقصى الذي تغطيه الوثيقة.")
    premium_amount = fields.Monetary(
        string="قسط التأمين", tracking=True,
        help="ما دُفع للشركة عن المدة. مصروف على المشروع.")
    start_date = fields.Date(string="بداية التغطية", required=True,
                             default=fields.Date.context_today, tracking=True)
    expiry_date = fields.Date(string="نهاية التغطية", required=True,
                              index=True, tracking=True)
    days_to_expiry = fields.Integer(
        string="الأيام المتبقية", compute='_compute_days_to_expiry',
        search='_search_days_to_expiry')
    state = fields.Selection(
        [('draft', "مسوّدة"), ('active', "سارية"), ('expired', "منتهية")],
        default='draft', required=True, tracking=True, copy=False,
        string="الحالة")
    note = fields.Text(string="ملاحظات")

    _policy_unique = models.Constraint(
        'unique(name, insurer_name, company_id)',
        "رقم الوثيقة مُسجَّل مرتين لنفس الشركة.")

    @api.depends('expiry_date')
    def _compute_days_to_expiry(self):
        today = fields.Date.context_today(self)
        for policy in self:
            policy.days_to_expiry = (
                (policy.expiry_date - today).days if policy.expiry_date else 0)

    def _search_days_to_expiry(self, operator, value):
        today = fields.Date.context_today(self)
        if operator not in ('<', '<=', '>', '>=', '=', '!='):
            raise UserError(_("لا يمكن البحث بهذه الطريقة في الأيام المتبقية."))
        return [('expiry_date', operator,
                 today + relativedelta(days=value))]

    @api.constrains('insured_amount', 'premium_amount')
    def _check_amounts_are_not_negative(self):
        for policy in self:
            for value, label in ((policy.insured_amount, _("مبلغ التأمين")),
                                 (policy.premium_amount, _("قسط التأمين"))):
                if float_compare(value, 0.0, precision_digits=3) < 0:
                    raise ValidationError(_("%s لا يكون سالباً.", label))

    @api.constrains('start_date', 'expiry_date')
    def _check_cover_runs_forward(self):
        for policy in self:
            if policy.start_date and policy.expiry_date \
                    and policy.expiry_date < policy.start_date:
                raise ValidationError(_(
                    "%s تنتهي تغطيتها قبل أن تبدأ.", policy.name))

    def _money(self, amount):
        self.ensure_one()
        return formatLang(self.env, amount, currency_obj=self.currency_id)

    def _activate_blockers(self):
        self.ensure_one()
        blockers = []
        if self.state != 'draft':
            blockers.append(_("الوثيقة ليست مسوّدة."))
        if float_is_zero(self.insured_amount, precision_digits=3):
            blockers.append(_("الوثيقة بلا مبلغ تأمين."))
        return blockers

    def action_activate(self):
        for policy in self:
            blockers = policy._activate_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s:\n\n%(blockers)s", name=policy.name,
                    blockers="\n".join("• %s" % b for b in blockers)))
            policy.state = 'active'
            policy.message_post(body=_(
                "<p>الوثيقة سارية: %(amount)s من %(insurer)s حتى "
                "%(date)s.</p>",
                amount=policy._money(policy.insured_amount),
                insurer=policy.insurer_name, date=policy.expiry_date))
        return True

    def action_draft(self):
        self.write({'state': 'draft'})
        return True

    @api.model
    def _cron_check_expiry(self):
        """Expire what has lapsed, ask about what is about to.

        Written as the guarantee's cron is, and for the same reason: an
        activity once per policy per expiry date rather than once a day.
        """
        today = fields.Date.context_today(self)
        lapsed = self.search([('state', '=', 'active'),
                              ('expiry_date', '<', today)])
        for policy in lapsed:
            policy.state = 'expired'
            policy.message_post(body=_(
                "<p>انتهت التغطية في %(date)s دون تجديد.</p>",
                date=policy.expiry_date))

        soon = self.search([
            ('state', '=', 'active'),
            ('expiry_date', '>=', today),
            ('expiry_date', '<=', today + relativedelta(days=WARNING_DAYS)),
        ])
        raised = 0
        summary = _("وثيقة تأمين قاربت الانتهاء")
        activity_type = self.env.ref('mail.mail_activity_data_todo',
                                     raise_if_not_found=False)
        for policy in soon:
            already = self.env['mail.activity'].sudo().search_count([
                ('res_model', '=', self._name), ('res_id', '=', policy.id),
                ('summary', '=', summary),
                ('date_deadline', '=', policy.expiry_date),
            ])
            if already:
                continue
            policy.activity_schedule(
                activity_type_id=activity_type.id if activity_type else False,
                summary=summary,
                date_deadline=policy.expiry_date,
                note=_("%(name)s من %(insurer)s على %(contract)s تنتهي في "
                       "%(date)s. يوم واحد بلا تغطية هو يوم عمل لا يُعتمد.",
                       name=policy.name, insurer=policy.insurer_name,
                       contract=policy.contract_id.display_name,
                       date=policy.expiry_date),
                user_id=(policy.project_id.sudo().user_id.id
                         or policy.create_uid.id or self.env.uid),
            )
            raised += 1
        return len(lapsed), raised
