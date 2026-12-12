from odoo import models


class SaleOrder(models.Model):
    """Carry the estimate's cost onto the schedule of values.

    The schedule is built from the order lines when the order is confirmed,
    and each line already knows the estimate item it was priced from, so
    the cost travels with the rate instead of being looked up afterwards
    from a code that may have been typed over during the negotiation.
    """
    _inherit = 'sale.order'

    def _cycle_boq_line_values(self, line):
        values = super()._cycle_boq_line_values(line)
        item = line.estimate_item_id
        if item:
            values.update({
                'estimate_item_id': item.id,
                'estimated_unit_cost': item.cost_per_unit,
                'estimated_quantity': item.quantity,
            })
        return values
