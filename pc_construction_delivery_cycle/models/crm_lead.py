from odoo import fields, models


class CrmLead(models.Model):
    """The cycle is chosen on the opportunity, where the work is first understood.

    The chain starts here: opportunity, quotation, confirmed contract, a
    project with its stages and tasks. Choosing the cycle on the quotation
    instead would mean the salesman decides how the job is delivered after
    he has priced it, and nothing carries that decision back to the
    opportunity it came from.
    """
    _inherit = 'crm.lead'

    cycle_id = fields.Many2one(
        'construction.cycle', string="Delivery Cycle",
        help="The quotation made from this opportunity inherits it, and "
             "confirming that quotation writes the plan.",
        default=lambda self: self.env['construction.cycle']._default_for_company())

    def _prepare_opportunity_quotation_context(self):
        context = super()._prepare_opportunity_quotation_context()
        if self.cycle_id:
            context['default_cycle_id'] = self.cycle_id.id
            # and the schedule it is priced from: a quotation that opens
            # empty is a quotation somebody retypes, and the whole point of
            # the template is that nobody does
            if self.cycle_id.sale_order_template_id:
                context['default_sale_order_template_id'] = \
                    self.cycle_id.sale_order_template_id.id
        return context
