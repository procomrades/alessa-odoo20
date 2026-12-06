from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    """Why this quotation, and not the other two.

    Odoo compares the quotations and, when one is chosen, zeroes the others'
    quantities. It confirms nothing and cancels nothing, which was verified
    in purchase_alternative: action_choose skips any line already in state
    'purchase' or 'cancel'. So the comparison itself is sound.

    What is missing is the record of the decision. A file that shows three
    quotations and one order, with nothing saying why the dearest was taken
    because the cheapest could not deliver in time, is not auditable.
    """
    _inherit = 'purchase.order'

    selection_reason = fields.Text(
        string="Why this quotation", copy=False, tracking=True,
        help="The reason this quotation was chosen over the alternatives "
             "compared with it - price, delivery, terms, or a condition the "
             "others could not meet.")
    selected_uid = fields.Many2one('res.users', string="Chosen by",
                                   readonly=True, copy=False, tracking=True)
    selected_on = fields.Datetime(string="Chosen on", readonly=True,
                                  copy=False, tracking=True)
    is_selected = fields.Boolean(compute='_compute_is_selected', store=True,
                                 string="Selected quotation")
    alternative_count = fields.Integer(compute='_compute_alternative_count')

    @api.depends('selected_uid')
    def _compute_is_selected(self):
        for order in self:
            order.is_selected = bool(order.selected_uid)

    @api.depends('alternative_po_ids')
    def _compute_alternative_count(self):
        for order in self:
            order.alternative_count = len(order._other_quotations())

    def _other_quotations(self):
        """The alternatives, genuinely excluding this order.

        alternative_po_ids is a related One2many onto the group's orders
        with a domain that excludes self. A domain on a related field
        filters the view, not the value read in Python, so in code the
        field includes this order - which made choosing a quotation zero
        its own quantity and leave the chosen order worth nothing.
        """
        self.ensure_one()
        return self.alternative_po_ids - self

    def action_select_quotation(self):
        """Record the decision, then let Odoo clear the alternatives.

        Separate from confirming: choosing says which quotation the company
        wants, and confirming commits it. Keeping them apart is what lets a
        choice be reviewed before any money is committed, and it is why this
        method never calls button_confirm.
        """
        self.ensure_one()
        if not self._other_quotations():
            raise UserError(_(
                "%s has nothing to compare against. A choice between one "
                "quotation and nothing is not a comparison: create the "
                "alternatives first.", self.name))
        if not (self.selection_reason or '').strip():
            raise UserError(_(
                "Say why this quotation was chosen. The file has to answer "
                "that question later without the person who decided."))
        if self.is_selected:
            raise UserError(_(
                "%(name)s was already chosen by %(user)s on %(when)s. A "
                "decision that was made is not made again quietly: if the "
                "choice has changed, say so in the chatter and record the "
                "new comparison.",
                name=self.name, user=self.selected_uid.display_name,
                when=self.selected_on))
        if self.state not in ('draft', 'sent'):
            raise UserError(_(
                "%(name)s is already %(state)s, so there is nothing left to "
                "choose.", name=self.name, state=self.state))
        # never cancel or override a live order: if one of the alternatives
        # is already committed, that is a situation for a person to resolve
        live = self._other_quotations().filtered(
            lambda o: o.state == 'purchase')
        if live:
            raise UserError(_(
                "%(names)s %(verb)s already confirmed. Choosing this "
                "quotation would not undo that, and nothing here will cancel "
                "a committed order: settle it with the vendor first.",
                names=", ".join(live.mapped('name')),
                verb=_("is") if len(live) == 1 else _("are")))

        self.write({'selected_uid': self.env.uid,
                    'selected_on': fields.Datetime.now()})
        # Odoo's own clearing: it zeroes the other alternatives' quantities
        # and leaves every line in state purchase or cancel untouched
        others = self._other_quotations().order_line.filtered(
            lambda l: l.product_qty and not l.display_type)
        if others:
            others.action_clear_quantities()
        self.message_post(body=_(
            "<p>Chosen over %(count)s alternative(s) by %(user)s.</p>"
            "<p>Reason: %(reason)s</p>"
            "<p>This records the choice. The order is not confirmed by it.</p>",
            count=len(self._other_quotations()),
            user=self.env.user.display_name, reason=self.selection_reason))
        return True

    def button_confirm(self):
        """Confirming is its own act, and it does not pretend to be a choice.

        A comparison that was never decided must not be settled by somebody
        confirming one of the quotations: that is how the losing quotations
        end up with no recorded reason.
        """
        for order in self:
            if order.alternative_po_ids and not order.is_selected:
                raise UserError(_(
                    "%(name)s is one of %(count)s quotations being compared "
                    "and none has been chosen yet. Record the choice and its "
                    "reason first; confirming is a separate step.",
                    name=order.name,
                    count=len(order._other_quotations()) + 1))
        return super().button_confirm()
