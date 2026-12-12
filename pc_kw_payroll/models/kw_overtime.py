"""Overtime pricing: what kind of day it was, and what the hour is worth.

Article 64 of Labour Law No. 6 of 2010 does not set one overtime rate. It
sets three, by the kind of day the hour fell on:

* after the official working hours on a working day - 1.25
* a weekly rest day                                 - 1.50
* a public holiday or an Eid                         - 2.00

So pricing overtime is two questions, not one: which kind of day was it,
and what multiplier does this company apply to that kind. The first is a
fact about the calendar and is detected here. The second is data a company
sets, seeded with the statutory figures - an employer may pay more than the
law requires and none may pay less, which is why the rate is a field with a
minimum rather than a constant in the code.

Nothing here records or approves an overtime request. This is the pricing
core, read by whatever holds the hours: a payslip rule, a daily crew sheet,
a report. Keeping it separate is what lets the site cost an overtime hour
correctly before anyone has built an approval workflow for it.
"""
from datetime import timedelta

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_round

# The statutory minima of Article 64. A company may pay above them; below
# them is not a setting, it is a breach, so they are also the floor the
# constraint enforces.
STATUTORY_RATES = {
    'regular': 1.25,
    'rest_day': 1.50,
    'public_holiday': 2.00,
}

# Article 69: no more than two overtime hours in a day.
STATUTORY_MAX_DAILY = 2.0

DAY_KINDS = [
    ('regular', "بعد ساعات العمل الرسمية"),
    ('rest_day', "يوم الراحة الأسبوعية"),
    ('public_holiday', "العطلات الرسمية والأعياد"),
    ('piece', "عمل بالمقطوعية"),
]


class KwOvertimeType(models.Model):
    """A kind of overtime, and the multiplier it is priced at.

    The three kinds of the law plus piece work, which is not an hour at all:
    a fixed amount for a finished task. Piece work is here rather than
    elsewhere because a site books it on the same sheet as overtime hours
    and reads the two together.
    """

    _name = 'hr.kw.overtime.type'
    _description = "Kuwait Overtime Type"
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True, string="الاسم")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    day_kind = fields.Selection(
        DAY_KINDS, required=True, string="نوع اليوم",
        help="نوع اليوم الذي تسري عليه هذه الفئة. يُكتشف من التاريخ، "
             "ويُسعَّر بالمعامل المسجّل هنا.")
    rate = fields.Float(
        string="المعامل", digits=(12, 3),
        help="معامل الأجر لساعة العمل الإضافي. لا يقل عن الحد الذي نصّ "
             "عليه القانون: 1.25 بعد الساعات، و1.50 ليوم الراحة، "
             "و2.00 للعطلة الرسمية.")
    rule_ids = fields.One2many(
        'hr.kw.overtime.type.rule', 'type_id', string="الشرائح",
        help="جدول شرائح للعمل المحسوب بالأيام: من كم يوماً إلى كم، وبأي "
             "معامل. يُترك فارغاً فيُستخدم المعامل أعلاه لكل يوم.")

    _day_kind_unique = models.Constraint(
        'unique(day_kind)',
        "لكل نوع يوم فئة واحدة. النوع مسجَّل مرتين.")

    @api.constrains('day_kind', 'rate')
    def _check_rate_not_below_the_law(self):
        """An employer may pay above Article 64; below it is not a setting."""
        for kind in self:
            floor = STATUTORY_RATES.get(kind.day_kind)
            if floor and float_compare(kind.rate, floor,
                                       precision_digits=3) < 0:
                raise ValidationError(_(
                    "%(name)s مسعَّر بمعامل %(rate)s، والقانون لا يقل عن "
                    "%(floor)s لهذا النوع من الأيام.",
                    name=kind.display_name, rate=kind.rate, floor=floor))

    def _rate_for(self, quantity):
        """The multiplier for a quantity: the band it falls in, else the rate.

        The band table is read as from < quantity <= to, so a table written
        1-5 / 5-10 has no gap and no overlap at 5. Falling outside every
        band is not zero - that would silently stop paying - it is the
        type's own rate.
        """
        self.ensure_one()
        for rule in self.rule_ids.sorted('from_days'):
            if (float_compare(quantity, rule.from_days, precision_digits=3) > 0
                    and float_compare(quantity, rule.to_days,
                                      precision_digits=3) <= 0):
                return rule.rate
        return self.rate


class KwOvertimeTypeRule(models.Model):
    """One band of a day-based overtime rate table."""

    _name = 'hr.kw.overtime.type.rule'
    _description = "Kuwait Overtime Band"
    _order = 'from_days, id'

    type_id = fields.Many2one('hr.kw.overtime.type', required=True,
                              ondelete='cascade', string="الفئة")
    name = fields.Char(required=True, string="الاسم")
    from_days = fields.Float(required=True, digits=(12, 3), string="من")
    to_days = fields.Float(required=True, digits=(12, 3), string="إلى")
    rate = fields.Float(required=True, digits=(12, 3), string="المعامل")

    @api.constrains('from_days', 'to_days')
    def _check_band_runs_forward(self):
        for rule in self:
            if float_compare(rule.to_days, rule.from_days,
                             precision_digits=3) <= 0:
                raise ValidationError(_(
                    "الشريحة %(name)s تبدأ من %(a)s وتنتهي عند %(b)s.",
                    name=rule.name, a=rule.from_days, b=rule.to_days))

    @api.constrains('from_days', 'to_days', 'type_id')
    def _check_bands_do_not_overlap(self):
        """Two bands covering one quantity means the rate depends on order."""
        for rule in self:
            others = rule.type_id.rule_ids - rule
            for other in others:
                if (float_compare(rule.from_days, other.to_days,
                                  precision_digits=3) < 0
                        and float_compare(other.from_days, rule.to_days,
                                          precision_digits=3) < 0):
                    raise ValidationError(_(
                        "الشريحتان %(a)s و%(b)s تتقاطعان، فالمعامل يتوقف "
                        "على ترتيب القراءة.",
                        a=rule.name, b=other.name))


class ResCompanyOvertime(models.Model):
    """The company's overtime rates, seeded with the statutory minima."""
    _inherit = 'res.company'

    kw_working_days_per_month = fields.Float(
        string="أيام العمل في الشهر", default=26.0,
        help="المقسوم الذي يُستخرج به أجر اليوم من الراتب الشهري. الأجر "
             "اليومي في المادة 67 مبني على 26 يوماً.")
    kw_ot_max_daily_hours = fields.Float(
        string="أقصى ساعات إضافية في اليوم", default=STATUTORY_MAX_DAILY,
        help="المادة 69: لا يُشغَّل العامل أكثر من ساعتين إضافيتين في "
             "اليوم. تُترك على الحد القانوني، وتُجاوز بقرار موثَّق.")

    def kw_overtime_rate(self, day_kind):
        """The multiplier this company pays for one kind of day.

        Read from the configured type when there is one, so the rate a
        company sets is the rate it pays everywhere; the statutory figure
        is the fallback, never zero. A multiplier of zero would stop
        paying overtime silently, which is the one answer that must not
        come out of a missing configuration.
        """
        self.ensure_one()
        kind = self.env['hr.kw.overtime.type'].sudo().search(
            [('day_kind', '=', day_kind)], limit=1)
        if kind and kind.rate:
            return kind.rate
        return STATUTORY_RATES.get(day_kind, 1.0)


class ResConfigSettingsOvertime(models.TransientModel):
    _inherit = 'res.config.settings'

    kw_working_days_per_month = fields.Float(
        related='company_id.kw_working_days_per_month', readonly=False)
    kw_ot_max_daily_hours = fields.Float(
        related='company_id.kw_ot_max_daily_hours', readonly=False)


class HrEmployeeOvertime(models.Model):
    """Which kind of day a date was, for this employee.

    It is per employee because it is per calendar: the rest days of a site
    crew on a six-day week are not the rest days of the office, and an
    overtime hour priced against the wrong week is priced at the wrong rate.
    """
    _inherit = 'hr.employee'

    def _kw_calendar(self):
        self.ensure_one()
        return (self.sudo().resource_calendar_id
                or self.sudo().company_id.resource_calendar_id)

    def _kw_timezone(self):
        """The zone the employee's day is read in.

        In Odoo 20 the timezone sits on the resource, not on the calendar:
        `resource.calendar.tz` no longer exists, and reading it raises
        rather than returning UTC. It reaches the employee through
        resource.mixin, so `self.tz` is the right field - a holiday read in
        the wrong zone lands on the wrong date and prices the day at 1.25
        instead of 2.00.
        """
        self.ensure_one()
        return self.sudo().tz or self.env.user.tz or 'Asia/Kuwait'

    def _kw_public_holidays(self, calendar, day_from, day_to):
        """The local dates covered by public holidays over a span.

        A holiday is a calendar leave with no resource: either on this
        calendar or on none, which is how a public holiday that applies to
        the whole company is recorded.
        """
        tz = pytz.timezone(self._kw_timezone())
        found = set()
        leaves = self.env['resource.calendar.leaves'].sudo().search([
            ('resource_id', '=', False),
            ('calendar_id', 'in', [calendar.id, False]),
            ('company_id', 'in', [calendar.company_id.id, False]),
            ('date_to', '>=', fields.Datetime.to_datetime(day_from)),
            ('date_from', '<=', fields.Datetime.to_datetime(day_to)
             + timedelta(days=1)),
        ])
        for leave in leaves:
            if not (leave.date_from and leave.date_to):
                continue
            day = pytz.utc.localize(leave.date_from).astimezone(tz).date()
            last = pytz.utc.localize(leave.date_to).astimezone(tz).date()
            while day <= last:
                found.add(day)
                day += timedelta(days=1)
        return found

    def kw_day_kind(self, day):
        """Classify one date: public holiday, then rest day, then regular.

        The order is the law's: a public holiday that happens to fall on a
        Friday is paid as a public holiday, not as a rest day. Reading rest
        day first would quietly pay 1.50 for an Eid.
        """
        self.ensure_one()
        day = fields.Date.to_date(day)
        if not day:
            return 'regular'
        calendar = self._kw_calendar()
        if not calendar:
            return 'regular'
        if day in self._kw_public_holidays(calendar, day, day):
            return 'public_holiday'
        working = set(calendar.attendance_ids.mapped('dayofweek'))
        if working and str(day.weekday()) not in working:
            return 'rest_day'
        return 'regular'

    def kw_overtime_multiplier(self, day):
        """The multiplier an overtime hour on this date is priced at."""
        self.ensure_one()
        company = self.sudo().company_id or self.env.company
        return company.kw_overtime_rate(self.kw_day_kind(day))

    def kw_overtime_amount(self, day, hours, hourly_rate=None):
        """What `hours` of overtime on `day` are worth, in fils.

        The base rate is asked for rather than assumed: payroll prices an
        overtime hour against the contract's hour wage, and a site prices
        it against the rate the trade is let at. They are different numbers
        for good reasons, and a pricing core that picked one would be wrong
        for the other caller.
        """
        self.ensure_one()
        if hourly_rate is None:
            hourly_rate = self.kw_hourly_wage()
        amount = (hours or 0.0) * (hourly_rate or 0.0) \
            * self.kw_overtime_multiplier(day)
        return float_round(amount, precision_digits=3)

    def kw_hourly_wage(self):
        """The contract hour wage: monthly wage / working days / 8."""
        self.ensure_one()
        version = self.sudo().current_version_id
        return version.kw_hour_wage if version else 0.0

    def kw_ceiling_warning(self, hours):
        """Article 69's two-hour ceiling, said out loud, or nothing.

        A warning rather than a refusal: the ceiling is breached on real
        sites, and a system that refuses to record what happened produces a
        payroll that does not match the gate log. It is said instead, on
        the screen that records it.
        """
        self.ensure_one()
        ceiling = (self.sudo().company_id or self.env.company) \
            .kw_ot_max_daily_hours
        if ceiling and float_compare(hours or 0.0, ceiling,
                                     precision_digits=2) > 0:
            return _("%(name)s مُسجَّل له %(hours)s ساعة إضافية في يوم "
                     "واحد، والمادة 69 لا تجيز أكثر من %(max)s.",
                     name=self.display_name, hours=hours, max=ceiling)
        return False

    def kw_overtime_warnings(self, day, hours):
        """Plain sentences about one overtime entry: the ceiling, the rate."""
        self.ensure_one()
        said = []
        ceiling = self.kw_ceiling_warning(hours)
        if ceiling:
            said.append(ceiling)
        if self.kw_day_kind(day) == 'public_holiday':
            said.append(_("التاريخ عطلة رسمية، فالساعة تُسعَّر بمعامل "
                          "%(rate)s.", rate=self.kw_overtime_multiplier(day)))
        return said


class HrVersionOvertime(models.Model):
    """The hour and day wage an overtime hour is costed against.

    Computed from the monthly wage and stored with readonly=False, which is
    the only arrangement that survives both ways this goes wrong: a manual
    field is empty for a new hire, so overtime prices at zero and nobody
    notices; a pure compute throws away the rate an employer agreed in
    writing for one employee. Stored and overridable keeps the default
    correct and the exception possible, until the wage changes.
    """
    _inherit = 'hr.version'

    kw_hour_wage = fields.Monetary(
        string="أجر الساعة", compute='_compute_kw_wage_rates', store=True,
        readonly=False,
        help="يُستخرج من الراتب: الراتب ÷ أيام العمل في الشهر ÷ 8. "
             "يُكتب يدوياً فيُثبَّت، إلى أن يتغيّر الراتب.")
    kw_day_wage = fields.Monetary(
        string="أجر اليوم", compute='_compute_kw_wage_rates', store=True,
        readonly=False,
        help="يُستخرج من الراتب: الراتب ÷ أيام العمل في الشهر.")

    @api.depends('wage', 'company_id.kw_working_days_per_month')
    def _compute_kw_wage_rates(self):
        for version in self:
            company = version.company_id or self.env.company
            divisor = company.kw_working_days_per_month or 26.0
            wage = version.wage or 0.0
            version.kw_day_wage = float_round(wage / divisor,
                                              precision_digits=3)
            version.kw_hour_wage = float_round(wage / (divisor * 8.0),
                                               precision_digits=3)
