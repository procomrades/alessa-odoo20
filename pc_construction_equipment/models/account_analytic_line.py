"""The marks that say an analytic line is plant rather than anything else.

A cost node's equipment actual is read off these rather than inferred.
Labour is identified by an employee being on the line, which works because
a timesheet always has one; plant has no such natural mark - it is not a
timesheet and deliberately carries no employee - so the sheet that wrote
it is the mark, and the figure is exact instead of being whatever is left
when labour and material have been taken out.
"""
from odoo import fields, models


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    equipment_log_id = fields.Many2one(
        'construction.equipment.log', string="كشف المعدات", readonly=True,
        index='btree_not_null', ondelete='set null', copy=False,
        help="الكشف اليومي الذي كتب هذا السطر. السطر المكتوب بكشف يُرفع "
             "بإلغائه، فلا تبقى تكلفة على العمل بعد إلغاء كشفها.")
    equipment_log_line_id = fields.Many2one(
        'construction.equipment.log.line', string="سطر الكشف", readonly=True,
        index='btree_not_null', ondelete='cascade', copy=False,
        help="سطر الكشف الذي كتب هذه التكلفة. الكشف يقرأ تكلفته من هنا بعد "
             "الاعتماد، فلا يحمل رقماً ثانياً يحتاج تجميداً.")
    equipment_id = fields.Many2one(
        'construction.equipment', string="المعدة", readonly=True,
        index='btree_not_null', ondelete='restrict', copy=False,
        help="المعدة التي صُرفت عليها هذه التكلفة. تُقرأ منها تكلفة المعدة "
             "على عقدة التكلفة.")

    def _cost_element(self, by_account=None):
        """A plant deployment line is equipment.

        Taken before the account mapping for the same reason a timesheet
        is: the line is written by the sheet and carries no general
        account, so an account-based classification would lose it.
        """
        self.ensure_one()
        if self.equipment_log_line_id:
            return 'equipment'
        return super()._cost_element(by_account=by_account)
