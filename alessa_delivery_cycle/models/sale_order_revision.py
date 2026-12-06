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

    def action_view_revisions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Revisions"),
            'res_model': 'sale.order',
            'domain': [('id', 'in', self._revision_chain().ids)],
            'view_mode': 'list,form',
        }
