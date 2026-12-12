from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_round, formatLang

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionSubcontract(models.Model):
    """A subcontract and its bill of quantities."""
    _name = 'construction.subcontract'
    _description = "Subcontract"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_start desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       readonly=True, tracking=True)
    title = fields.Char(required=True, tracking=True,
                        help="What the subcontractor is engaged to do.")
    project_id = fields.Many2one('project.project', required=True, tracking=True)
    analytic_account_id = fields.Many2one(
        'account.analytic.account', compute='_compute_analytic', store=True,
        readonly=False)
    partner_id = fields.Many2one('res.partner', string="Subcontractor",
                                 required=True, tracking=True,
                                 domain="[('supplier_rank', '>', 0)]")
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date_start = fields.Date(default=fields.Date.context_today, tracking=True)
    date_end = fields.Date(tracking=True)

    retention_percent = fields.Float(string="Retention %", default=10.0, tracking=True)
    advance_percent = fields.Float(string="Advance %", default=10.0, tracking=True)
    recovery_percent = fields.Float(
        string="Advance Recovery %", default=0.0, tracking=True,
        help="Share of each certificate applied against the advance. Left at "
             "zero it follows the advance percentage.")

    boq_line_ids = fields.One2many('construction.subcontract.boq', 'subcontract_id',
                                   string="Bill of Quantities")
    certificate_ids = fields.One2many('construction.subcontract.certificate',
                                      'subcontract_id')
    advance_ids = fields.One2many('construction.subcontract.advance', 'subcontract_id')
    retention_release_ids = fields.One2many(
        'construction.subcontract.retention', 'subcontract_id')

    contract_value = fields.Monetary(compute='_compute_contract_value', store=True)
    certified_to_date = fields.Monetary(compute='_compute_position')
    materials_on_site = fields.Monetary(compute='_compute_position')
    retention_held = fields.Monetary(compute='_compute_position')
    retention_released = fields.Monetary(compute='_compute_position')
    retention_outstanding = fields.Monetary(compute='_compute_position')
    advance_paid = fields.Monetary(compute='_compute_position')
    advance_recovered = fields.Monetary(compute='_compute_position')
    advance_outstanding = fields.Monetary(compute='_compute_position')
    balance_to_complete = fields.Monetary(compute='_compute_position')

    state = fields.Selection([('draft', "Draft"), ('open', "In Progress"),
                              ('closed', "Closed")], default='draft', tracking=True)

    certified_count = fields.Integer(compute='_compute_standing',
                                     string="Certificates certified")
    in_flight_count = fields.Integer(compute='_compute_standing',
                                     string="Certificates in flight")
    boq_locked = fields.Boolean(
        compute='_compute_standing', string="Bill of quantities locked",
        help="Money has been certified against this bill of quantities, so "
             "its quantities and rates are no longer the company's to edit.")
    close_blockers = fields.Html(
        compute='_compute_close_blockers', string="Standing in the way",
        help="What closing or re-opening this subcontract will refuse, and "
             "what it would leave behind.")

    @api.depends('project_id')
    def _compute_analytic(self):
        for sub in self:
            if not sub.analytic_account_id:
                sub.analytic_account_id = sub.project_id.account_id

    @api.depends('boq_line_ids.amount')
    def _compute_contract_value(self):
        for sub in self:
            sub.contract_value = sum(sub.boq_line_ids.mapped('amount'))

    @api.depends('certificate_ids.state', 'certificate_ids.work_amount',
                 'certificate_ids.materials_on_site',
                 'certificate_ids.retention_amount',
                 'certificate_ids.advance_recovery',
                 'advance_ids.state', 'advance_ids.amount',
                 'retention_release_ids.state', 'retention_release_ids.amount',
                 'contract_value')
    def _compute_position(self):
        for sub in self:
            posted = sub.certificate_ids.filtered(lambda c: c.state == 'posted')
            sub.certified_to_date = sum(posted.mapped('work_amount'))
            sub.materials_on_site = sum(posted.mapped('materials_on_site'))
            sub.retention_held = sum(posted.mapped('retention_amount'))
            sub.advance_recovered = sum(posted.mapped('advance_recovery'))
            sub.retention_released = sum(
                sub.retention_release_ids.filtered(
                    lambda r: r.state == 'posted').mapped('amount'))
            sub.retention_outstanding = sub.retention_held - sub.retention_released
            sub.advance_paid = sum(
                sub.advance_ids.filtered(lambda a: a.state == 'posted').mapped('amount'))
            sub.advance_outstanding = sub.advance_paid - sub.advance_recovered
            sub.balance_to_complete = sub.contract_value - sub.certified_to_date

    @api.depends('certificate_ids.state')
    def _compute_standing(self):
        for sub in self:
            certified = sub.certificate_ids.filtered(
                lambda c: c.state == 'posted')
            sub.certified_count = len(certified)
            sub.in_flight_count = len(sub.certificate_ids.filtered(
                lambda c: c.state not in ('posted', 'cancel')))
            sub.boq_locked = bool(certified)

    @api.depends('state', 'certificate_ids.state', 'retention_outstanding',
                 'advance_outstanding')
    def _compute_close_blockers(self):
        """The banner, from the same two helpers the refusals raise from."""
        for sub in self:
            parts = []
            for heading, blockers in (
                    (_("Closing is refused:"), sub._close_blockers()),
                    (_("Reopening is refused:"), sub._draft_blockers()),
                    (_("Closing would leave this behind:"),
                     sub._close_warnings())):
                if blockers:
                    parts.append("<p>%s</p><ul>%s</ul>" % (
                        heading,
                        "".join("<li>%s</li>" % b for b in blockers)))
            sub.close_blockers = "".join(parts) or False

    def _close_blockers(self):
        """What refuses a close.

        A certificate still in the approval chain is the one thing closing
        must not strand: the subcontract leaves the open list, and a
        quantity surveyor's measure sits waiting for an approval nobody is
        looking for any more.
        """
        self.ensure_one()
        if self.state != 'open':
            return []
        blockers = []
        in_flight = self.certificate_ids.filtered(
            lambda c: c.state not in ('posted', 'cancel'))
        if in_flight:
            blockers.append(_(
                "%(count)s certificate(s) are still in the approval chain: "
                "%(names)s. Post or cancel them first - closing would leave "
                "a measure waiting for an approval nobody is looking for.",
                count=len(in_flight),
                names=", ".join(in_flight.mapped('name'))))
        return blockers

    def _close_warnings(self):
        """What closing leaves open, which is not the same as refusing it.

        Retention is released after the defects period, often long after the
        last certificate, and an advance can outlive the work too. Neither
        is a reason to refuse a close; both are a reason to say so, because
        a closed subcontract leaves the list the money is chased from.
        """
        self.ensure_one()
        if self.state != 'open':
            return []
        warnings = []
        if self.retention_outstanding:
            warnings.append(_(
                "%(amount)s of retention is still held and not released.",
                amount=self._money(self.retention_outstanding)))
        if self.advance_outstanding:
            warnings.append(_(
                "%(amount)s of the advance is still unrecovered.",
                amount=self._money(self.advance_outstanding)))
        return warnings

    def _money(self, amount):
        self.ensure_one()
        return formatLang(self.env, amount, currency_obj=self.currency_id)

    def _draft_blockers(self):
        """What refuses a return to draft.

        Reset to Draft had no guard at all, and the bill of quantities is
        edited in place on this form. So a subcontract with certified money
        against it could be put back to draft and its quantities and rates
        changed underneath that money. Measured: the contract quantity went
        from 100 to 10 with 50 already certified and posted, and nothing
        refused it.
        """
        self.ensure_one()
        if self.state == 'draft':
            return []
        blockers = []
        certified = self.certificate_ids.filtered(lambda c: c.state == 'posted')
        if certified:
            blockers.append(_(
                "%(count)s certificate(s) have been certified against this "
                "bill of quantities (%(names)s). Draft would make its "
                "quantities and rates editable again, behind money already "
                "paid.",
                count=len(certified),
                names=", ".join(certified.mapped('name'))))
        return blockers

    @api.constrains('retention_percent', 'advance_percent', 'recovery_percent')
    def _check_percentages(self):
        for sub in self:
            for name, label in (('retention_percent', _("Retention %")),
                                ('advance_percent', _("Advance %")),
                                ('recovery_percent', _("Advance Recovery %"))):
                if not 0.0 <= sub[name] <= 100.0:
                    raise ValidationError(_(
                        "%(label)s must be between 0 and 100 (got %(value)s).",
                        label=label, value=sub[name]))

    def _effective_recovery_percent(self):
        self.ensure_one()
        return self.recovery_percent or self.advance_percent

    def _account(self, field_name, label):
        self.ensure_one()
        account = self.company_id[field_name]
        if not account:
            raise UserError(_(
                "No %(label)s account is configured for %(company)s.\n\n"
                "Set it in Accounting ‣ Configuration ‣ Settings ‣ Subcontracting.",
                label=label, company=self.company_id.display_name))
        return account

    def action_open(self):
        for sub in self:
            if not sub.boq_line_ids:
                raise UserError(_(
                    "%s has no bill of quantities, so nothing can be certified "
                    "against it.", sub.title))
            if not sub.name or sub.name in UNNUMBERED:
                sub.name = self.env['ir.sequence'].next_by_code(
                    'construction.subcontract') or _("New")
        self.write({'state': 'open'})

    def action_close(self):
        for sub in self:
            blockers = sub._close_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s cannot be closed yet:\n\n%(blockers)s",
                    name=sub.title,
                    blockers="\n".join("- %s" % b for b in blockers)))
            warnings = sub._close_warnings()
            if warnings:
                sub.message_post(body=_(
                    "<p>Closed with money still open:</p><ul>%s</ul>",
                    "".join("<li>%s</li>" % w for w in warnings)))
        self.write({'state': 'closed'})

    def action_draft(self):
        """Back to draft, where the bill of quantities is editable again.

        Which is why it is refused once anything has been certified. This
        had no guard of any kind: a subcontract with certified money against
        it went back to draft on a button press, and the bill of quantities
        is edited in place on the same form.
        """
        for sub in self:
            blockers = sub._draft_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s cannot go back to draft:\n\n%(blockers)s",
                    name=sub.title,
                    blockers="\n".join("- %s" % b for b in blockers)))
            sub.message_post(body=_(
                "Returned to draft from %(state)s. The bill of quantities "
                "is editable again.", state=sub.state))
        self.write({'state': 'draft'})


class ConstructionSubcontractBoq(models.Model):
    _name = 'construction.subcontract.boq'
    _description = "Subcontract Bill of Quantities Line"
    _order = 'subcontract_id, sequence, id'

    subcontract_id = fields.Many2one('construction.subcontract', required=True,
                                     ondelete='cascade')
    company_id = fields.Many2one(related='subcontract_id.company_id', store=True)
    currency_id = fields.Many2one(related='subcontract_id.currency_id')
    sequence = fields.Integer(default=10)
    code = fields.Char(string="Item", help="Bill of quantities item reference.")
    name = fields.Char(string="Description", required=True)
    uom_id = fields.Many2one('uom.uom', string="Unit")
    quantity = fields.Float(digits='Product Unit', default=1.0)
    rate = fields.Monetary(string="Rate")
    amount = fields.Monetary(compute='_compute_amount', store=True)

    certified_qty = fields.Float(compute='_compute_certified', digits='Product Unit',
                                 string="Certified Qty")
    certified_amount = fields.Monetary(compute='_compute_certified')
    remaining_qty = fields.Float(compute='_compute_certified', digits='Product Unit')

    @api.depends('quantity', 'rate')
    def _compute_amount(self):
        for line in self:
            line.amount = float_round(
                line.quantity * line.rate,
                precision_rounding=line.currency_id.rounding or 0.001)

    @api.depends('subcontract_id.certificate_ids.state',
                 'subcontract_id.certificate_ids.line_ids.cumulative_qty',
                 'quantity', 'rate')
    def _compute_certified(self):
        """Certified value read from the certificates, never re-priced here.

        It was the certified quantity times this line's CURRENT rate. Edit
        the rate after a certificate is posted and the item claimed a
        certified value the ledger had never seen: measured 1,000 against a
        subcontract that had certified 500. The certificates freeze their
        own amounts when they post, so the one on the document is the one
        that was paid.
        """
        CertLine = self.env['construction.subcontract.certificate.line']
        for line in self:
            posted = CertLine.search([
                ('boq_line_id', '=', line._origin.id),
                ('certificate_id.state', '=', 'posted'),
            ])
            qty = max(posted.mapped('cumulative_qty') or [0.0])
            line.certified_qty = qty
            line.certified_amount = max(
                posted.mapped('cumulative_amount') or [0.0])
            line.remaining_qty = line.quantity - qty

    @api.constrains('quantity', 'rate')
    def _check_values(self):
        for line in self:
            if float_compare(line.quantity, 0.0, precision_digits=3) < 0:
                raise ValidationError(_("A bill of quantities line cannot be negative."))
            # a contract quantity below what has been certified leaves the
            # item claiming a negative balance to complete: measured, 100
            # became 10 with 50 certified and nothing refused it
            if float_compare(line.quantity, line.certified_qty,
                             precision_digits=3) < 0:
                raise ValidationError(_(
                    "%(item)s: the contract quantity cannot be cut to "
                    "%(qty)s when %(certified)s has already been certified. "
                    "Raise a variation instead.",
                    item=line.name, qty=line.quantity,
                    certified=line.certified_qty))

    @api.constrains('rate')
    def _check_rate_not_moved_under_certified_work(self):
        """The screen locks a certified line's rate, so the model must too.

        The form marks it readonly, and a readonly column is a courtesy:
        an import, a server action or a list edited through another view
        writes straight past it. Keeping the rule in one place is the whole
        point - the half that is only on screen is the half that is not
        there at all.

        Re-rating work already certified is a variation, not an edit: the
        certificates keep what they were paid at, so the two would read
        side by side with nothing to say which the contract is worth.
        """
        for line in self:
            if float_compare(line.certified_qty, 0.0, precision_digits=3) > 0:
                raise ValidationError(_(
                    "%(item)s: the rate cannot be changed once %(certified)s "
                    "has been certified against it. Raise a variation, which "
                    "keeps what was already paid at the rate it was paid at.",
                    item=line.name, certified=line.certified_qty))
