"""Letters of guarantee — خطابات الضمان.

A guarantee is the bank's promise, not ours, and the two things that matter
about one are its amount and the date it lapses. Everything here is built
around keeping those two honest: the amount is typed off the letter and
never derived, and the date everything reads is the effective one, so an
extension cannot leave the date and the state disagreeing.
"""
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.addons.alessa_kw_base.models.kw_banks import KUWAIT_BANKS
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero, formatLang

# The four guarantees a Kuwaiti contract asks for, in the order of the job.
GUARANTEE_TYPES = [
    ('tender', "كفالة ابتدائية"),
    ('performance', "كفالة حسن تنفيذ"),
    ('advance', "كفالة دفعة مقدمة"),
    ('retention', "كفالة محجوز ضمان"),
]

# A guarantee we gave is an exposure; one we hold is a protection. They are
# not netted and they are not totalled together.
DIRECTIONS = [
    ('issued', "صادرة منّا"),
    ('received', "واردة إلينا"),
]

# How long before expiry the register starts asking. Thirty days is the
# notice a Kuwaiti bank wants for an extension, so a shorter warning is a
# warning that arrives too late to act on.
WARNING_DAYS = 30

# A record that has not drawn its sequence yet carries a placeholder, and
# the check for it must not depend on anybody's language - the same reason
# alessa_project_lifecycle keeps this list.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionBankGuarantee(models.Model):
    _name = 'construction.bank.guarantee'
    _description = "Bank Guarantee / Letter of Guarantee"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'expiry_effective, id desc'

    name = fields.Char(
        string="رقم الكفالة", required=True, copy=False, tracking=True,
        default=lambda s: _("New"),
        help="رقم خطاب الضمان كما أصدره البنك. وهو المرجع الذي يُراجَع به "
             "البنك، فلا يُخترع.")
    # Not required. A tender bond - كفالة ابتدائية - is issued before any
    # contract exists; that is the whole point of one. So what a guarantee
    # belongs to is asked through _guarantee_owners(), which a module that
    # knows about another kind of owner extends, and the constraint below
    # refuses one that belongs to nothing at all.
    contract_id = fields.Many2one(
        'construction.contract', string="العقد", index='btree_not_null',
        ondelete='restrict', tracking=True,
        help="العقد الذي صدرت الكفالة من أجله. يُترك فارغاً للكفالة "
             "الابتدائية، فهي تصدر قبل أن يوجد عقد.")
    project_id = fields.Many2one(related='contract_id.project_id', store=True,
                                 string="المشروع", index=True)
    # Its own field rather than the contract's: a guarantee with no contract
    # still belongs to a company, and reading the company off a contract that
    # is not there leaves it without one - no currency, and outside the
    # company rule, which is how a record becomes visible to everybody.
    company_id = fields.Many2one(
        'res.company', required=True, string="الشركة",
        default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    partner_id = fields.Many2one(
        'res.partner', string="المستفيد", required=True, tracking=True,
        help="من صدرت الكفالة لصالحه: صاحب العمل أو المقاول الرئيسي في "
             "الكفالة الصادرة، والمقاول الفرعي في الواردة.")
    issuing_bank = fields.Selection(
        KUWAIT_BANKS, string="البنك المُصدِر", required=True, tracking=True)
    guarantee_type = fields.Selection(
        GUARANTEE_TYPES, string="نوع الكفالة", required=True, tracking=True)
    direction = fields.Selection(
        DIRECTIONS, string="الاتجاه", required=True, default='issued',
        tracking=True,
        help="الصادرة منّا التزام على الشركة، والواردة إلينا ضمان لها. "
             "لا تُجمعان ولا تُقاصّان.")

    amount = fields.Monetary(
        string="قيمة الكفالة", required=True, tracking=True,
        help="المبلغ المكتوب في خطاب الضمان. هو الحقيقة، والنسبة تُقرأ منه.")
    percentage = fields.Float(
        string="النسبة من العقد %", compute='_compute_percentage', store=True,
        digits=(5, 2),
        help="قيمة الكفالة من قيمة العقد. محسوبة لا مكتوبة، فلا تخالف "
             "المبلغ: كفالة ٥٪ مُدخلة ٥٠٪ تُقرأ من النظرة الأولى.")
    cash_margin_amount = fields.Monetary(
        string="الهامش النقدي", tracking=True,
        help="المبلغ المحجوز في البنك مقابل الكفالة. نقد لا يُتصرَّف فيه "
             "حتى تُفرَج الكفالة، وهو ما يُنقص السيولة فعلاً.")
    commission_amount = fields.Monetary(
        string="عمولة البنك", tracking=True,
        help="ما استوفاه البنك عن إصدار الكفالة أو تمديدها. مصروف، لا "
             "يُسترد بالإفراج.")

    issue_date = fields.Date(
        string="تاريخ الإصدار", required=True, tracking=True,
        default=fields.Date.context_today)
    expiry_date = fields.Date(
        string="تاريخ الانتهاء", required=True, tracking=True,
        help="التاريخ المكتوب في الخطاب الأصلي.")
    extended_until = fields.Date(
        string="مُمدَّدة إلى", tracking=True, copy=False,
        help="التاريخ الذي مُدّدت إليه الكفالة. يُترك فارغاً إن لم تُمدَّد.")
    expiry_effective = fields.Date(
        string="الانتهاء الفعلي", compute='_compute_expiry_effective',
        store=True, index=True,
        help="التمديد إن وُجد، وإلا تاريخ الخطاب. وهذا هو التاريخ الذي "
             "يقرأه الجميع، فلا يختلف التاريخ عن الحالة.")
    days_to_expiry = fields.Integer(
        string="الأيام المتبقية", compute='_compute_days_to_expiry',
        search='_search_days_to_expiry',
        help="من اليوم إلى الانتهاء الفعلي. سالبة إن مضى.")

    state = fields.Selection(
        [('draft', "مسوّدة"),
         ('active', "سارية"),
         ('extended', "مُمدَّدة"),
         ('released', "مُفرَج عنها"),
         ('liquidated', "مُصادَرة"),
         ('expired', "منتهية")],
        default='draft', required=True, tracking=True, copy=False,
        string="الحالة")
    release_date = fields.Date(string="تاريخ الإفراج", readonly=True,
                               copy=False, tracking=True)
    liquidation_reason = fields.Text(string="سبب المصادرة", tracking=True)
    note = fields.Text(string="ملاحظات")

    release_blockers = fields.Html(
        compute='_compute_release_blockers', string="ما يمنع الإفراج",
        help="ما يرفضه الإفراج، مقروءاً من المصدر نفسه الذي يرفع منه الرفض.")

    _name_unique_per_bank = models.Constraint(
        'unique(name, issuing_bank, company_id)',
        "رقم الكفالة مُسجَّل مرتين لنفس البنك.")

    # ------------------------------------------------------------------
    # computes
    # ------------------------------------------------------------------
    @api.depends('amount', 'contract_id.contract_value')
    def _compute_percentage(self):
        for bond in self:
            value = bond.contract_id.contract_value or 0.0
            bond.percentage = (
                bond.amount / value * 100.0
                if not float_is_zero(value, precision_digits=3) else 0.0)

    @api.depends('expiry_date', 'extended_until')
    def _compute_expiry_effective(self):
        for bond in self:
            bond.expiry_effective = bond.extended_until or bond.expiry_date

    @api.depends('expiry_effective')
    def _compute_days_to_expiry(self):
        today = fields.Date.context_today(self)
        for bond in self:
            bond.days_to_expiry = (
                (bond.expiry_effective - today).days
                if bond.expiry_effective else 0)

    def _search_days_to_expiry(self, operator, value):
        """Searchable, so a list view can filter on it and the cron can too.

        A non-stored compute cannot be searched, and the alternative - a
        stored day count - would be wrong every midnight until something
        wrote to the record.
        """
        today = fields.Date.context_today(self)
        if operator not in ('<', '<=', '>', '>=', '=', '!='):
            raise UserError(_("لا يمكن البحث بهذه الطريقة في الأيام المتبقية."))
        # days = expiry - today, so the operator carries over unchanged:
        # days <= 30 is expiry <= today + 30.
        return [('expiry_effective', operator,
                 today + relativedelta(days=value))]

    @api.depends('state', 'expiry_effective', 'contract_id')
    def _compute_release_blockers(self):
        for bond in self:
            blockers = bond._release_blockers()
            bond.release_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    # ------------------------------------------------------------------
    # constraints
    # ------------------------------------------------------------------
    @api.constrains('amount', 'cash_margin_amount', 'commission_amount')
    def _check_amounts_are_not_negative(self):
        for bond in self:
            for value, label in ((bond.amount, _("قيمة الكفالة")),
                                 (bond.cash_margin_amount, _("الهامش النقدي")),
                                 (bond.commission_amount, _("عمولة البنك"))):
                if float_compare(value, 0.0, precision_digits=3) < 0:
                    raise ValidationError(_("%s لا تكون سالبة.", label))

    @api.constrains('cash_margin_amount', 'amount')
    def _check_margin_not_above_the_guarantee(self):
        """A bank blocks up to the face value, never more."""
        for bond in self:
            if float_compare(bond.cash_margin_amount, bond.amount,
                             precision_digits=3) > 0:
                raise ValidationError(_(
                    "%(name)s هامشها النقدي %(margin)s وقيمتها %(amount)s. "
                    "البنك يحجز حتى قيمة الكفالة لا أكثر.",
                    name=bond.name, margin=bond._money(bond.cash_margin_amount),
                    amount=bond._money(bond.amount)))

    def _guarantee_owners(self):
        """What this guarantee was issued for. A hook, extended per owner.

        A performance bond belongs to a contract and a tender bond belongs
        to a tender, and this module knows only the first - a tender is not
        its concern and it does not depend on the module that holds one. So
        the question is asked rather than answered here, and the constraint
        below only insists that the answer is not empty.

        Returns a LIST of recordsets, not one recordset. Odoo refuses to
        union records of different models - "inconsistent models in" - so a
        hook that let each module add its own kind of owner cannot return a
        single recordset for them to merge into.
        """
        self.ensure_one()
        return [self.contract_id]

    def _owner_label(self):
        """What to call the thing it was issued for, on a screen or a note."""
        self.ensure_one()
        names = [name for owners in self._guarantee_owners()
                 for name in owners.mapped('display_name')]
        return "، ".join(names) if names else _("—")

    @api.constrains('contract_id', 'company_id')
    def _check_company_matches_the_contract(self):
        for bond in self:
            contract = bond.contract_id
            if contract and contract.company_id != bond.company_id:
                raise ValidationError(_(
                    "%(name)s مسجَّلة على %(bond)s و%(contract)s تابع "
                    "لـ%(owner)s.",
                    name=bond.name, bond=bond.company_id.display_name,
                    contract=contract.display_name,
                    owner=contract.company_id.display_name))

    @api.constrains('issue_date', 'expiry_date', 'extended_until')
    def _check_dates_run_forward(self):
        for bond in self:
            if bond.expiry_date and bond.issue_date \
                    and bond.expiry_date < bond.issue_date:
                raise ValidationError(_(
                    "%s تنتهي قبل أن تصدر.", bond.name))
            if bond.extended_until and bond.expiry_date \
                    and bond.extended_until < bond.expiry_date:
                raise ValidationError(_(
                    "%(name)s مُمدَّدة إلى %(new)s، وهو قبل انتهائها "
                    "الأصلي %(old)s. التمديد يُطيل المدة لا يُقصّرها.",
                    name=bond.name, new=bond.extended_until,
                    old=bond.expiry_date))

    # ------------------------------------------------------------------
    # the rules, in one place
    # ------------------------------------------------------------------
    def _money(self, amount):
        self.ensure_one()
        return formatLang(self.env, amount, currency_obj=self.currency_id)

    def _finance_right(self):
        """Whether this reader may put a guarantee into force or end it.

        Checked in the blockers rather than only in the action, so the
        screen says it before the press. The ACL grants a recorder write
        access - he keeps the dates current - so the right to release is a
        rule on the model, not something the access rules can express.

        Superuser passes. A cron, a migration or a server action running as
        root is the system acting rather than a person without a right, and
        refusing it there would stop the daily round without protecting
        anything. The gate that matters is exercised with with_user().
        """
        return self.env.su or self.env.user.has_group(
            'alessa_project_bonds.group_bonds_finance')

    def _release_blockers(self):
        """What refuses the release of this guarantee, in plain words."""
        self.ensure_one()
        blockers = []
        if not self._finance_right():
            blockers.append(_(
                "الإفراج عن كفالة يحتاج صلاحية الإفراج والمصادرة: هو "
                "إنهاء التزام تجاه البنك وإعادة هامش نقدي إلى السيولة."))
        if self.state == 'draft':
            blockers.append(_("الكفالة لم تُسجَّل سارية بعد."))
        if self.state in ('released', 'liquidated'):
            blockers.append(_(
                "الكفالة %s، والإفراج لا يُكرَّر.",
                self._state_labels().get(self.state, self.state)))
        return blockers

    def _state_labels(self):
        """v20: a Selection's `.selection` is a tuple of pairs, not a list."""
        return dict(self._fields['state'].selection)

    def _activate_blockers(self):
        """What refuses putting a guarantee into force."""
        self.ensure_one()
        blockers = []
        if not self._finance_right():
            blockers.append(_(
                "إقرار كفالة سارية يحتاج صلاحية الإفراج والمصادرة."))
        if self.state != 'draft':
            blockers.append(_("الكفالة ليست مسوّدة."))
        if float_is_zero(self.amount, precision_digits=3):
            blockers.append(_("الكفالة بلا قيمة."))
        if not self.expiry_date:
            blockers.append(_("الكفالة بلا تاريخ انتهاء."))
        # Checked here rather than as a create constraint, because the
        # sequence is real: the bank issues the letter, somebody files it,
        # and only then is it attached to the tender or the contract it was
        # taken out for. A draft that belongs to nothing yet is an ordinary
        # step; one put into force that belongs to nothing is a commitment
        # to a bank that no job will ever be charged for.
        if not any(self._guarantee_owners()):
            blockers.append(_(
                "الكفالة لا تتبع شيئاً: لا عقداً ولا مناقصة. والكفالة "
                "تصدر من أجل شيء، وما لا يتبع شيئاً لا يُطالَب به أحد."))
        return blockers

    def _liquidate_blockers(self):
        """What refuses recording a liquidation."""
        self.ensure_one()
        blockers = []
        if not self._finance_right():
            blockers.append(_(
                "تسجيل مصادرة كفالة يحتاج صلاحية الإفراج والمصادرة."))
        if self.state not in ('active', 'extended', 'expired'):
            blockers.append(_("الكفالة لا تُصادَر في حالتها الحالية."))
        if not (self.liquidation_reason or '').strip():
            blockers.append(_("مصادرة كفالة تُكتب بسببها."))
        return blockers

    def _warnings(self):
        """Said, not refused: facts worth reading before pressing."""
        self.ensure_one()
        said = []
        if self.state in ('active', 'extended') and self.expiry_effective:
            days = self.days_to_expiry
            if days < 0:
                said.append(_(
                    "مضى على انتهاء الكفالة %(days)s يوماً ولم تُقفل.",
                    days=abs(days)))
            elif days <= WARNING_DAYS:
                said.append(_(
                    "تنتهي الكفالة بعد %(days)s يوماً، في %(date)s.",
                    days=days, date=self.expiry_effective))
        if not float_is_zero(self.cash_margin_amount, precision_digits=3) \
                and self.state in ('active', 'extended'):
            said.append(_(
                "%(amount)s محجوزة نقداً في %(bank)s مقابل هذه الكفالة.",
                amount=self._money(self.cash_margin_amount),
                bank=dict(KUWAIT_BANKS).get(self.issuing_bank,
                                            self.issuing_bank)))
        return said

    # ------------------------------------------------------------------
    # actions
    # ------------------------------------------------------------------
    def _refuse(self, blockers):
        self.ensure_one()
        if blockers:
            raise UserError(_(
                "%(name)s:\n\n%(blockers)s",
                name=self.name,
                blockers="\n".join("• %s" % b for b in blockers)))

    def action_activate(self):
        for bond in self:
            bond._refuse(bond._activate_blockers())
            if not bond.name or bond.name in UNNUMBERED:
                bond.name = self.env['ir.sequence'].next_by_code(
                    'construction.bank.guarantee') or _("New")
            bond.state = 'active'
            bond.message_post(body=_(
                "<p>الكفالة سارية: %(amount)s من %(bank)s حتى %(date)s.</p>",
                amount=bond._money(bond.amount),
                bank=dict(KUWAIT_BANKS).get(bond.issuing_bank,
                                            bond.issuing_bank),
                date=bond.expiry_effective))
        return True

    def action_extend(self):
        """The extension is a date. The state follows it, not the reverse."""
        for bond in self:
            if bond.state not in ('active', 'extended', 'expired'):
                raise UserError(_(
                    "%s لا تُمدَّد في حالتها الحالية.", bond.name))
            if not bond.extended_until:
                raise UserError(_(
                    "التمديد يحتاج تاريخاً. اكتب «مُمدَّدة إلى» أولاً."))
            bond.state = 'extended'
            bond.message_post(body=_(
                "<p>مُدِّدت الكفالة إلى %(date)s.</p>",
                date=bond.extended_until))
        return True

    def action_release(self):
        for bond in self:
            bond._refuse(bond._release_blockers())
            bond.write({'state': 'released',
                        'release_date': fields.Date.context_today(bond)})
            bond.message_post(body=_(
                "<p>أُفرِج عن الكفالة. %(margin)s من الهامش النقدي "
                "تعود إلى السيولة.</p>",
                margin=bond._money(bond.cash_margin_amount)))
        return True

    def action_liquidate(self):
        """Called by the beneficiary. The money is gone; say why on the record."""
        for bond in self:
            bond._refuse(bond._liquidate_blockers())
            bond.state = 'liquidated'
            bond.message_post(body=_(
                "<p>صُودرت الكفالة بقيمة %(amount)s: %(reason)s</p>",
                amount=bond._money(bond.amount),
                reason=bond.liquidation_reason))
        return True

    def action_draft(self):
        for bond in self:
            if bond.state in ('released', 'liquidated'):
                raise UserError(_(
                    "%s أُقفلت، ولا تُعاد مسوّدة. سجّل كفالة جديدة.",
                    bond.name))
            bond.state = 'draft'
        return True

    # ------------------------------------------------------------------
    # the daily round
    # ------------------------------------------------------------------
    @api.model
    def _cron_check_expiry(self):
        """Mark what has lapsed, and ask about what is about to.

        Two jobs in one pass because they read the same date. A guarantee
        that has gone past its effective expiry is moved to expired - it is
        not in force, whatever the register says - and one inside the
        notice period raises an activity on whoever runs the project, once,
        so a daily cron does not become a daily nag.
        """
        today = fields.Date.context_today(self)
        lapsed = self.search([
            ('state', 'in', ('active', 'extended')),
            ('expiry_effective', '<', today),
        ])
        for bond in lapsed:
            bond.state = 'expired'
            bond.message_post(body=_(
                "<p>انتهت الكفالة في %(date)s دون تمديد ولا إفراج.</p>",
                date=bond.expiry_effective))

        soon = self.search([
            ('state', 'in', ('active', 'extended')),
            ('expiry_effective', '>=', today),
            ('expiry_effective', '<=', today
             + relativedelta(days=WARNING_DAYS)),
        ])
        raised = 0
        for bond in soon:
            if bond._schedule_expiry_activity():
                raised += 1
        return len(lapsed), raised

    def _schedule_expiry_activity(self):
        """One activity per guarantee per expiry date, not one per day."""
        self.ensure_one()
        summary = _("كفالة بنكية قاربت الانتهاء")
        already = self.env['mail.activity'].sudo().search_count([
            ('res_model', '=', self._name), ('res_id', '=', self.id),
            ('summary', '=', summary),
            ('date_deadline', '=', self.expiry_effective),
        ])
        if already:
            return False
        activity_type = self.env.ref('mail.mail_activity_data_todo',
                                     raise_if_not_found=False)
        self.activity_schedule(
            activity_type_id=activity_type.id if activity_type else False,
            summary=summary,
            date_deadline=self.expiry_effective,
            note=_("%(name)s بقيمة %(amount)s من %(bank)s على %(contract)s "
                   "تنتهي في %(date)s. التمديد يحتاج إشعار البنك قبل "
                   "%(days)s يوماً، والإفراج يحتاج موافقة المستفيد.",
                   name=self.name, amount=self._money(self.amount),
                   bank=dict(KUWAIT_BANKS).get(self.issuing_bank,
                                               self.issuing_bank),
                   contract=self._owner_label(),
                   date=self.expiry_effective, days=WARNING_DAYS),
            user_id=self._responsible_uid(),
        )
        return True

    def _responsible_uid(self):
        """Whoever runs the project, else whoever recorded the guarantee."""
        self.ensure_one()
        return (self.project_id.sudo().user_id.id
                or self.create_uid.id or self.env.uid)
