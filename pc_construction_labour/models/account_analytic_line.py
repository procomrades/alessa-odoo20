from odoo import api, fields, models


class AccountAnalyticLine(models.Model):
    """What a timesheet line adds once it carries a cost node.

    The node's actual cost already reads every analytic line whose Buildings
    and Zones column points at its account - that is how a purchase line and
    a journal line reach it. A timesheet IS an analytic line, so nothing new
    is needed to make labour roll up: the line only has to carry the node in
    that column, and `cost_node_id` with the machinery that writes it into
    the column now lives in pc_construction_cost_hierarchy, where every costing
    module can reach it rather than only this one.

    What is here is what is about labour: the rate an hour is valued at, the
    trade it is booked under, the sheet that wrote it, and whether the hour
    was overtime.
    """
    _inherit = 'account.analytic.line'

    labour_cost_kwd = fields.Monetary(
        string="تكلفة العمالة", compute='_compute_labour_cost_kwd',
        currency_field='currency_id',
        help="الساعات في سعر ساعة العامل بالموقع. وهي نفس المبلغ المحمّل "
             "على الحساب التحليلي، موجَبةً للقراءة.")
    site_trade = fields.Selection(
        related='employee_id.site_trade', string="المهنة", store=True,
        groups="hr.group_hr_user")
    daily_labour_id = fields.Many2one(
        'construction.daily.labour', string="كشف العمالة", readonly=True,
        index='btree_not_null', ondelete='set null', copy=False,
        help="الكشف اليومي الذي كتب هذا السطر. السطر المكتوب بكشف يُرفع "
             "بإلغائه، فلا تبقى ساعات على العمل بعد إلغاء كشفها.")
    daily_labour_line_id = fields.Many2one(
        'construction.daily.labour.line', string="سطر الكشف", readonly=True,
        index='btree_not_null', ondelete='cascade', copy=False,
        help="سطر الكشف الذي كتب هذه الساعات. الكشف يقرأ تكلفته من هنا بعد "
             "الاعتماد، فلا يحمل رقماً ثانياً يحتاج تجميداً.")
    is_site_overtime = fields.Boolean(
        string="ساعات إضافية", readonly=True, copy=False,
        help="السطر مكتوب من خانة الساعات الإضافية في الكشف. العمل الإضافي "
             "يُسعَّر بمعامل، وهذا ما يميّز سطره عن سطر الدوام العادي.")

    def _cost_element(self, by_account=None):
        """A timesheet is labour, whatever account it carries.

        Contributed here because this is the module that knows what a
        timesheet is, and taken before the account mapping because a
        timesheet usually carries no general account at all - classified by
        one it would fall into "unclassified" and the node would report
        labour it had spent as a cost it could not name.
        """
        self.ensure_one()
        if self.employee_id:
            return 'labour'
        return super()._cost_element(by_account=by_account)

    def _overtime_multiplier(self):
        """What an overtime hour on this line is priced at. One, here.

        A hook, and deliberately not a rate: this module knows that a crew
        sheet records overtime hours, and it does not know Kuwaiti labour
        law. Article 64's three rates are read by pc_construction_labour_overtime_link,
        which depends on the module that does know them. Leaving the
        default at one keeps this module's costing unchanged when that one
        is not installed, rather than guessing a multiplier.
        """
        self.ensure_one()
        return 1.0

    @api.depends('unit_amount', 'employee_id.site_hourly_rate',
                 'employee_id.hourly_cost', 'is_site_overtime')
    def _compute_labour_cost_kwd(self):
        """What these hours cost, positive, for reading.

        The ledger carries the cost as a negative analytic amount, which is
        right - a node reports what it consumed - and unreadable on a crew
        sheet. This is the same figure the other way up, computed from the
        same rate the amount was computed from, so the two cannot drift.
        """
        for line in self:
            if not line.employee_id:
                line.labour_cost_kwd = 0.0
                continue
            rate = line.employee_id._site_rate()
            if line.is_site_overtime:
                rate *= line._overtime_multiplier()
            line.labour_cost_kwd = line.unit_amount * rate

    def _hourly_cost(self):
        """The site rate, where there is one.

        This is the one place the rate enters the system. Odoo computes a
        timesheet's analytic amount as -unit_amount * _hourly_cost(), so
        overriding here leaves the amount, the node's actual, the project's
        cost and every report built on them to Odoo's own machinery. The
        alternative - computing our own figure and writing amount ourselves
        - would be a second way of valuing the same hour, and two ways of
        valuing one hour eventually disagree.
        """
        self.ensure_one()
        if self.employee_id.sudo().site_hourly_rate:
            rate = self.employee_id.sudo().site_hourly_rate
        else:
            rate = super()._hourly_cost()
        if self.is_site_overtime:
            rate *= self._overtime_multiplier()
        return rate
