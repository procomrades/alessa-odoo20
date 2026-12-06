from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ConstructionContract(models.Model):
    """The contract gains its baseline, its lifecycle, and one screen.

    Everything here is computed from documents that already exist. No figure
    is typed twice and no parallel ledger is kept: the contract value comes
    from the contract and its approved variations, the certified figure from
    posted certificates, the cost from analytic lines.
    """
    _inherit = 'construction.contract'

    original_value = fields.Monetary(
        string="Original contract value", readonly=True, copy=False,
        tracking=True,
        help="The value agreed before any variation. Stamped the first time "
             "a variation is approved, and never overwritten after: the only "
             "figure worth comparing a final account against.")

    change_order_ids = fields.One2many('construction.change.order',
                                       'contract_id', string="Variations")
    handover_ids = fields.One2many('construction.handover', 'contract_id',
                                   string="Handovers")
    closure_ids = fields.One2many('construction.project.closure',
                                  'contract_id', string="Closure")

    variations_value = fields.Monetary(compute='_compute_lifecycle',
                                       string="Approved variations")
    variations_pending = fields.Integer(compute='_compute_lifecycle',
                                        string="Variations awaiting decision")
    open_snag_count = fields.Integer(compute='_compute_lifecycle')
    provisional_handover_id = fields.Many2one(
        'construction.handover', compute='_compute_lifecycle',
        string="Taken over on")
    warranty_end = fields.Date(compute='_compute_lifecycle',
                               string="Defects liability until")
    # not stored, for the same reason as on the handover
    is_warranty_elapsed = fields.Boolean(compute='_compute_lifecycle')
    lifecycle_stage = fields.Char(compute='_compute_lifecycle',
                                  string="Where the project stands")

    @api.depends('change_order_ids.state', 'change_order_ids.amount',
                 'handover_ids.state', 'handover_ids.handover_type',
                 'handover_ids.open_snag_count', 'closure_ids.state', 'state')
    def _compute_lifecycle(self):
        for contract in self:
            approved = contract.change_order_ids.filtered(
                lambda o: o.state == 'approved')
            contract.variations_value = sum(approved.mapped('amount'))
            contract.variations_pending = len(
                contract.change_order_ids.filtered(
                    lambda o: o.state in ('draft', 'submitted')))
            contract.open_snag_count = sum(
                contract.handover_ids.mapped('open_snag_count'))
            provisional = contract.handover_ids.filtered(
                lambda h: h.handover_type == 'provisional'
                and h.state == 'accepted')[:1]
            contract.provisional_handover_id = provisional.id or False
            contract.warranty_end = provisional.warranty_end or False
            contract.is_warranty_elapsed = provisional.is_warranty_elapsed
            final = contract.handover_ids.filtered(
                lambda h: h.handover_type == 'final' and h.state == 'accepted')
            closed = contract.closure_ids.filtered(
                lambda c: c.state == 'closed')
            # three separate states, read in order and never inferred
            if closed:
                contract.lifecycle_stage = _("Financially closed")
            elif final:
                contract.lifecycle_stage = _("Finally handed over, books open")
            elif provisional:
                contract.lifecycle_stage = _(
                    "In defects liability until %s", provisional.warranty_end)
            elif contract.state == 'open':
                contract.lifecycle_stage = _("In execution")
            else:
                contract.lifecycle_stage = _("Not started")

    def action_view_variations(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Variations"),
            'res_model': 'construction.change.order',
            'view_mode': 'list,form',
            'domain': [('contract_id', '=', self.id)],
            'context': {'default_contract_id': self.id},
        }

    def action_view_handovers(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Handovers"),
            'res_model': 'construction.handover',
            'view_mode': 'list,form',
            'domain': [('contract_id', '=', self.id)],
            'context': {'default_contract_id': self.id},
        }

    def action_open_closure(self):
        """Open the closure file, making it if the project has none yet."""
        self.ensure_one()
        closure = self.closure_ids[:1]
        if not closure:
            closure = self.env['construction.project.closure'].create({
                'contract_id': self.id})
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'construction.project.closure',
            'res_id': closure.id,
            'view_mode': 'form',
        }


class ConstructionRetentionRelease(models.Model):
    """Retention is released when the defects period is over, not before."""
    _inherit = 'construction.retention.release'

    def action_post(self):
        for release in self:
            contract = release.contract_id
            provisional = contract.handover_ids.filtered(
                lambda h: h.handover_type == 'provisional'
                and h.state == 'accepted')[:1]
            if not provisional:
                raise UserError(_(
                    "%(contract)s was never taken over, so the defects period "
                    "has not started and the retention is not due. Raise the "
                    "provisional handover first.",
                    contract=contract.name))
            if not provisional.is_warranty_elapsed:
                raise UserError(_(
                    "The defects liability period runs until %(until)s. "
                    "Releasing the retention before then gives up the only "
                    "security the company holds over the defects.",
                    until=provisional.warranty_end))
            if provisional.open_snag_count:
                raise UserError(_(
                    "%(count)s snag(s) are still open on %(handover)s.",
                    count=provisional.open_snag_count,
                    handover=provisional.name))
        return super().action_post()
