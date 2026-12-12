from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    """Revisions of a quotation, kept apart from its commercial state.

    A quotation is re-priced several times before anyone agrees to it, and
    each of those is a document that was sent. Editing the one that was sent
    loses what the customer was actually shown.

    Which revision the customer accepted is not the latest one by date: it is
    the one that was confirmed. Odoo already says that with state 'sale', so
    nothing new says it again.

    Internal approval is a different thing from the customer accepting, and
    is recorded separately: the company approves a price before offering it.
    """
    _inherit = 'sale.order'

    revision_number = fields.Integer(default=0, readonly=True, copy=False,
                                     tracking=True)
    previous_revision_id = fields.Many2one(
        'sale.order', string="Revision of", readonly=True, copy=False,
        ondelete='restrict')
    next_revision_ids = fields.One2many(
        'sale.order', 'previous_revision_id', string="Revised by")
    revision_reason = fields.Text(copy=False)
    revision_count = fields.Integer(compute='_compute_revision_count')

    internal_approval_uid = fields.Many2one(
        'res.users', string="Approved internally by", readonly=True,
        copy=False, tracking=True)
    internal_approval_on = fields.Datetime(
        string="Approved internally on", readonly=True, copy=False)

    # --- what the customer actually did ----------------------------------
    acceptance_mode = fields.Selection(
        [('signature', "Signed online"),
         ('document', "Accepted in writing"),
         ('verbal', "Accepted verbally, recorded")],
        string="Accepted by", copy=False, tracking=True)
    acceptance_reference = fields.Char(
        string="Acceptance reference", copy=False, tracking=True,
        help="The letter, email or order number the customer accepted with.")
    acceptance_date = fields.Date(copy=False, tracking=True)
    acceptance_uid = fields.Many2one(
        'res.users', string="Recorded by", readonly=True, copy=False)
    is_customer_accepted = fields.Boolean(
        compute='_compute_is_customer_accepted', store=True,
        help="The customer accepting is not the same as a colleague pressing "
             "Confirm. This says the customer did.")

    ACCEPTANCE_EVIDENCE = ('acceptance_mode', 'acceptance_reference',
                           'acceptance_date')

    @api.depends('signature', 'acceptance_uid')
    def _compute_is_customer_accepted(self):
        """Typed evidence is not accepted evidence until somebody records it.

        The fields are editable so the evidence can be entered, so the flag
        cannot read them: it reads the signature the customer left, or the
        recording that a named person stands behind.
        """
        for order in self:
            order.is_customer_accepted = bool(order.signature) or bool(
                order.acceptance_uid)

    def action_record_acceptance(self):
        """Record how the customer accepted, where they did not sign online.

        Confirming an order is something a colleague can do: Odoo lets it
        through with require_signature set and no signature at all, which was
        measured. For a contract that is not evidence, so what the customer
        did is recorded here, by somebody who is allowed to say it.
        """
        self.ensure_one()
        if not self.env.user.has_group('sales_team.group_sale_salesman'):
            raise UserError(_(
                "Recording a customer's acceptance needs a salesperson's "
                "right."))
        if not self.acceptance_mode:
            raise UserError(_(
                "Say how the customer accepted: signed, in writing, or "
                "verbally and recorded."))
        if self.acceptance_mode != 'signature' and not (
                self.acceptance_reference or '').strip():
            raise UserError(_(
                "An acceptance that is not a signature needs its reference - "
                "the letter, email or order number it came on."))
        # one quotation of a chain is accepted, not two: take the chain's rows
        # so two people recording at once cannot each find the chain free
        chain = self._revision_chain()
        if chain:
            self.env.cr.execute(
                "SELECT id FROM sale_order WHERE id IN %s ORDER BY id FOR UPDATE",
                [tuple(chain.ids)])
            self.env.invalidate_all()
        accepted = (chain - self).filtered('is_customer_accepted')
        if accepted:
            raise UserError(_(
                "%(other)s of this chain is already accepted. A customer "
                "accepts one revision, not two: the accepted one is the "
                "agreement.", other=", ".join(accepted.mapped('name'))))
        self.write({
            'acceptance_date': self.acceptance_date or fields.Date.context_today(self),
            'acceptance_uid': self.env.uid,
        })
        self.message_post(body=_(
            "Customer acceptance recorded: %(mode)s, reference %(ref)s.",
            mode=dict(self._fields['acceptance_mode'].selection)[self.acceptance_mode],
            ref=self.acceptance_reference or _("signature")))
        return True

    def write(self, vals):
        """Recorded acceptance is evidence, so it does not get edited later.

        Not a readonly attribute on the form: readonly stops the form and
        nothing else. An import or a line of code would walk past it, and the
        reference the customer accepted on would change with no trace.
        """
        touched = [f for f in self.ACCEPTANCE_EVIDENCE if f in vals]
        if touched:
            recorded = self.filtered('acceptance_uid')
            if recorded:
                raise UserError(_(
                    "%(names)s already carries the customer's recorded "
                    "acceptance. It is the evidence and is not edited: if it "
                    "was recorded wrongly, say so in the chatter and raise a "
                    "revision.", names=", ".join(recorded.mapped('name'))))
        return super().write(vals)

    @api.depends('previous_revision_id', 'next_revision_ids')
    def _compute_revision_count(self):
        for order in self:
            order.revision_count = len(order._revision_chain())

    def _revision_chain(self):
        """Every revision of this quotation, oldest first."""
        self.ensure_one()
        first = self
        seen = set()
        while first.previous_revision_id and first.id not in seen:
            seen.add(first.id)
            first = first.previous_revision_id
        chain = first
        current = first
        while current.next_revision_ids:
            current = current.next_revision_ids[0]
            chain |= current
        return chain

    def action_internal_approval(self):
        """The company approves the price before it is offered.

        Separate from the customer accepting it, which is the confirmation.
        """
        for order in self:
            if order.state not in ('draft', 'sent'):
                raise UserError(_(
                    "%s is no longer a quotation.", order.name))
            order.write({
                'internal_approval_uid': self.env.uid,
                'internal_approval_on': fields.Datetime.now(),
            })
        return True

    def action_new_revision(self):
        """Copy this quotation into a new revision, and retire this one.

        The figures, the lines and the terms of the revision being replaced
        are untouched: it is cancelled so that two revisions cannot both be
        accepted, which is a change of state, not of what was quoted.
        """
        self.ensure_one()
        if self.state == 'sale':
            raise UserError(_(
                "%s has been accepted by the customer. A revision after "
                "acceptance is a change to the contract, not to the "
                "quotation.", self.name))
        if self.state == 'cancel':
            raise UserError(_(
                "%s was already replaced or cancelled.", self.name))
        # a quotation that is already working must not be cancelled from here
        live = self._cycle_live_links()
        if live:
            raise UserError(_(
                "%(name)s cannot be replaced: %(what)s. Revising it would "
                "cancel work that is already under way.",
                name=self.name, what=", ".join(live)))

        revision = self.copy({
            'revision_number': self.revision_number + 1,
            'previous_revision_id': self.id,
            'revision_reason': False,
            'internal_approval_uid': False,
            'internal_approval_on': False,
            # the terms travel with the copy, so the revision starts from what
            # was offered rather than from today's template
            'note': self.note,
        })
        self._action_cancel()
        self.message_post(body=_(
            "Replaced by revision %(number)s, %(name)s.",
            number=revision.revision_number, name=revision.name))
        revision.message_post(body=_(
            "Revision %(number)s of %(name)s.",
            number=revision.revision_number, name=self.name))
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': revision.id,
            'view_mode': 'form',
        }

    def _cycle_live_links(self):
        """Whatever would be cancelled with this quotation, in plain words."""
        self.ensure_one()
        live = []
        if self.invoice_ids.filtered(lambda m: m.state != 'cancel'):
            live.append(_("it has invoices"))
        if 'construction_contract_id' in self._fields and self.construction_contract_id:
            live.append(_("it has a contract"))
        pickings = getattr(self, 'picking_ids', None)
        if pickings and pickings.filtered(lambda p: p.state not in ('cancel', 'draft')):
            live.append(_("it has deliveries"))
        if self.is_customer_accepted:
            live.append(_("the customer has accepted it"))
        return live

    def action_view_revisions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Revisions"),
            'res_model': 'sale.order',
            'domain': [('id', 'in', self._revision_chain().ids)],
            'view_mode': 'list,form',
        }
