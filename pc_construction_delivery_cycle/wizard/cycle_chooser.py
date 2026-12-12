from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ConstructionCycleChooser(models.TransientModel):
    """Which kind of job is this, before the quotation is raised.

    The cycle decides the schedule the estimator prices, the stages the
    board is built from and the payment points the customer is billed on.
    Picking it after the quotation exists means changing all three on a
    document somebody has already started, so it is asked first - once,
    with the usual answer already filled in.
    """
    _name = 'construction.cycle.chooser'
    _description = "Choose the Delivery Cycle"

    lead_id = fields.Many2one('crm.lead', required=True, readonly=True)
    partner_id = fields.Many2one(related='lead_id.partner_id', readonly=True)
    cycle_id = fields.Many2one(
        'construction.cycle', string="Delivery Cycle", required=True,
        help="The kind of job this is.")
    sale_order_template_id = fields.Many2one(
        'sale.order.template', string="Priced from",
        compute='_compute_from_cycle', readonly=True)
    stage_count = fields.Integer(compute='_compute_from_cycle',
                                 string="Stages")
    item_count = fields.Integer(compute='_compute_from_cycle',
                                string="Items on the schedule")
    amount_preview = fields.Monetary(compute='_compute_from_cycle',
                                     string="Schedule at list prices")
    currency_id = fields.Many2one('res.currency',
                                  default=lambda s: s.env.company.currency_id)

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        lead = self.env['crm.lead'].browse(
            self.env.context.get('active_id')
            or self.env.context.get('default_lead_id'))
        if lead.exists():
            values['lead_id'] = lead.id
            cycle = lead.cycle_id or self.env[
                'construction.cycle']._default_for_company()
            if cycle:
                values['cycle_id'] = cycle.id
        return values

    @api.depends('cycle_id')
    def _compute_from_cycle(self):
        for wizard in self:
            template = wizard.cycle_id.sale_order_template_id
            wizard.sale_order_template_id = template.id or False
            wizard.stage_count = len(wizard.cycle_id.stage_ids)
            items = template.sale_order_template_line_ids.filtered(
                lambda l: not l.display_type)
            wizard.item_count = len(items)
            wizard.amount_preview = sum(
                line.product_uom_qty * line.product_id.list_price
                for line in items)

    def action_create_quotation(self):
        """Raise the quotation on the chosen cycle, and open it."""
        self.ensure_one()
        lead = self.lead_id
        if not self.cycle_id.stage_ids:
            raise UserError(_(
                "%s has no stages, so confirming a quotation on it would "
                "plan nothing.", self.cycle_id.name))
        # the cycle is kept on the opportunity too: it is what this job is,
        # not a choice that belongs to one quotation of it
        if lead.cycle_id != self.cycle_id:
            lead.cycle_id = self.cycle_id
        action = lead.with_context(
            skip_cycle_chooser=True).action_new_quotation()
        context = dict(action.get('context') or {})
        context['default_cycle_id'] = self.cycle_id.id
        if self.sale_order_template_id:
            context['default_sale_order_template_id'] = \
                self.sale_order_template_id.id
        action['context'] = context
        return action


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    def action_new_quotation(self):
        """Ask which kind of job it is before raising the quotation.

        Not a silent default: the cycle sets the schedule to price, the
        board to build and the points the customer is billed on, and a
        villa with a basement is not the same job as one without. The
        usual answer is filled in, so the common case is one click.
        """
        self.ensure_one()
        if self.env.context.get('skip_cycle_chooser'):
            return super().action_new_quotation()
        if not self.env['construction.cycle'].search_count([]):
            return super().action_new_quotation()
        return {
            'type': 'ir.actions.act_window',
            'name': _("What kind of job is this?"),
            'res_model': 'construction.cycle.chooser',
            'view_mode': 'form',
            'target': 'new',
            'context': dict(self.env.context, default_lead_id=self.id,
                            active_id=self.id),
        }
