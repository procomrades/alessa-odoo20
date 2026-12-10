from odoo import _, models


class ConstructionEstimate(models.Model):
    """التقدير الذي يُسعّر جدول كميات عقد قائم لا يُسجَّل خاسراً.

    الاستمارة تعرض زر «خسر» على أي تقدير، والرفض كان غائباً تماماً. وحدة
    التقدير نفسها لا تعرف شيئاً عن العقود - وهذا صحيح - فالقاعدة هنا، حيث
    الربط بين بنود التقدير وجدول كميات العقد معروف.

    القياس على قاعدة البيانات الحيّة: ستة عشر بنداً في جدول كميات العقد
    مُسعّرة من بنود EST/2026/0081، وقد سُجّل خاسراً بنداء واحد.
    """
    _inherit = 'construction.estimate'

    def _lost_blockers(self):
        blockers = super()._lost_blockers()
        if not self.item_ids:
            return blockers
        # as the system: whether a contract is priced from this estimate is
        # not a fact about who is looking, and the estimator need not be
        # able to read the contract
        priced = self.env['construction.contract.boq'].sudo().search([
            ('estimate_item_id', 'in', self.item_ids.ids),
        ])
        if priced:
            contracts = priced.mapped('contract_id')
            blockers.append(_(
                "%(count)s بنداً في جدول كميات %(contracts)s مُسعّرة من بنود "
                "هذا التقدير. التقدير الذي يُقاس عليه عقد قائم لم يُخسر.",
                count=len(priced),
                contracts="، ".join(contracts.mapped('name'))))
        return blockers
