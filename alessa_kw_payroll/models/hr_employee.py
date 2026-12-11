from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# The banks a Kuwaiti payroll actually transfers through. The code is what
# a WPS file carries, so it is the key rather than the display name.
KW_BANKS = [
    ('KFH', "بيت التمويل الكويتي"),
    ('NBK', "بنك الكويت الوطني"),
    ('BOUBYAN', "بنك بوبيان"),
    ('CBK', "البنك التجاري الكويتي"),
    ('GULF', "بنك الخليج"),
    ('ABK', "البنك الأهلي الكويتي"),
    ('BURGAN', "بنك برقان"),
    ('WARBA', "بنك وربة"),
    ('KIB', "بنك الكويت الدولي"),
]

# Residency article under the Kuwaiti residence law. Article 18 is private
# sector, which is what a contractor employs on; 20 is domestic and 22 is
# dependant, and neither may be put to work on a site.
RESIDENCY_ARTICLES = [
    ('18', "المادة ١٨ — القطاع الخاص"),
    ('20', "المادة ٢٠ — خدم المنازل"),
    ('22', "المادة ٢٢ — إقامة عائلية"),
    ('kuwaiti', "كويتي"),
]


class HrEmployee(models.Model):
    """What a Kuwaiti payroll must know about a person to pay them.

    The civil ID and the IBAN are not decoration: a wage protection file
    is rejected whole for one malformed account number, and the rejection
    arrives days later with no indication which line caused it. So both
    are checked where they are entered.
    """
    _inherit = 'hr.employee'

    # no size= on either of these. A column width turns a typing mistake
    # into "value too long for type character varying(12)" from Postgres,
    # which reaches the user before the constraint does and tells them
    # nothing. The constraints below say what is wrong, in their language.
    civil_id = fields.Char(
        string="الرقم المدني", tracking=True, copy=False,
        groups="hr.group_hr_user", index='btree_not_null',
        help="الرقم المدني الكويتي، اثنا عشر رقماً. وهو ما تتعرّف به "
             "الجهات على الموظف، ويُكتب في ملف حماية الأجور.")
    kw_iban = fields.Char(
        string="الآيبان", tracking=True, copy=False,
        groups="hr.group_hr_user",
        help="رقم الحساب الدولي، ثلاثون خانة تبدأ بـKW. ملف الأجور "
             "يُرفض بأكمله لرقم واحد غير سليم.")
    kw_bank_code = fields.Selection(
        KW_BANKS, string="البنك", tracking=True, groups="hr.group_hr_user",
        help="البنك الذي يُحوَّل إليه الراتب. ويحدّد صيغة ملف الأجور.")
    kw_residency_article = fields.Selection(
        RESIDENCY_ARTICLES, string="مادة الإقامة", tracking=True,
        groups="hr.group_hr_user",
        help="المادة التي صدرت بها الإقامة. العمل في القطاع الخاص يكون "
             "على المادة ١٨.")
    kw_passport_expiry = fields.Date(
        string="انتهاء جواز السفر", tracking=True,
        groups="hr.group_hr_user",
        help="تاريخ انتهاء جواز السفر، لمتابعة التجديد قبل أن يمنع "
             "تجديد الإقامة.")
    kw_passport_expiring = fields.Boolean(
        compute='_compute_kw_passport_expiring', search='_search_expiring',
        string="جواز قارب الانتهاء", groups="hr.group_hr_user")

    _civil_id_unique = models.Constraint(
        'unique(civil_id)',
        "الرقم المدني مسجَّل على موظف آخر. الرقم المدني واحد لكل شخص.")

    @api.depends('kw_passport_expiry')
    def _compute_kw_passport_expiring(self):
        """Inside six months, which is when a renewal has to start."""
        today = fields.Date.context_today(self)
        horizon = fields.Date.add(today, months=6)
        for employee in self:
            employee.kw_passport_expiring = bool(
                employee.kw_passport_expiry
                and employee.kw_passport_expiry <= horizon)

    def _search_expiring(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            raise NotImplementedError(
                "kw_passport_expiring is searchable against True or False")
        horizon = fields.Date.add(fields.Date.context_today(self), months=6)
        expiring = [('kw_passport_expiry', '!=', False),
                    ('kw_passport_expiry', '<=', horizon)]
        wants = value if operator == '=' else not value
        if wants:
            return expiring
        return ['|', ('kw_passport_expiry', '=', False),
                ('kw_passport_expiry', '>', horizon)]

    @api.constrains('civil_id')
    def _check_civil_id(self):
        for employee in self:
            value = (employee.civil_id or '').strip()
            if not value:
                continue
            if not value.isdigit() or len(value) != 12:
                raise ValidationError(_(
                    "الرقم المدني «%(value)s» ليس اثني عشر رقماً. الرقم "
                    "المدني الكويتي اثنا عشر رقماً بلا فواصل.",
                    value=value))

    @api.constrains('kw_iban')
    def _check_kw_iban(self):
        """Shape, not a checksum.

        A Kuwaiti IBAN is thirty characters beginning KW. Validating the
        mod-97 checksum as well would be better, and is deliberately not
        done here: this check exists to catch the typing mistakes that get
        a whole file rejected, and a wrong-but-valid IBAN is a different
        problem that no format check catches either.
        """
        for employee in self:
            value = (employee.kw_iban or '').replace(' ', '').upper()
            if not value:
                continue
            if len(value) != 30 or not value.startswith('KW'):
                raise ValidationError(_(
                    "الآيبان «%(value)s» ليس على الصيغة الكويتية: ثلاثون "
                    "خانة تبدأ بـKW، وهذا %(length)s خانة.",
                    value=value, length=len(value)))
            if not value[2:].isalnum():
                raise ValidationError(_(
                    "الآيبان «%s» يحتوي رموزاً غير مسموحة.", value))

    def _kw_wps_iban(self):
        """The account a transfer goes to, Kuwait field first."""
        self.ensure_one()
        if self.kw_iban:
            return self.kw_iban.replace(' ', '').upper()
        # account_number in v20, not acc_number, and sanitized_account_number
        # has already had its spaces taken out - which is what a bank file
        # wants from an IBAN
        account = self.sudo().bank_account_ids[:1]
        number = account.sanitized_account_number or account.account_number
        return (number or '').replace(' ', '').upper()
