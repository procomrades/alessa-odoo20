from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionChangeOrder(models.Model):
    """A variation to the contract, and the record of what it changed.

    A lump sum that quietly grows is not a lump sum. So extra work does not
    arrive by over-measuring an item: it arrives here, where somebody prices
    it, somebody approves it, and the contract value and the item ceilings
    move together with the original figures kept beside them.

    The baseline is never overwritten. `original_value` on the contract is
    stamped the first time a variation is approved, so the agreed price and
    the price after variations are both answerable afterwards.
    """
    _name = 'construction.change.order'
    _description = "Change Order"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'contract_id, date, id'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       tracking=True)
    contract_id = fields.Many2one('construction.contract', required=True,
                                  index=True, ondelete='cascade', tracking=True)
    project_id = fields.Many2one(related='contract_id.project_id', store=True)
    partner_id = fields.Many2one(related='contract_id.partner_id', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today,
                       tracking=True)
    origin = fields.Selection(
        [('client', "Client instruction"),
         ('consultant', "Consultant instruction"),
         ('site', "Site condition"),
         ('design', "Design development")],
        required=True, default='client', tracking=True,
        string="Raised by")
    reference = fields.Char(
        string="Instruction reference", tracking=True,
        help="The letter, site instruction or variation order number this "
             "change came on.")
    reason = fields.Text(required=True,
                         help="What changed and why the contract has to move.")
    time_extension_days = fields.Integer(
        string="Time extension (days)", tracking=True,
        help="Days added to the contract period. A variation that adds work "
             "without adding time is a decision somebody should make "
             "knowingly.")

    state = fields.Selection(
        [('draft', "Draft"),
         ('submitted', "Submitted"),
         ('approved', "Approved"),
         ('rejected', "Rejected"),
         ('cancel', "Cancelled")],
        default='draft', required=True, tracking=True)
    submitted_uid = fields.Many2one('res.users', string="Submitted by",
                                    readonly=True, copy=False)
    approved_uid = fields.Many2one('res.users', string="Approved by",
                                   readonly=True, copy=False, tracking=True)
    approved_on = fields.Datetime(readonly=True, copy=False, tracking=True)
    rejection_reason = fields.Text(tracking=True)

    line_ids = fields.One2many('construction.change.order.line',
                               'change_order_id', string="Variation Items",
                               copy=True)
    amount = fields.Monetary(compute='_compute_amount', store=True,
                             string="Variation value")
    contract_value_before = fields.Monetary(readonly=True, copy=False)
    contract_value_after = fields.Monetary(readonly=True, copy=False)

    @api.depends('line_ids.amount')
    def _compute_amount(self):
        for order in self:
            order.amount = sum(order.line_ids.mapped('amount'))

    # ------------------------------------------------------------------
    # the workflow
    # ------------------------------------------------------------------
    def action_submit(self):
        for order in self:
            if order.state != 'draft':
                raise UserError(_("Only a draft change order can be submitted."))
            if not order.line_ids:
                raise UserError(_(
                    "%s changes nothing. A variation says which items move "
                    "and by how much.", order.name))
            if not order.name or order.name in UNNUMBERED:
                order.name = self.env['ir.sequence'].next_by_code(
                    'construction.change.order') or _("New")
            order.write({'state': 'submitted',
                         'submitted_uid': self.env.uid})

    def action_approve(self):
        """Approve the variation, and move the contract with it."""
        for order in self:
            if order.state != 'submitted':
                raise UserError(_(
                    "Only a submitted change order can be approved."))
            if order.submitted_uid == self.env.user and not self.env.su:
                raise UserError(_(
                    "%(user)s submitted this variation and cannot also "
                    "approve it. Approval comes from somebody else.",
                    user=self.env.user.display_name))
            if not self.env.user.has_group(
                    'pc_construction_lifecycle.group_change_order_approver'):
                raise UserError(_(
                    "Approving a variation changes the contract value, so it "
                    "needs the variation approver right."))
            contract = order.contract_id
            if contract.state != 'open':
                raise UserError(_(
                    "%(contract)s is %(state)s, so it cannot take a "
                    "variation.", contract=contract.name,
                    state=contract.state))
            before = contract.contract_value
            order._apply_to_contract()
            order.write({
                'state': 'approved',
                'approved_uid': self.env.uid,
                'approved_on': fields.Datetime.now(),
                'contract_value_before': before,
                'contract_value_after': contract.contract_value,
            })
            contract.message_post(body=_(
                "<p>Variation %(name)s approved: %(amount)s.</p>"
                "<p>Contract value %(before)s &rarr; %(after)s. "
                "Original agreed value %(orig)s is unchanged.</p>"
                "<p>%(reason)s</p>",
                name=order.name, amount=order.amount, before=before,
                after=contract.contract_value,
                orig=contract.original_value, reason=order.reason))
        return True

    def _apply_to_contract(self):
        """Move the item ceilings and the contract value together.

        Adding to the contract value without raising the item it was added
        for would leave a certificate unable to measure the work: the lump
        sum check and the per-item over-measure guard both have to agree
        with the new agreement.
        """
        self.ensure_one()
        contract = self.contract_id
        # stamp the baseline once, the first time anything varies it
        if not contract.original_value:
            contract.original_value = contract.contract_value
        for line in self.line_ids:
            boq = line.boq_line_id
            if boq:
                boq.quantity += line.quantity
                if line.rate:
                    boq.rate = line.rate
            else:
                boq = self.env['construction.contract.boq'].create({
                    'contract_id': contract.id,
                    'code': line.code or '',
                    'name': line.name,
                    'uom_id': line.uom_id.id,
                    'quantity': line.quantity,
                    'rate': line.rate,
                    'sequence': 900,
                })
                line.boq_line_id = boq.id
        contract.contract_value += self.amount
        if self.time_extension_days and contract.date_end:
            contract.date_end = fields.Date.add(
                contract.date_end, days=self.time_extension_days)

    def action_reject(self):
        for order in self:
            if order.state not in ('draft', 'submitted'):
                raise UserError(_(
                    "%s is not awaiting a decision.", order.name))
            if not (order.rejection_reason or '').strip():
                raise UserError(_("A rejected variation says why."))
            order.state = 'rejected'

    def action_cancel(self):
        for order in self:
            if order.state == 'approved':
                raise UserError(_(
                    "%s is approved and part of the contract. Raise another "
                    "variation to undo it: the history stays.", order.name))
            order.state = 'cancel'

    def write(self, vals):
        """An approved variation is the agreement, so it is not edited."""
        protected = set(vals) - {'state', 'message_ids',
                                 'message_follower_ids', 'activity_ids',
                                 'message_main_attachment_id',
                                 'contract_value_before',
                                 'contract_value_after', 'approved_uid',
                                 'approved_on'}
        if protected:
            approved = self.filtered(lambda o: o.state == 'approved')
            if approved:
                raise UserError(_(
                    "%s is approved. A variation that was agreed is not "
                    "edited: raise another one.",
                    ", ".join(approved.mapped('name'))))
        return super().write(vals)


class ConstructionChangeOrderLine(models.Model):
    """One item the variation adds, removes or re-rates."""
    _name = 'construction.change.order.line'
    _description = "Change Order Line"
    _order = 'change_order_id, sequence, id'

    change_order_id = fields.Many2one('construction.change.order',
                                      required=True, ondelete='cascade',
                                      index=True)
    company_id = fields.Many2one(related='change_order_id.company_id',
                                 store=True)
    currency_id = fields.Many2one(related='change_order_id.currency_id')
    sequence = fields.Integer(default=10)
    boq_line_id = fields.Many2one(
        'construction.contract.boq', string="Existing Item",
        domain="[('contract_id', '=', parent.contract_id)]",
        help="Leave empty for work the contract does not carry yet.")
    code = fields.Char(string="Item")
    name = fields.Char(string="Description", required=True)
    uom_id = fields.Many2one('uom.uom', string="Unit")
    quantity = fields.Float(
        digits='Product Unit', default=1.0,
        help="The change in quantity. Negative removes work from the "
             "contract, which is an omission and just as much a variation.")
    rate = fields.Monetary()
    amount = fields.Monetary(compute='_compute_amount', store=True)

    @api.depends('quantity', 'rate')
    def _compute_amount(self):
        for line in self:
            line.amount = line.quantity * line.rate

    @api.constrains('quantity', 'boq_line_id')
    def _check_an_omission_leaves_the_item_standing(self):
        """An omission cannot take away work already certified.

        Removing 30 units from an item of which 20 are measured and paid
        would leave the certificate measuring more than the contract carries,
        and the next one unable to post at all.
        """
        for line in self:
            boq = line.boq_line_id
            if not boq or float_compare(line.quantity, 0.0,
                                        precision_digits=3) >= 0:
                continue
            remaining = boq.quantity + line.quantity
            if float_compare(remaining, boq.certified_qty,
                             precision_digits=3) < 0:
                raise ValidationError(_(
                    "%(item)s has %(certified)s certified, so the contract "
                    "cannot be cut to %(remaining)s. Work that was measured "
                    "and paid for is not omitted: a correction certificate "
                    "reduces a measure.",
                    item=boq.name, certified=boq.certified_qty,
                    remaining=remaining))
