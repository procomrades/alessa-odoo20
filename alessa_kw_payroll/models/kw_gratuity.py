"""Kuwait end-of-service gratuity — pure calculation.

Ported from pc_hr_procomrades/pc_hr_end_service_benefits/kw_gratuity.py
(Pro Comrades HR Suite, Odoo 19) to Odoo 20. The arithmetic and the
statutory reading are that module's, carried over deliberately rather
than rewritten: it has been corrected twice in production for mistakes a
fresh implementation makes on the first pass, and both corrections are
recorded below where they bite.

References Kuwait Labour Law No. 6 of 2010:
  Article 41  termination for cause may forfeit; flagged, not assumed
  Article 48  employer breach -> full gratuity whatever the tenure
  Article 51  amount and cap, by wage type
  Article 52  full-gratuity cases: marriage, childbirth, disability, death
  Article 53  resignation tiers, indefinite-term contracts only
  Article 67  daily wage = monthly salary / 26
  Article 73  unused annual leave is cashed out

Monthly-paid: 15 days a year for years 1-5, then 30 days a year, capped at
18 months of salary. Daily, weekly, hourly and piece: 10 and 15 days
instead, capped at 12 months.

No ORM records here - only the calculation, so a salary rule, a wizard and
a test can all call the same function and get the same answer.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from odoo import _, fields, models
from odoo.exceptions import ValidationError

DIVISOR_LEAVE = Decimal("26")          # Article 67
CAP_MONTHS_MONTHLY = Decimal("18")     # Article 51
CAP_MONTHS_OTHER = Decimal("12")
DAYS_PER_YEAR = Decimal("365")

# Monthly-paid entitlement is expressed DIRECTLY in months of salary:
# 15 days = half a month a year for the first five years, a full month a
# year after that.
#
# PORTED CORRECTION 1. Valuing the statutory 15 and 30 *days* at salary/26
# inflates a monthly gratuity by 30/26, about 15.4%. The /26 divisor is
# Article 67's daily wage and belongs to the leave cash-out, not to the
# gratuity of a monthly-paid employee. A specification that says "15 days
# per year, 26-day divisor" reads naturally and is wrong, and this is the
# mistake a first implementation makes.
TIER_MONTHLY_FIRST = Decimal("0.5")
TIER_MONTHLY_AFTER = Decimal("1.0")
MONTHLY_TIER_BOUNDARY = Decimal("5")

# PORTED CORRECTION 2. The one-month tier runs open-ended. It once stopped
# accruing at 18 years, from an 18 written on the second tier that is the
# statutory cap in MONTHS, not a limit on years of service. With accrual
# stopped at 18 years the most anyone could reach was 2.5 + 13 = 15.5
# months, so the 18-month cap could never bind and everyone past about
# 20.5 years was short by up to 2.5 months' wage. Only the amount cap
# limits the entitlement.

TIER_FULL = Decimal("1.0")
TIER_TWO_THIRDS = Decimal("0.6667")
TIER_HALF = Decimal("0.5")
TIER_NONE = Decimal("0")

TERMINATION_REASONS = [
    ('employer_no_cause', "إنهاء من صاحب العمل بغير سبب"),
    ('employer_for_cause', "إنهاء لسبب (مادة ٤١)"),
    ('fixed_term_expiry', "انتهاء عقد محدد المدة"),
    ('resignation', "استقالة"),
    ('resignation_art48', "استقالة لإخلال صاحب العمل (مادة ٤٨)"),
    ('marriage', "الزواج (مادة ٥٢)"),
    ('childbirth', "الولادة (مادة ٥٢)"),
    ('disability', "العجز الكلي (مادة ٥٢)"),
    ('death', "الوفاة (مادة ٥٢)"),
    ('constructive_absence', "استقالة حكمية — الغياب"),
]

FULL_GRATUITY_REASONS = {
    'resignation_art48', 'marriage', 'childbirth',
    'disability', 'death', 'fixed_term_expiry',
    'employer_no_cause',
}


def _q3(value):
    """Three decimals, half up. The dinar is 1,000 fils."""
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    return value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def _years_of_service(hire_date, termination_date, excluded_days=0):
    """Continuous service in years, less the days that do not count.

    Gratuity rests on CONTINUOUS service, and a period the employee
    neither worked nor was paid for does not build it. Taking the raw
    calendar span earned a full year of gratuity for a year of unpaid
    leave.
    """
    span = Decimal(str((termination_date - hire_date).days))
    span -= Decimal(str(excluded_days or 0))
    if span < 0:
        span = Decimal("0")
    return span / DAYS_PER_YEAR


def _tier_percentage(years, reason, contract_type):
    """Article 53 resignation tiers, for indefinite contracts only."""
    if reason in FULL_GRATUITY_REASONS:
        return TIER_FULL
    if reason in ('resignation', 'constructive_absence') \
            and contract_type == 'indefinite':
        if years < 3:
            return TIER_NONE
        if years < 5:
            return TIER_HALF
        if years < 10:
            return TIER_TWO_THIRDS
        return TIER_FULL
    if reason == 'employer_for_cause':
        # Article 41 can forfeit the gratuity. That is a finding about the
        # employee's conduct, not an arithmetic result, so it is left at
        # 100% here and flagged for a person to decide.
        return TIER_FULL
    return TIER_FULL


def _entitled_days(years, wage_type):
    """Statutory days of wage, before the cap and the tier."""
    if wage_type == 'monthly':
        first_tier, second_tier = Decimal("15"), Decimal("30")
    else:
        first_tier, second_tier = Decimal("10"), Decimal("15")
    if years <= 5:
        return years * first_tier
    return Decimal("5") * first_tier + (years - Decimal("5")) * second_tier


def compute_gratuity(hire_date, termination_date, last_full_salary,
                     wage_type='monthly', contract_type='indefinite',
                     termination_reason='resignation',
                     unused_leave_days=0, excluded_service_days=0):
    """The whole calculation, with its workings, in one dictionary."""
    if termination_date < hire_date:
        raise ValidationError(_(
            "تاريخ انتهاء الخدمة لا يكون قبل تاريخ التعيين."))

    last_full_salary = Decimal(str(last_full_salary))
    unused_leave_days = Decimal(str(unused_leave_days))

    years = _years_of_service(hire_date, termination_date,
                              excluded_days=excluded_service_days)
    days = _entitled_days(years, wage_type)
    daily_wage = last_full_salary / DIVISOR_LEAVE

    if wage_type == 'monthly':
        months_entitled = (
            TIER_MONTHLY_FIRST * min(years, MONTHLY_TIER_BOUNDARY)
            + TIER_MONTHLY_AFTER * max(Decimal("0"),
                                       years - MONTHLY_TIER_BOUNDARY)
        )
        uncapped = months_entitled * last_full_salary
    else:
        uncapped = days * daily_wage

    cap_months = CAP_MONTHS_MONTHLY if wage_type == 'monthly' \
        else CAP_MONTHS_OTHER
    cap_amount = last_full_salary * cap_months
    cap_applied = uncapped > cap_amount
    pre_tier = min(uncapped, cap_amount)

    tier = _tier_percentage(years, termination_reason, contract_type)
    final = pre_tier * tier

    leave_cashout = daily_wage * unused_leave_days
    settlement = final + leave_cashout

    articles = ['51', '67']
    if termination_reason in ('resignation', 'constructive_absence'):
        articles.append('53')
    if termination_reason in ('marriage', 'childbirth', 'disability', 'death'):
        articles.append('52')
    if termination_reason == 'resignation_art48':
        articles.append('48')
    if termination_reason == 'employer_for_cause':
        articles.append('41')
    if unused_leave_days > 0:
        articles.append('73')

    return {
        'years_of_service': float(years),
        'excluded_service_days': float(excluded_service_days or 0),
        'entitled_days': float(days),
        'daily_wage': _q3(daily_wage),
        'gratuity_uncapped': _q3(uncapped),
        'cap_amount': _q3(cap_amount),
        'cap_applied': cap_applied,
        'gratuity_before_tier': _q3(pre_tier),
        'tier_percentage': float(tier),
        'gratuity_final': _q3(final),
        'unused_leave_cashout': _q3(leave_cashout),
        'final_settlement': _q3(settlement),
        'applied_articles': ','.join(articles),
    }


class HrVersion(models.Model):
    """The Kuwait wage terms a gratuity is read from.

    On hr.version, which is where Odoo 20 keeps what used to be the
    contract: hr.contract does not exist in this version, and wage,
    contract_date_start and contract_date_end all live here now.
    """
    _inherit = 'hr.version'

    kw_wage_type = fields.Selection(
        [('monthly', "شهري"), ('daily', "يومي / أسبوعي / بالساعة / بالقطعة")],
        string="نوع الأجر (الكويت)", default='monthly', tracking=True,
        groups="hr.group_hr_user",
        help="مادة ٥١: يحدّد صيغة المكافأة (١٥/٣٠ يوماً للشهري، و١٠/١٥ "
             "لغيره) والسقف القانوني (١٨ شهراً مقابل ١٢).")
    kw_contract_term = fields.Selection(
        [('indefinite', "غير محدد المدة"), ('fixed_term', "محدد المدة")],
        string="نوع العقد (الكويت)", default='indefinite', tracking=True,
        groups="hr.group_hr_user",
        help="العقد محدد المدة يستحق المكافأة كاملة عند انتهائه؛ وغير "
             "المحدد تُطبّق عليه شرائح الاستقالة في المادة ٥٣.")
    kw_fixed_allowances = fields.Monetary(
        string="البدلات الثابتة", default=0.0, tracking=True,
        groups="hr.group_hr_user",
        help="بدل السكن والانتقال وغيرها من البدلات الثابتة التي تدخل في "
             "«الأجر الكامل الأخير» (مادة ٥١). ولا تدخل العمولات المتغيرة "
             "ولا العمل الإضافي.")

    def _kw_eos_salary(self):
        """The last full salary a gratuity is measured on, Article 51."""
        self.ensure_one()
        return (self.wage or 0.0) + (self.kw_fixed_allowances or 0.0)

    def compute_kw_eos_gratuity(self, termination_date=None,
                                termination_reason='resignation',
                                unused_leave_days=0, last_full_salary=None):
        """Article 51/52/53 gratuity for this version."""
        self.ensure_one()
        hire_date = self.contract_date_start
        if not hire_date:
            raise ValidationError(_(
                "لا تاريخ بداية عقد على %s، فلا تُحسب المكافأة.",
                self.display_name))
        term_date = termination_date or fields.Date.context_today(self)
        salary = last_full_salary if last_full_salary is not None \
            else self._kw_eos_salary()
        return compute_gratuity(
            hire_date=hire_date,
            termination_date=term_date,
            last_full_salary=salary,
            wage_type=self.kw_wage_type or 'monthly',
            contract_type=self.kw_contract_term or 'indefinite',
            termination_reason=termination_reason,
            unused_leave_days=unused_leave_days,
            excluded_service_days=self._kw_unpaid_service_days(
                hire_date, term_date),
        )

    def _kw_unpaid_service_days(self, hire_date, termination_date):
        """Days between hire and leaving that do not count as service.

        Unpaid leave, where the company says it suspends accrual. The
        The flag sits on the work entry type, which is where Odoo 20 keeps
        what used to be the leave type: hr.leave.type no longer exists and
        hr.leave carries work_entry_type_id in place of holiday_status_id.
        The source suite reads its own pc_suspends_accrual there; this one
        reads kw_suspends_accrual, and the answer is zero until somebody
        sets it. Zero is the generous reading and the safe one - it never
        silently shortens a gratuity.
        """
        self.ensure_one()
        company = self.company_id or self.env.company
        if not company.kw_eos_exclude_unpaid_leave:
            return 0
        if 'hr.leave' not in self.env:
            return 0
        employee = self.employee_id
        if not employee or not hire_date or not termination_date:
            return 0
        leaves = self.env['hr.leave'].sudo().search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'validate'),
            ('request_date_from', '<=', termination_date),
            ('request_date_to', '>=', hire_date),
            ('work_entry_type_id.kw_suspends_accrual', '=', True),
        ])
        days = 0
        for leave in leaves:
            first = max(leave.request_date_from, hire_date)
            last = min(leave.request_date_to, termination_date)
            if last >= first:
                days += (last - first).days + 1
        return days


class HrWorkEntryType(models.Model):
    """hr.work.entry.type: Odoo 20's home for what a leave type was."""
    _inherit = 'hr.work.entry.type'

    kw_suspends_accrual = fields.Boolean(
        string="يوقف احتساب مدة الخدمة",
        help="الإجازة بلا أجر لا تبني مدة خدمة مستمرة، فتُستثنى أيامها من "
             "حساب مكافأة نهاية الخدمة.")
