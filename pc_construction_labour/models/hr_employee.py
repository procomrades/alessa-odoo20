from odoo import api, fields, models

# The trades a Kuwaiti site actually books labour under. A crew sheet is
# read by trade before it is read by name: six masons and two helpers is
# the line a site engineer checks, not eight people.
TRADES = [
    ('mason', "بنّاء"),
    ('steel_fixer', "حدّاد مسلّح"),
    ('carpenter', "نجّار مسلّح"),
    ('electrician', "كهربائي"),
    ('plumber', "صحّي"),
    ('helper', "مساعد"),
    ('foreman', "مراقب"),
]


class HrEmployee(models.Model):
    """The rate the site prices an hour at, and the trade it is priced as.

    Odoo already carries hourly_cost, and it is the right field for payroll
    cost. It is not always the right figure for a job: it is set by HR, it
    is loaded with employer cost, and on a site a man is costed at the rate
    his trade is let at. So the site rate sits beside it rather than
    overwriting it, and where no site rate is set the employee's own
    hourly_cost is used - nothing silently becomes free.
    """
    _inherit = 'hr.employee'

    site_hourly_rate = fields.Monetary(
        string="سعر الساعة بالموقع", currency_field='currency_id',
        tracking=True, groups="hr.group_hr_user",
        help="تكلفة ساعة العمل على المشروع. إن تُرك صفراً استُخدمت تكلفة "
             "الساعة المسجّلة في الموارد البشرية.")
    site_trade = fields.Selection(
        TRADES, string="المهنة", tracking=True, index='btree_not_null',
        help="المهنة التي تُحمَّل بها ساعاته على العمل.")
    site_daily_rate = fields.Monetary(
        string="سعر اليوم بالموقع", compute='_compute_site_daily_rate',
        currency_field='currency_id', groups="hr.group_hr_user",
        help="سعر الساعة مضروباً في ساعات يوم العمل، للقراءة فقط.")

    @api.depends('site_hourly_rate', 'resource_calendar_id.hours_per_day')
    def _compute_site_daily_rate(self):
        """The day rate, read from the employee's own working calendar.

        Not a stored second rate: a site that negotiates by the day and a
        system that costs by the hour must not keep two numbers that can
        disagree. This one is the hour rate times the hours his calendar
        says a day is.
        """
        for employee in self:
            hours = employee.resource_calendar_id.hours_per_day or 0.0
            employee.site_daily_rate = employee.site_hourly_rate * hours

    def _site_rate(self):
        """The rate an hour of this employee is costed at, site first."""
        self.ensure_one()
        return self.sudo().site_hourly_rate or self.sudo().hourly_cost or 0.0
