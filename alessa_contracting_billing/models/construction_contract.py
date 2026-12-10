from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero, formatLang

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionContract(models.Model):
    _name = 'construction.contract'
    _description = "Construction Contract"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_start desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    project_id = fields.Many2one('project.project', required=True, tracking=True)
    analytic_account_id = fields.Many2one(
        'account.analytic.account', compute='_compute_analytic_account_id',
        store=True, readonly=False,
        help="Costs carrying this analytic account count towards completion.")
    partner_id = fields.Many2one('res.partner', string="Customer", required=True, tracking=True)
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date_start = fields.Date(default=fields.Date.context_today, tracking=True)
    date_end = fields.Date(tracking=True)
    state = fields.Selection(
        [('draft', "Draft"), ('open', "In Progress"), ('closed', "Closed")],
        default='draft', tracking=True)

    # --- commercial terms ------------------------------------------------
    contract_value = fields.Monetary(required=True, tracking=True,
                                     help="Total certified value of the contract, excluding variations.")
    estimated_cost = fields.Monetary(tracking=True,
                                     help="Budgeted cost at completion. Drives cost-to-cost completion.")
    retention_percent = fields.Float(string="Retention %", default=10.0, tracking=True)
    advance_percent = fields.Float(string="Advance %", default=10.0, tracking=True)
    recovery_percent = fields.Float(
        string="Advance Recovery %", default=0.0, tracking=True,
        help="Share of each certificate's gross value applied against the advance. "
             "Left at zero it defaults to the advance percentage.")

    poc_method = fields.Selection(
        [('cost', "Cost to cost"), ('milestone', "Milestones")],
        default='cost', required=True, tracking=True,
        string="Completion Method")
    manual_progress = fields.Float(
        string="Manual Progress %", tracking=True,
        help="Used when the completion method is Milestones.")

    certificate_ids = fields.One2many('construction.payment.certificate', 'contract_id')
    boq_line_ids = fields.One2many('construction.contract.boq', 'contract_id',
                                   string="Bill of Quantities")
    terms = fields.Html(
        string="Contract Terms", copy=False,
        help="The terms this contract was agreed on, copied from the accepted "
             "quotation. Changing the company's terms template afterwards "
             "does not change an agreement already made.")
    boq_total = fields.Monetary(compute='_compute_boq_total', store=True,
                                string="BoQ Total")
    recognition_ids = fields.One2many('construction.revenue.recognition', 'contract_id')
    advance_ids = fields.One2many('construction.customer.advance', 'contract_id')
    retention_release_ids = fields.One2many('construction.retention.release', 'contract_id')

    # --- progress --------------------------------------------------------
    actual_cost = fields.Monetary(compute='_compute_actual_cost',
                                  help="Costs booked to the contract's analytic account.")
    progress_percent = fields.Float(compute='_compute_progress_percent',
                                    string="Completion %", store=False)

    # --- billing position -------------------------------------------------
    certified_to_date = fields.Monetary(compute='_compute_certificate_totals')
    retention_held = fields.Monetary(compute='_compute_certificate_totals')
    retention_released = fields.Monetary(compute='_compute_certificate_totals')
    retention_outstanding = fields.Monetary(compute='_compute_certificate_totals')
    advance_received = fields.Monetary(compute='_compute_certificate_totals')
    advance_recovered = fields.Monetary(compute='_compute_certificate_totals')
    advance_outstanding = fields.Monetary(compute='_compute_certificate_totals')

    # --- what the header's buttons will refuse ----------------------------
    certified_count = fields.Integer(compute='_compute_standing',
                                     string="Certificates certified")
    in_flight_count = fields.Integer(compute='_compute_standing',
                                     string="Certificates in approval")
    close_blockers = fields.Html(
        compute='_compute_close_blockers', string="Standing in the way",
        help="What closing or reopening this contract will refuse, and what "
             "it would leave behind.")

    # --- revenue position -------------------------------------------------
    revenue_recognised = fields.Monetary(compute='_compute_revenue_position')
    revenue_earned = fields.Monetary(compute='_compute_revenue_position',
                                     help="Completion % x contract value.")
    revenue_to_recognise = fields.Monetary(compute='_compute_revenue_position')
    contract_position = fields.Monetary(
        compute='_compute_revenue_position',
        help="Revenue recognised less value certified. Positive is a contract "
             "asset (work done but not yet billed); negative is a contract "
             "liability (billed ahead of the work).")

    # ------------------------------------------------------------------
    # computes
    # ------------------------------------------------------------------
    @api.depends('project_id')
    def _compute_analytic_account_id(self):
        for contract in self:
            if not contract.analytic_account_id:
                contract.analytic_account_id = contract.project_id.account_id

    @api.depends('analytic_account_id')
    def _compute_actual_cost(self):
        lines = self.env['account.analytic.line']
        for contract in self:
            if not contract.analytic_account_id:
                contract.actual_cost = 0.0
                continue
            amounts = lines.search([
                ('account_id', '=', contract.analytic_account_id.id),
            ]).mapped('amount')
            # analytic costs are negative; completion cares about the magnitude
            contract.actual_cost = -sum(a for a in amounts if a < 0)

    @api.depends('poc_method', 'manual_progress', 'actual_cost', 'estimated_cost')
    def _compute_progress_percent(self):
        for contract in self:
            if contract.poc_method == 'milestone':
                progress = contract.manual_progress
            elif float_is_zero(contract.estimated_cost, precision_digits=2):
                progress = 0.0
            else:
                progress = contract.actual_cost / contract.estimated_cost * 100.0
            # completion can never run past 100%: that is what let the earlier
            # system recognise more revenue than the contract was worth
            contract.progress_percent = max(0.0, min(progress, 100.0))

    @api.depends('certificate_ids.state', 'certificate_ids.gross_amount',
                 'certificate_ids.retention_amount', 'certificate_ids.advance_recovery',
                 'advance_ids.state', 'advance_ids.amount',
                 'retention_release_ids.state', 'retention_release_ids.amount')
    def _compute_certificate_totals(self):
        for contract in self:
            posted = contract.certificate_ids.filtered(lambda c: c.state == 'posted')
            contract.certified_to_date = sum(posted.mapped('gross_amount'))
            contract.retention_held = sum(posted.mapped('retention_amount'))
            contract.advance_recovered = sum(posted.mapped('advance_recovery'))
            contract.retention_released = sum(
                contract.retention_release_ids
                .filtered(lambda r: r.state == 'posted').mapped('amount'))
            contract.retention_outstanding = (
                contract.retention_held - contract.retention_released)
            contract.advance_received = sum(
                contract.advance_ids.filtered(lambda a: a.state == 'posted').mapped('amount'))
            contract.advance_outstanding = (
                contract.advance_received - contract.advance_recovered)

    @api.depends('recognition_ids.state', 'recognition_ids.amount',
                 'progress_percent', 'contract_value', 'certified_to_date')
    def _compute_revenue_position(self):
        for contract in self:
            contract.revenue_recognised = sum(
                contract.recognition_ids
                .filtered(lambda r: r.state == 'posted').mapped('amount'))
            contract.revenue_earned = (
                contract.contract_value * contract.progress_percent / 100.0)
            contract.revenue_to_recognise = (
                contract.revenue_earned - contract.revenue_recognised)
            contract.contract_position = (
                contract.revenue_recognised - contract.certified_to_date)

    # ------------------------------------------------------------------
    # constraints
    # ------------------------------------------------------------------
    @api.constrains('retention_percent', 'advance_percent', 'recovery_percent',
                    'manual_progress')
    def _check_percentages(self):
        for contract in self:
            for field_name, label in (('retention_percent', _("Retention %")),
                                      ('advance_percent', _("Advance %")),
                                      ('recovery_percent', _("Advance Recovery %")),
                                      ('manual_progress', _("Manual Progress %"))):
                value = contract[field_name]
                if value < 0.0 or value > 100.0:
                    raise ValidationError(
                        _("%(label)s must be between 0 and 100 (got %(value)s).",
                          label=label, value=value))

    @api.constrains('contract_value')
    def _check_contract_value(self):
        for contract in self:
            if float_compare(contract.contract_value, 0.0, precision_digits=2) <= 0:
                raise ValidationError(_("The contract value must be positive."))

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    def _effective_recovery_percent(self):
        self.ensure_one()
        return self.recovery_percent or self.advance_percent

    def _account(self, field_name, label):
        """Return a configured account, or explain precisely which one is missing."""
        self.ensure_one()
        account = self.company_id[field_name]
        if not account:
            raise UserError(_(
                "No %(label)s account is configured for %(company)s.\n\n"
                "Set it in Accounting ‣ Configuration ‣ Settings ‣ Contracting.",
                label=label, company=self.company_id.display_name))
        return account

    def write(self, vals):
        """The terms of an open contract are the agreement, not a draft.

        A revision of the quotation after the contract is open is a change to
        the contract, and goes through whatever path the company approves for
        that. It does not reach back and rewrite what was signed.
        """
        if 'terms' in vals:
            agreed = self.filtered(lambda c: c.state in ('open', 'closed'))
            if agreed:
                raise UserError(_(
                    "%s is already agreed, so its terms cannot be changed "
                    "here. A change to an agreed contract needs its own "
                    "approved route.", ", ".join(agreed.mapped('name'))))
        return super().write(vals)

    def action_open(self):
        for contract in self:
            contract._check_boq_totals_the_contract()
            if not contract.name or contract.name in UNNUMBERED:
                contract.name = self.env['ir.sequence'].next_by_code(
                    'construction.contract') or _("New")
        self.write({'state': 'open'})

    def action_close(self):
        for contract in self:
            blockers = contract._close_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s cannot be closed yet:\n\n%(blockers)s",
                    name=contract.name,
                    blockers="\n".join("- %s" % b for b in blockers)))
            warnings = contract._close_warnings()
            if warnings:
                contract.message_post(body=_(
                    "<p>Closed with money still open:</p><ul>%s</ul>",
                    "".join("<li>%s</li>" % w for w in warnings)))
        self.write({'state': 'closed'})

    def action_draft(self):
        """Back to draft, where the schedule of values is editable again.

        Measured on a live contract: one with a posted certificate against
        it went to draft on a button press, and straight to closed on the
        next. Neither method had a guard of any kind, and the schedule is
        edited in place on this form - behind a certificate that has raised
        a customer invoice.
        """
        for contract in self:
            blockers = contract._draft_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s cannot go back to draft:\n\n%(blockers)s",
                    name=contract.name,
                    blockers="\n".join("- %s" % b for b in blockers)))
            contract.message_post(body=_(
                "Returned to draft from %(state)s. The schedule of values "
                "is editable again.", state=contract.state))
        self.write({'state': 'draft'})

    # ------------------------------------------------------------------
    # what the buttons will refuse, read by the form and by the refusals
    # ------------------------------------------------------------------
    @api.depends('certificate_ids.state')
    def _compute_standing(self):
        for contract in self:
            contract.certified_count = len(contract.certificate_ids.filtered(
                lambda c: c.state == 'posted'))
            contract.in_flight_count = len(contract.certificate_ids.filtered(
                lambda c: c.state not in ('posted', 'cancel')))

    @api.depends('state', 'certificate_ids.state', 'retention_outstanding',
                 'advance_outstanding')
    def _compute_close_blockers(self):
        for contract in self:
            parts = []
            for heading, items in (
                    (_("Closing is refused:"), contract._close_blockers()),
                    (_("Reopening is refused:"), contract._draft_blockers()),
                    (_("Closing would leave this behind:"),
                     contract._close_warnings())):
                if items:
                    parts.append("<p>%s</p><ul>%s</ul>" % (
                        heading, "".join("<li>%s</li>" % i for i in items)))
            contract.close_blockers = "".join(parts) or False

    def _close_blockers(self):
        """A certificate still in approval must not be stranded by a close."""
        self.ensure_one()
        if self.state != 'open':
            return []
        in_flight = self.certificate_ids.filtered(
            lambda c: c.state not in ('posted', 'cancel'))
        if not in_flight:
            return []
        return [_(
            "%(count)s certificate(s) are still awaiting approval: "
            "%(names)s. Post or cancel them first - closing would leave a "
            "measure waiting for an approval nobody is looking for.",
            count=len(in_flight),
            names=", ".join(in_flight.mapped('name')))]

    def _close_warnings(self):
        """Money that outlives the work: said, not refused."""
        self.ensure_one()
        if self.state != 'open':
            return []
        warnings = []
        if self.retention_outstanding:
            warnings.append(_(
                "%(amount)s of retention is still held by the customer.",
                amount=self._money(self.retention_outstanding)))
        if self.advance_outstanding:
            warnings.append(_(
                "%(amount)s of the advance is still unrecovered.",
                amount=self._money(self.advance_outstanding)))
        return warnings

    def _draft_blockers(self):
        self.ensure_one()
        if self.state == 'draft':
            return []
        certified = self.certificate_ids.filtered(lambda c: c.state == 'posted')
        if not certified:
            return []
        return [_(
            "%(count)s certificate(s) have been certified to the customer "
            "(%(names)s), and invoiced. Draft would make the schedule of "
            "values editable again, behind money already billed.",
            count=len(certified),
            names=", ".join(certified.mapped('name')))]

    def _money(self, amount):
        self.ensure_one()
        return formatLang(self.env, amount, currency_obj=self.currency_id)


    @api.depends('boq_line_ids.amount')
    def _compute_boq_total(self):
        for contract in self:
            contract.boq_total = sum(contract.boq_line_ids.mapped('amount'))

    def _check_boq_totals_the_contract(self):
        """The schedule of values must add up to the lump sum, at approval.

        Checked when the contract is opened, not on every keystroke: a draft
        being typed is legitimately incomplete, and refusing to save it would
        make the schedule impossible to enter.

        A tolerance of one rounding unit per line is allowed, because that is
        the most that rounding each line can leave behind - a 100,000 contract
        split three ways is 99,999.999, and no entry error is involved.
        """
        for contract in self:
            if not contract.boq_line_ids:
                continue
            rounding = contract.currency_id.rounding or 0.001
            tolerance = rounding * len(contract.boq_line_ids)
            # read the lines rather than the stored total, which may not have
            # been recomputed yet, and compare the way money is compared:
            # abs(diff) > tolerance is true for 0.001 > 0.001 in binary floats
            total = sum(contract.boq_line_ids.mapped('amount'))
            if float_compare(abs(total - contract.contract_value), tolerance,
                             precision_rounding=rounding) > 0:
                raise UserError(_(
                    "The bill of quantities of %(name)s totals %(boq)s against "
                    "a contract value of %(value)s. On a lump sum contract the "
                    "schedule of values must equal the contract.",
                    name=contract.name, boq=total,
                    value=contract.contract_value))
