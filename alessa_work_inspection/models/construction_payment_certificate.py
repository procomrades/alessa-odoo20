from odoo import _, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class ConstructionPaymentCertificate(models.Model):
    """A certificate may not certify work that failed or awaits inspection.

    Enforced where the approval happens, not by hiding a button: a button is
    a suggestion to the screen, and an import, a server action or a line of
    code never sees it. The rule is checked on approving and again on
    posting, because approval and posting are separate decisions and a
    rejection can arrive between them.
    """
    _inherit = 'construction.payment.certificate'

    def _check_inspections_allow_the_measure(self):
        """Hold back the inspected quantity, and only that.

        The whole item is not refused: the certifiable quantity of an item is
        its contract quantity less whatever is under a standing rejection or
        awaiting a mandatory inspection. Twenty-eight columns that passed are
        paid while two that failed are held.
        """
        Inspection = self.env['construction.work.inspection']
        for cert in self:
            if cert.is_correction:
                # a correction reduces a measure, so it cannot certify
                # anything that an inspection is holding
                continue
            problems = []
            for line in cert.line_ids:
                boq = line.boq_line_id
                blocked, held = Inspection._blocked_quantity(boq)
                if not blocked:
                    continue
                certifiable = boq.quantity - blocked
                if float_compare(line.cumulative_qty, certifiable,
                                 precision_digits=3) > 0:
                    reasons = ", ".join(
                        _("%(ref)s %(qty)s %(state)s",
                          ref=i.name, qty=i.quantity,
                          state=dict(i._fields['state'].selection)[i.state])
                        for i in held)
                    problems.append(_(
                        "%(item)s: measured %(qty)s, but only %(ok)s may be "
                        "certified - %(blocked)s is held by %(reasons)s.",
                        item=boq.name, qty=line.cumulative_qty,
                        ok=certifiable, blocked=blocked, reasons=reasons))
            if problems:
                raise UserError(_(
                    "%(name)s certifies work that inspection is holding:\n\n"
                    "%(problems)s\n\n"
                    "The quantity that passed may be certified; raise a "
                    "re-inspection, or an approved waiver, for the rest.",
                    name=cert.name, problems="\n".join(problems)))

    def action_approve(self):
        self._check_inspections_allow_the_measure()
        return super().action_approve()

    def action_post(self):
        # checked again: approval and posting are separate moments, and a
        # rejection raised between them must still stop the invoice
        self._check_inspections_allow_the_measure()
        return super().action_post()
