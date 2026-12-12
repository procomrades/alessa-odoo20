"""Outstanding bank guarantees are something the books do not close over."""
from odoo import models


class ConstructionProjectClosure(models.Model):
    _inherit = 'construction.project.closure'

    def _closure_blockers(self):
        """The lifecycle module's list, plus what the bank is still holding.

        Added through the existing list rather than checked separately in
        action_close, so the closure screen's banner says it before the
        press - the same list feeds both, which is the point of that list.
        """
        self.ensure_one()
        blockers = super()._closure_blockers()
        contract = self.contract_id
        if contract:
            blockers.extend(contract._bond_closure_blockers())
        return blockers
