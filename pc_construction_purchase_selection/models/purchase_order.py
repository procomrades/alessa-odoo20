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
    other_quotation_ids = fields.Many2many(
        'purchase.order', compute='_compute_other_quotations',
        string="Quotations compared with this one",
        help="The other quotations in this comparison. Not "
             "alternative_po_ids, which includes this order itself.")
    alternative_count = fields.Integer(compute='_compute_other_quotations')
    is_comparison = fields.Boolean(compute='_compute_other_quotations',
                                   string="Part of a comparison")
    can_choose = fields.Boolean(
        compute='_compute_can_choose', string="Open to being chosen",
        help="There is something to compare, nothing has been chosen yet, "
             "and this quotation is still a quotation.")
    selection_blockers = fields.Html(
        compute='_compute_selection_blockers', string="Standing in the way",
        help="What will refuse a choice here, read from the same helper the "
             "refusal itself raises from.")

    @api.depends('selected_uid')
    def _compute_is_selected(self):
        for order in self:
            order.is_selected = bool(order.selected_uid)

    @api.depends('alternative_po_ids')
    def _compute_other_quotations(self):
        for order in self:
            others = order._other_quotations()
            order.other_quotation_ids = others
            order.alternative_count = len(others)
            order.is_comparison = bool(others)

    @api.depends('other_quotation_ids', 'is_selected', 'state')
    def _compute_can_choose(self):
        for order in self:
            order.can_choose = bool(
                order.other_quotation_ids and not order.is_selected
                and order.state in ('draft', 'sent'))

    @api.depends('can_choose', 'alternative_count', 'selection_reason',
                 'other_quotation_ids.state')
    def _compute_selection_blockers(self):
        """The whole banner, in one field.

        One field and not a sentence written into the form around a count:
        a sentence split across an inline field becomes two terms to
        translate and reads backwards in Arabic.
        """
        for order in self:
            if not order.can_choose:
                order.selection_blockers = False
                continue
            notice = _(
                "This quotation is being compared against %(count)s other "
                "quotation(s) and none has been chosen yet. Confirm refuses "
                "it until the choice and its reason are recorded.",
                count=order.alternative_count)
            blockers = order._selection_blockers()
            order.selection_blockers = "<p>%s</p>%s" % (
                notice,
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else "")

    def _other_quotations(self):
        """The alternatives, genuinely excluding this order.

        alternative_po_ids is a related One2many onto the group's orders
        with a domain that excludes self, and that domain excludes nothing:
        measured on a group of two, both Python and the form's own read
        return this order among its alternatives. So the field cannot be
        used for a count, for a comparison list, or to decide whether there
        is a comparison at all - an order left alone in a group reads as
        having one alternative, itself.
        """
        self.ensure_one()
        return self.alternative_po_ids - self

    def _selection_blockers(self):
        """Everything that will refuse a choice here, in plain words.

        The screen and the refusal read this one list. A buyer pressed
        Choose and was told to give a reason for a field that lives on
        another page of the form; worse, the reason he could not see was
        sometimes an alternative already confirmed by somebody else, which
        no amount of typing would clear.
        """
        self.ensure_one()
        blockers = []
        if not (self.selection_reason or '').strip():
            blockers.append(_(
                "No reason is recorded for the choice. The file has to "
                "answer later, without the person who decided, why this "
                "quotation was taken."))
        live = self.other_quotation_ids.filtered(
            lambda o: o.state == 'purchase')
        if live:
            blockers.append(_(
                "%(names)s %(verb)s already confirmed. Choosing this "
                "quotation would not undo that, and nothing here cancels a "
                "committed order: settle it with the vendor first.",
                names=", ".join(live.mapped('name')),
                verb=_("is") if len(live) == 1 else _("are")))
        return blockers

    def action_select_quotation(self):
        """Record the decision, then let Odoo clear the alternatives.

        Separate from confirming: choosing says which quotation the company
        wants, and confirming commits it. Keeping them apart is what lets a
        choice be reviewed before any money is committed, and it is why this
        method never calls button_confirm.
        """
        self.ensure_one()
        if not self.other_quotation_ids:
            raise UserError(_(
                "%s has nothing to compare against. A choice between one "
                "quotation and nothing is not a comparison: create the "
                "alternatives first.", self.name))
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
        # the reason, and never cancelling or overriding an alternative that
        # is already committed: both read from the list the form shows, so
        # the refusal can say nothing the buyer had not already been told
        blockers = self._selection_blockers()
        if blockers:
            raise UserError(_(
                "%(name)s cannot be chosen yet:\n\n%(blockers)s",
                name=self.name,
                blockers="\n".join("- %s" % b for b in blockers)))

        self.write({'selected_uid': self.env.uid,
                    'selected_on': fields.Datetime.now()})
        # Odoo's own clearing: it zeroes the other alternatives' quantities
        # and leaves every line in state purchase or cancel untouched
        others = self.other_quotation_ids.order_line.filtered(
            lambda l: l.product_qty and not l.display_type)
        if others:
            others.action_clear_quantities()
        self.message_post(body=_(
            "<p>Chosen over %(count)s alternative(s) by %(user)s.</p>"
            "<p>Reason: %(reason)s</p>"
            "<p>This records the choice. The order is not confirmed by it.</p>",
            count=len(self.other_quotation_ids),
            user=self.env.user.display_name, reason=self.selection_reason))
        return True

    def button_confirm(self):
        """Confirming is its own act, and it does not pretend to be a choice.

        A comparison that was never decided must not be settled by somebody
        confirming one of the quotations: that is how the losing quotations
        end up with no recorded reason.

        It gates on the real alternatives, not on alternative_po_ids. Gating
        on that field deadlocked any order left alone in a purchase group -
        three quotations sent, two vendors never answered and their drafts
        were deleted - because the field still held the order itself. Confirm
        refused it as an undecided comparison, and Choose refused it as a
        comparison with nothing to compare: the order could not be taken
        forward at all.
        """
        for order in self:
            if order.other_quotation_ids and not order.is_selected:
                raise UserError(_(
                    "%(name)s is one of %(count)s quotations being compared "
                    "and none has been chosen yet. Record the choice and its "
                    "reason first; confirming is a separate step.",
                    name=order.name,
                    count=len(order.other_quotation_ids) + 1))
        return super().button_confirm()
