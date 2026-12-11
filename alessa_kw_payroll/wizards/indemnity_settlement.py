from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, formatLang

from ..models.kw_gratuity import TERMINATION_REASONS


class ConstructionIndemnitySettlement(models.Model):
    """The end-of-service settlement, with its workings on its face.

    Not a transient wizard. A settlement is the document a departing
    employee is paid against and the one an inspector asks for: it has to
    survive the session that produced it, carry the figures it was agreed
    at, and name the articles it was computed under. A transient model
    would throw all of that away at the next cleanup.

    Everything numeric comes from compute_gratuity, so the screen cannot
    disagree with the law module, and the posted entry cannot disagree
    with the screen.
    """
    _name = 'construction.indemnity.settlement'
    _description = "End of Service Settlement"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'termination_date desc, id desc'

    name = fields.Char(required=True, copy=False, readonly=True,
                       default=lambda s: _("جديد"), tracking=True)
    employee_id = fields.Many2one(
        'hr.employee', required=True, tracking=True, string="الموظف",
        domain="[('company_id', 'in', [company_id, False])]")
    version_id = fields.Many2one(
        'hr.version', string="سجل الموظف", tracking=True,
        domain="[('employee_id', '=', employee_id)]",
        help="السجل الذي تُقرأ منه شروط الأجر. يُترك فارغاً فيُقرأ السجل "
             "الساري للموظف.")
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')

    hire_date = fields.Date(string="تاريخ التعيين", tracking=True)
    termination_date = fields.Date(
        string="تاريخ انتهاء الخدمة", required=True, tracking=True,
        default=fields.Date.context_today)
    termination_reason = fields.Selection(
        TERMINATION_REASONS, string="سبب انتهاء الخدمة", required=True,
        default='resignation', tracking=True)
    wage_type = fields.Selection(
        [('monthly', "شهري"), ('daily', "يومي / أسبوعي / بالساعة / بالقطعة")],
        string="نوع الأجر", required=True, default='monthly', tracking=True)
    contract_term = fields.Selection(
        [('indefinite', "غير محدد المدة"), ('fixed_term', "محدد المدة")],
        string="نوع العقد", required=True, default='indefinite', tracking=True)
    last_full_salary = fields.Monetary(
        string="الأجر الكامل الأخير", tracking=True,
        help="الأجر الأساسي مع البدلات الثابتة (مادة ٥١). لا تدخل فيه "
             "العمولات المتغيرة ولا العمل الإضافي.")
    unused_leave_days = fields.Float(
        string="أيام الإجازة غير المستنفدة", digits='Product Unit',
        tracking=True, help="تُصرف نقداً بالأجر اليومي (مادة ٧٣).")

    # --- what the calculation found -----------------------------------
    years_of_service = fields.Float(string="سنوات الخدمة", readonly=True,
                                    digits=(10, 3))
    excluded_service_days = fields.Float(
        string="أيام مستثناة من الخدمة", readonly=True, digits='Product Unit')
    entitled_days = fields.Float(string="الأيام المستحقة", readonly=True,
                                 digits=(10, 2))
    daily_wage = fields.Monetary(string="الأجر اليومي (÷٢٦)", readonly=True)
    gratuity_uncapped = fields.Monetary(string="المكافأة قبل السقف",
                                        readonly=True)
    cap_amount = fields.Monetary(string="السقف القانوني", readonly=True)
    cap_applied = fields.Boolean(string="طُبّق السقف", readonly=True)
    gratuity_before_tier = fields.Monetary(string="المكافأة قبل الشريحة",
                                           readonly=True)
    tier_percentage = fields.Float(string="شريحة الاستحقاق", readonly=True,
                                   digits=(5, 4))
    gratuity_final = fields.Monetary(string="مكافأة نهاية الخدمة",
                                     readonly=True, tracking=True)
    unused_leave_cashout = fields.Monetary(string="بدل الإجازة", readonly=True)
    final_settlement = fields.Monetary(string="إجمالي التسوية", readonly=True,
                                       tracking=True)
    applied_articles = fields.Char(string="المواد المطبّقة", readonly=True)
    computed_on = fields.Datetime(string="حُسبت في", readonly=True)

    move_id = fields.Many2one('account.move', string="قيد التسوية",
                              readonly=True, copy=False)
    state = fields.Selection(
        [('draft', "مسوّدة"), ('computed', "محسوبة"), ('posted', "مُرحّلة"),
         ('cancel', "ملغاة")],
        default='draft', tracking=True, copy=False, string="الحالة")

    post_blockers = fields.Html(
        compute='_compute_post_blockers', string="ما يمنع الترحيل")

    # ------------------------------------------------------------------
    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        """Read the terms off the employee's current record."""
        for settlement in self:
            employee = settlement.employee_id
            if not employee:
                continue
            version = employee.sudo().version_id
            settlement.version_id = version
            settlement.hire_date = (version.contract_date_start
                                    or employee.sudo().create_date
                                    and employee.sudo().create_date.date())
            settlement.wage_type = version.kw_wage_type or 'monthly'
            settlement.contract_term = version.kw_contract_term or 'indefinite'
            settlement.last_full_salary = version._kw_eos_salary() \
                if version else 0.0

    @api.depends('state', 'final_settlement', 'company_id',
                 'company_id.kw_indemnity_journal_id',
                 'company_id.kw_indemnity_payable_account_id')
    def _compute_post_blockers(self):
        for settlement in self:
            blockers = settlement._post_blockers() \
                if settlement.state == 'computed' else []
            settlement.post_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    def _post_blockers(self):
        """What refuses the posting, named before the press."""
        self.ensure_one()
        company = self.company_id
        blockers = []
        if not company.kw_indemnity_journal_id:
            blockers.append(_(
                "لا يومية لتسوية نهاية الخدمة على %s. تُضبط في إعدادات "
                "المحاسبة.", company.display_name))
        if not company.kw_indemnity_payable_account_id:
            blockers.append(_("لا حساب للمستحق للموظف."))
        if not (company.kw_indemnity_provision_account_id
                or company.kw_indemnity_expense_account_id):
            blockers.append(_(
                "لا حساب مخصص ولا حساب مصروف لنهاية الخدمة، فلا يُعرف "
                "الطرف المدين من القيد."))
        if float_is_zero(self.final_settlement,
                         precision_rounding=self.currency_id.rounding or 0.001):
            blockers.append(_(
                "التسوية صفر، فلا شيء يُرحّل. وهذا هو الجواب الصحيح لمن "
                "استقال قبل ثلاث سنوات (مادة ٥٣)."))
        return blockers

    def action_compute(self):
        """Run the law module and write its answer onto the document."""
        for settlement in self:
            if settlement.state not in ('draft', 'computed'):
                raise UserError(_("%s ليست في حالة تُحسب.", settlement.name))
            if not settlement.hire_date:
                raise UserError(_(
                    "لا تاريخ تعيين على %s، فمدة الخدمة غير معروفة.",
                    settlement.employee_id.display_name))
            result = settlement._gratuity()
            settlement.write(dict(
                result,
                daily_wage=float(result['daily_wage']),
                gratuity_uncapped=float(result['gratuity_uncapped']),
                cap_amount=float(result['cap_amount']),
                gratuity_before_tier=float(result['gratuity_before_tier']),
                gratuity_final=float(result['gratuity_final']),
                unused_leave_cashout=float(result['unused_leave_cashout']),
                final_settlement=float(result['final_settlement']),
                computed_on=fields.Datetime.now(),
                state='computed',
            ))
            settlement.message_post(body=_(
                "حُسبت: %(years).3f سنة خدمة، شريحة %(tier)s، الإجمالي "
                "%(total)s. المواد: %(articles)s.",
                years=result['years_of_service'],
                tier=result['tier_percentage'],
                total=formatLang(self.env, float(result['final_settlement']),
                                 currency_obj=settlement.currency_id),
                articles=result['applied_articles']))
        return True

    def _gratuity(self):
        """The one call that produces every figure on this document."""
        self.ensure_one()
        from ..models.kw_gratuity import compute_gratuity
        return compute_gratuity(
            hire_date=self.hire_date,
            termination_date=self.termination_date,
            last_full_salary=self.last_full_salary,
            wage_type=self.wage_type,
            contract_type=self.contract_term,
            termination_reason=self.termination_reason,
            unused_leave_days=self.unused_leave_days,
            excluded_service_days=(
                self.version_id._kw_unpaid_service_days(
                    self.hire_date, self.termination_date)
                if self.version_id else 0),
        )

    def action_post(self):
        """Post the settlement, against the provision where there is one."""
        for settlement in self:
            blockers = settlement._post_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s لا تُرحّل:\n\n%(blockers)s",
                    name=settlement.name,
                    blockers="\n".join("• %s" % b for b in blockers)))
            if settlement.move_id:
                raise UserError(_(
                    "%(name)s مُرحّلة سلفاً بالقيد %(move)s.",
                    name=settlement.name,
                    move=settlement.move_id.display_name))
            if not settlement.name or settlement.name in ('جديد', '/', 'New'):
                settlement.name = self.env['ir.sequence'].next_by_code(
                    'construction.indemnity.settlement') or _("جديد")
            move = settlement._create_move()
            move.action_post()
            settlement.write({'move_id': move.id, 'state': 'posted'})
            settlement.message_post(body=_(
                "رُحّلت بالقيد %s.", move.display_name))
        return True

    def _create_move(self):
        """Dr provision then expense, Cr the employee.

        The provision is used first and only as far as it goes: a company
        that accrued 4,000 against a settlement of 5,250 has 4,000 of
        provision to release and 1,250 of this year's expense, and posting
        the whole of it to either account would misstate both.
        """
        self.ensure_one()
        company = self.company_id
        currency = self.currency_id
        total = currency.round(self.final_settlement)
        provision_account = company.kw_indemnity_provision_account_id
        expense_account = company.kw_indemnity_expense_account_id

        available = 0.0
        if provision_account:
            available = self._provision_available(provision_account)
        from_provision = min(total, max(available, 0.0)) \
            if provision_account else 0.0
        from_expense = currency.round(total - from_provision)

        label = _("تسوية نهاية الخدمة — %s",
                  self.employee_id.display_name)
        lines = []
        if from_provision:
            lines.append((0, 0, {
                'account_id': provision_account.id,
                'name': _("%s — من المخصص", label),
                'debit': currency.round(from_provision), 'credit': 0.0}))
        if from_expense:
            account = expense_account or provision_account
            if not account:
                raise UserError(_("لا حساب لتحميل ما يزيد على المخصص."))
            lines.append((0, 0, {
                'account_id': account.id,
                'name': _("%s — مصروف", label),
                'debit': from_expense, 'credit': 0.0}))
        lines.append((0, 0, {
            'account_id': company.kw_indemnity_payable_account_id.id,
            'partner_id': self.employee_id.work_contact_id.id or False,
            'name': label,
            'debit': 0.0, 'credit': total}))
        return self.env['account.move'].create({
            'journal_id': company.kw_indemnity_journal_id.id,
            'date': self.termination_date,
            'ref': _("%(name)s — المواد %(articles)s",
                     name=self.name, articles=self.applied_articles or '51'),
            'company_id': company.id,
            'line_ids': lines,
        })

    def _provision_available(self, account):
        """What the provision account holds for this employee's company.

        Read from posted entries on the account, not from a figure kept
        anywhere: a provision is whatever the ledger says it is.
        """
        self.ensure_one()
        self.env['account.move.line'].flush_model()
        lines = self.env['account.move.line'].sudo().search([
            ('account_id', '=', account.id),
            ('parent_state', '=', 'posted'),
            ('company_id', '=', self.company_id.id),
        ])
        # a provision is a credit balance; what is available to release is
        # the credit less whatever has already been debited against it
        return sum(lines.mapped('credit')) - sum(lines.mapped('debit'))

    def action_cancel(self):
        for settlement in self:
            if settlement.move_id and settlement.move_id.state == 'posted':
                raise UserError(_(
                    "القيد %s مُرحّل. اعكسه من المحاسبة أولاً، فالتسوية "
                    "لا تُلغى من تحت قيدٍ قائم.",
                    settlement.move_id.display_name))
            settlement.state = 'cancel'
            settlement.message_post(body=_("أُلغيت التسوية."))

    def action_draft(self):
        for settlement in self:
            if settlement.move_id:
                raise UserError(_(
                    "%s لها قيد. التسوية المرحّلة لا تُعاد مسوّدة.",
                    settlement.name))
            settlement.state = 'draft'

    def action_view_move(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("قيد التسوية"),
            'res_model': 'account.move',
            'res_id': self.move_id.id,
            'view_mode': 'form',
        }
