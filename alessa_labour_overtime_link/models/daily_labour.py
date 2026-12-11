"""The crew sheet's overtime, priced at the rate of the day it fell on."""
from collections import defaultdict

from odoo import _, models
from odoo.addons.alessa_kw_payroll.models.kw_overtime import DAY_KINDS

KIND_LABELS = dict(DAY_KINDS)


class ConstructionDailyLabourLine(models.Model):
    _inherit = 'construction.daily.labour.line'

    def _overtime_multiplier(self):
        """Article 64's rate for the kind of day the sheet is dated.

        Per employee rather than per sheet, because the kind of day is read
        from the employee's own working calendar: a man on the six-day site
        week and a man on the five-day office week do not share a rest day,
        so the same Friday is 1.50 for one and 1.25 for the other.
        """
        self.ensure_one()
        employee, day = self.employee_id, self.sheet_id.date
        if not (employee and day):
            return super()._overtime_multiplier()
        return employee.kw_overtime_multiplier(day)


class ConstructionDailyLabour(models.Model):
    _inherit = 'construction.daily.labour'

    def _overtime_notes(self):
        """What is worth saying about this sheet's overtime, in plain words.

        Grouped by rate rather than listed per man: a sheet of forty
        labourers on an Eid would otherwise print forty identical lines,
        and the one line that matters - the man booked six overtime hours -
        would be lost among them. So the rate is said once with the count
        it covers, and only the Article 69 breaches name their men.
        """
        self.ensure_one()
        said = super()._overtime_notes()
        working = self.line_ids.filtered('overtime_hours')
        if not (working and self.date):
            return said

        by_rate = defaultdict(lambda: self.env['construction.daily.labour.line'])
        for line in working:
            by_rate[line._overtime_multiplier()] |= line
        for rate, lines in sorted(by_rate.items()):
            kind = lines[0].employee_id.kw_day_kind(self.date)
            said.append(_(
                "%(count)s من الطقم سُجّلت لهم %(hours)s ساعة إضافية، "
                "و%(date)s عندهم %(kind)s، فتُسعَّر بمعامل %(rate)s.",
                count=len(lines),
                hours=sum(lines.mapped('overtime_hours')),
                date=self.date,
                kind=KIND_LABELS.get(kind, kind),
                rate=rate))

        for line in working:
            breach = line.employee_id.kw_ceiling_warning(line.overtime_hours)
            if breach:
                said.append(breach)
        return said
