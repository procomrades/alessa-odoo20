from odoo import _, fields, models
from odoo.exceptions import UserError


class ProjectMilestone(models.Model):
    """A payment stage, as Odoo already understands one.

    Odoo's milestone reaches, and reaching it delivers the order line it is
    tied to. That is the whole mechanism, so the cycle uses it rather than
    inventing a second one beside it.
    """
    _inherit = 'project.milestone'

    cycle_stage_id = fields.Many2one(
        'construction.cycle.stage', readonly=True, copy=False,
        help="The delivery cycle stage this milestone pays for.")

    def _cycle_is_paid(self):
        """Has the customer settled what this stage billed?

        Unbilled counts as unpaid: the point of the hold is that work does
        not run ahead of the money, and work that was never billed is
        furthest ahead of it.
        """
        self.ensure_one()
        move = self._cycle_billing_move()
        return bool(move) and move.payment_state in ('paid', 'in_payment', 'reversed')

    def _cycle_billing_move(self):
        """The invoice this stage was billed on.

        A certificate cycle bills through a document this module knows
        nothing about, so the billing bridge answers for those.
        """
        self.ensure_one()
        return self.sale_line_id.invoice_lines.move_id.filtered(
            lambda m: m.move_type == 'out_invoice' and m.state == 'posted')[:1]

    def action_cycle_reach(self):
        """Mark the stage reached, and bill what it pays for."""
        self._cycle_reach()
        return True

    def _cycle_reach(self):
        for milestone in self:
            if milestone.is_reached:
                continue
            milestone._cycle_check_hold()
            milestone.with_context(cycle_reaching=True).is_reached = True
            milestone._cycle_bill()

    def write(self, vals):
        """Ticking the checkmark is reaching the stage, with everything that means.

        Odoo's milestone list shows is_reached as a one-click checkmark, and
        that click used to be the only path that skipped the rule. Measured
        on the live database: writing is_reached on the stage "تسليم الهيكل
        الخرساني" was accepted, no invoice was raised, and the hold that
        stops the crew working ahead of the customer's money was never
        consulted.

        So the click and the button now run the same code. A professional
        system does not keep its real path behind a button and leave the
        obvious gesture doing something lesser.
        """
        if vals.get('is_reached') and not self.env.context.get('cycle_reaching'):
            cycle = self.filtered(
                lambda m: m.cycle_stage_id and not m.is_reached)
            if cycle:
                cycle._cycle_reach()
                remainder = {k: v for k, v in vals.items() if k != 'is_reached'}
                if remainder:
                    super(ProjectMilestone, cycle).write(remainder)
                plain = self - cycle
                return super(ProjectMilestone, plain).write(vals) if plain \
                    else True
        return super().write(vals)

    def _cycle_check_hold(self):
        """An earlier stage that is billed and unpaid blocks this one.

        Without it the crew works four stages ahead of the money and the
        company finances the customer's building.
        """
        self.ensure_one()
        stage = self.cycle_stage_id
        if not stage or not stage.cycle_id.payment_hold:
            return
        earlier = self.search([
            ('project_id', '=', self.project_id.id),
            ('cycle_stage_id', '!=', False),
            ('id', '!=', self.id),
        ]).filtered(lambda m: m.cycle_stage_id.sequence < stage.sequence
                    and m.is_reached)
        unpaid = earlier.filtered(lambda m: not m._cycle_is_paid())
        if unpaid:
            raise UserError(_(
                "%(stage)s cannot be reached while an earlier stage is "
                "unpaid:\n%(list)s\n\nRegister the payment, or lift the hold "
                "on the cycle.",
                stage=stage.name,
                list="\n".join(f"  - {m.cycle_stage_id.name}" for m in unpaid)))

    def _cycle_bill(self):
        """Bill the stage the way its cycle bills.

        An invoice cycle needs nothing done here: reaching the milestone has
        already delivered the line, so the order is invoiceable in the
        ordinary way. A certificate cycle raises the certificate, which the
        billing bridge supplies.
        """
        self.ensure_one()
        return True
