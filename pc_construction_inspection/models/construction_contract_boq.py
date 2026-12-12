from odoo import api, fields, models


class ConstructionContractBoq(models.Model):
    """What inspection is holding on this item, on the item itself.

    The rule that refuses a certificate was the only thing that knew it. A
    surveyor measured thirty columns, approval refused the certificate, and
    the reason arrived as a paragraph in an error box - after the measure was
    typed. Nothing on the schedule said, beforehand, that two of those
    columns were under a standing rejection.

    The figures are read through the same helper the refusal calls, not
    computed again from the inspections. A second copy of that rule is a
    second answer, and the screen disagreeing with the refusal is worse than
    the screen saying nothing.
    """
    _inherit = 'construction.contract.boq'

    inspection_held_qty = fields.Float(
        compute='_compute_inspection_position', digits='Product Unit',
        string="محجوز بالفحص",
        help="الكمية التي لا يجوز اعتمادها بعد: ما هو تحت رفضٍ قائم أو "
             "ينتظر فحصاً إلزامياً.")
    certifiable_qty = fields.Float(
        compute='_compute_inspection_position', digits='Product Unit',
        string="القابل للاعتماد",
        help="كمية العقد ناقص المحجوز بالفحص. هذا هو السقف الذي يرفض "
             "النظام ما يزيد عليه.")
    inspection_open_count = fields.Integer(
        compute='_compute_inspection_position', string="فحوص قائمة")

    @api.depends('quantity', 'contract_id')
    def _compute_inspection_position(self):
        Inspection = self.env['construction.work.inspection']
        for line in self:
            blocked, held = Inspection.sudo()._blocked_quantity(line._origin
                                                                or line)
            line.inspection_held_qty = blocked
            line.certifiable_qty = line.quantity - blocked
            line.inspection_open_count = len(held)


class ConstructionCertificateLine(models.Model):
    """The ceiling, on the line where the measure is typed.

    Related rather than computed again: the certificate line is measuring
    one schedule item, and the item already knows what inspection holds on
    it. One source, so the line, the schedule and the refusal all say the
    same number.
    """
    _inherit = 'construction.payment.certificate.line'

    inspection_held_qty = fields.Float(
        related='boq_line_id.inspection_held_qty', string="محجوز بالفحص")
    certifiable_qty = fields.Float(
        related='boq_line_id.certifiable_qty', string="القابل للاعتماد")
