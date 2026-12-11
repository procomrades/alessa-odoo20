from odoo import _, api, fields, models
from odoo.addons.alessa_kw_base.models.kw_banks import KUWAIT_BANKS
from odoo.exceptions import ValidationError

# The code is what a WPS file carries, so it is the key rather than the
# display name. The list lives in alessa_kw_base because the bonds
# register needs the same banks for the one that issued a guarantee, and
# two lists of them would drift.
KW_BANKS = KUWAIT_BANKS

# A Kuwaiti IBAN: KW, two check digits, a four-letter bank code, then
# twenty-two characters of account.
KW_IBAN_LENGTH = 30


def iban_numeric(iban):
    """The IBAN as the integer ISO 7064 works on.

    The first four characters move to the end, then every letter becomes
    its position in the alphabet plus nine — A is 10, Z is 35 — and the
    result is read as one long decimal number.
    """
    moved = iban[4:] + iban[:4]
    return int(''.join(
        str(ord(char) - 55) if char.isalpha() else char for char in moved))


def iban_is_valid(iban):
    """ISO 7064 MOD-97-10: a whole IBAN leaves a remainder of 1 mod 97.

    This catches a mistyped digit, a transposed pair and a missing
    character — the three ways a clerk breaks an IBAN while copying it off
    a bank letter. It does not and cannot catch a correctly-typed IBAN
    belonging to the wrong person, which is why the file still names every
    employee it is paying.
    """
    cleaned = (iban or '').replace(' ', '').upper()
    if len(cleaned) != KW_IBAN_LENGTH or not cleaned[2:].isalnum():
        return False
    try:
        return iban_numeric(cleaned) % 97 == 1
    except ValueError:
        return False


def iban_check_digits(bban, country='KW'):
    """The two digits that would make `country + ?? + bban` check out.

    Here so a mistake can be reported with the right answer beside it: a
    clerk told only that the IBAN is wrong checks it against the letter and
    reads the same wrong thing back, and told which two digits should be
    there finds the typo at once.
    """
    return '%02d' % (98 - iban_numeric(country + '00' + bban) % 97)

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
        """Shape, and then the check digits.

        A Kuwaiti IBAN is thirty characters beginning KW, and the last two
        of its first four are a checksum over the rest. Checking the shape
        alone caught a short IBAN and missed a mistyped digit — which is
        the mistake that actually happens, because a clerk copying thirty
        characters off a bank letter gets the length right.

        It is worth refusing here rather than at the bank. A wage file is
        rejected whole, days later, without saying which line; and a
        transfer to a well-formed IBAN that does not exist comes back by
        itself, but a month late and after the employee has not been paid.
        """
        for employee in self:
            value = (employee.kw_iban or '').replace(' ', '').upper()
            if not value:
                continue
            if len(value) != KW_IBAN_LENGTH or not value.startswith('KW'):
                raise ValidationError(_(
                    "الآيبان «%(value)s» ليس على الصيغة الكويتية: ثلاثون "
                    "خانة تبدأ بـKW، وهذا %(length)s خانة.",
                    value=value, length=len(value)))
            if not value[2:].isalnum():
                raise ValidationError(_(
                    "الآيبان «%s» يحتوي رموزاً غير مسموحة.", value))
            if not iban_is_valid(value):
                # The right answer goes in the message. Told only that it is
                # wrong, a clerk re-reads the letter and types the same thing
                # again; told which two digits belong there, he finds the
                # transposed pair in the account number at once.
                raise ValidationError(_(
                    "الآيبان «%(value)s» رقم تحقّقه غير صحيح، فهو مكتوب "
                    "خطأً: الخانتان بعد KW يجب أن تكونا %(expected)s لا "
                    "%(given)s. راجع الرقم على خطاب البنك.\n"
                    "(IBAN check digits failed ISO 7064 MOD-97: expected "
                    "%(expected)s, got %(given)s.)",
                    value=value, given=value[2:4],
                    expected=iban_check_digits(value[4:])))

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
