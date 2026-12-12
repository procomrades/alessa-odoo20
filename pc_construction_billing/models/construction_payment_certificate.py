from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero, float_round

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionPaymentCertificate(models.Model):
    """An interim payment certificate (شهادة دفع مرحلية).

    Posting deliberately does **not** credit revenue. The gross certified value
    is credited to the contract liability account; revenue reaches the P&L only
    through construction.revenue.recognition. That separation is what makes it
    impossible to recognise revenue twice.
    """
    _name = 'construction.payment.certificate'
    _description = "Interim Payment Certificate"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    contract_id = fields.Many2one('construction.contract', required=True,
                                  ondelete='restrict', tracking=True)
    project_id = fields.Many2one(related='contract_id.project_id', store=True)
    partner_id = fields.Many2one(related='contract_id.partner_id', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    period_start = fields.Date()
    period_end = fields.Date()

    state = fields.Selection(
        [('draft', "Draft"), ('submitted', "Submitted"),
         ('approved', "Approved"), ('posted', "Posted"), ('cancel', "Cancelled")],
        default='draft', tracking=True)

    is_correction = fields.Boolean(
        string="Correction", copy=False, tracking=True,
        help="A certificate that corrects an over-measure on an earlier one. "
             "It may reduce the cumulative figure, and it is billed as a "
             "credit note. The certificate it corrects is left untouched.")
    corrected_certificate_id = fields.Many2one(
        'construction.payment.certificate', string="Corrects",
        copy=False, domain="[('contract_id', '=', contract_id), "
                           "('state', '=', 'posted'), ('id', '!=', id)]",
        help="The posted certificate whose measure was wrong.")
    correction_reason = fields.Text(copy=False)

    # --- amounts ---------------------------------------------------------
    line_ids = fields.One2many('construction.payment.certificate.line',
                               'certificate_id', string="Measured Items")
    cumulative_amount = fields.Monetary(
        string="Cumulative Value", tracking=True,
        compute='_compute_cumulative_amount', store=True, readonly=False,
        help="Total value of work executed from the start of the contract to "
             "the end of this period. Measured from the bill of quantities "
             "where the contract has one; typed where it has not.")
    previous_amount = fields.Monetary(compute='_compute_previous_amount', store=True,
                                      string="Previously Certified")
    gross_amount = fields.Monetary(compute='_compute_amounts', store=True,
                                   string="This Period", tracking=True)
    retention_amount = fields.Monetary(compute='_compute_amounts', store=True, tracking=True)
    advance_recovery = fields.Monetary(compute='_compute_amounts', store=True, tracking=True)
    net_payable = fields.Monetary(compute='_compute_amounts', store=True, tracking=True)

    move_id = fields.Many2one('account.move', string="Customer Invoice",
                              readonly=True, copy=False)
    submitted_uid = fields.Many2one('res.users', string="Submitted by", readonly=True, copy=False)
    approved_uid = fields.Many2one('res.users', string="Approved by", readonly=True, copy=False)

    # ------------------------------------------------------------------
    # computes
    # ------------------------------------------------------------------
    @api.depends('line_ids.cumulative_amount', 'state')
    def _compute_cumulative_amount(self):
        """Measured, not typed, once the contract carries a bill of quantities.

        A certificate with no measured lines keeps whatever figure was entered,
        so contracts certified before the schedule of values existed are left
        exactly as they were posted.
        """
        for cert in self:
            if cert.state in ('posted', 'cancel'):
                continue
            if cert.line_ids:
                cert.cumulative_amount = sum(
                    cert.line_ids.mapped('cumulative_amount'))

    @api.depends('contract_id', 'date', 'state')
    def _compute_previous_amount(self):
        for cert in self:
            if cert.state in ('posted', 'cancel'):
                # a posted certificate is a historical document: its figures
                # must not move when later certificates are raised
                continue
            cert.previous_amount = sum(
                cert._earlier_posted().mapped('gross_amount'))

    @api.depends('cumulative_amount', 'previous_amount', 'state',
                 'contract_id.retention_percent', 'contract_id.recovery_percent',
                 'contract_id.advance_percent', 'contract_id.advance_received')
    def _compute_amounts(self):
        """Value the certificate.

        Two things this must not do, both learned the hard way:

        * recompute a certificate that is already posted - its amounts are
          history, and the journal entry behind them cannot be edited;
        * depend on ``contract.advance_outstanding``, which itself depends on
          the advance recovered on certificates. That is a cycle, and it made
          posted certificates silently re-value themselves to zero.
        """
        for cert in self:
            if cert.state in ('posted', 'cancel'):
                continue
            contract = cert.contract_id
            rounding = cert.currency_id.rounding or 0.001
            gross = cert.cumulative_amount - cert.previous_amount
            cert.gross_amount = float_round(gross, precision_rounding=rounding)

            retention = cert.gross_amount * (contract.retention_percent or 0.0) / 100.0
            cert.retention_amount = float_round(retention, precision_rounding=rounding)

            recovery_rate = contract._effective_recovery_percent() if contract else 0.0
            recovery = cert.gross_amount * recovery_rate / 100.0
            # never recover more of the advance than is still outstanding, worked
            # out from the *other* posted certificates so there is no cycle
            others_recovered = sum(contract.certificate_ids.filtered(
                lambda c: c.state == 'posted' and c.id != cert._origin.id
            ).mapped('advance_recovery'))
            outstanding = (contract.advance_received or 0.0) - others_recovered
            recovery = min(recovery, max(outstanding, 0.0))
            cert.advance_recovery = float_round(recovery, precision_rounding=rounding)

            cert.net_payable = (cert.gross_amount - cert.retention_amount
                                - cert.advance_recovery)

    # ------------------------------------------------------------------
    # constraints
    # ------------------------------------------------------------------
    @api.constrains('cumulative_amount', 'contract_id', 'is_correction')
    def _check_cumulative_within_contract(self):
        for cert in self:
            contract = cert.contract_id
            if not contract:
                continue
            if float_compare(cert.cumulative_amount, contract.contract_value,
                             precision_digits=3) > 0:
                raise ValidationError(_(
                    "Cumulative certified value (%(cum)s) exceeds the contract "
                    "value (%(val)s) on %(contract)s.",
                    cum=cert.cumulative_amount, val=contract.contract_value,
                    contract=contract.display_name))
            if cert.is_correction:
                # a correction exists to give value back: a negative period is
                # the whole point of it
                continue
            if float_compare(cert.gross_amount, 0.0, precision_digits=3) < 0:
                raise ValidationError(_(
                    "This period's value is negative. An ordinary certificate "
                    "cannot reduce what was certified: raise a correction, "
                    "which credits the difference and leaves the posted "
                    "certificate untouched."))

    # ------------------------------------------------------------------
    # workflow
    # ------------------------------------------------------------------
    def action_submit(self):
        for cert in self:
            if cert.state != 'draft':
                raise UserError(_("Only a draft certificate can be submitted."))
            if not cert.name or cert.name in UNNUMBERED:
                cert.name = self.env['ir.sequence'].next_by_code(
                    'construction.payment.certificate') or _("New")
            cert.write({'state': 'submitted', 'submitted_uid': self.env.uid})

    def action_approve(self):
        for cert in self:
            if cert.state != 'submitted':
                raise UserError(_("Only a submitted certificate can be approved."))
            # segregation of duties: the operational finding that mattered most
            # in the earlier system was one person walking their own request
            # through every approval level.
            if cert.submitted_uid == self.env.user and not self.env.su:
                raise UserError(_(
                    "%(user)s submitted this certificate and cannot also approve "
                    "it. Approval must come from someone else.",
                    user=self.env.user.display_name))
            cert.write({'state': 'approved', 'approved_uid': self.env.uid})

    def action_post(self):
        for cert in self:
            if cert.state != 'approved':
                raise UserError(_("Only an approved certificate can be posted."))
            # Flush first. Invalidating a stored computed field that is
            # still dirty in cache throws the computed value away and reads
            # the stale row back: a correction worth -10,000 posted as an
            # invoice of 70,000 that way, because its own figures were
            # discarded before they reached the database.
            cert.flush_recordset()
            # take the contract before reading its history, so a certificate
            # posted at the same moment cannot certify the same increment
            cert._lock_contract()
            # anything another transaction committed is only visible after the
            # cache is dropped, and the figures have to be worked out again
            # against that history rather than the one we started from
            cert.invalidate_recordset()
            cert.modified(['contract_id', 'date', 'state'])
            cert._check_still_certifies_something()
            move = cert._create_move()
            move.action_post()
            cert.write({'state': 'posted', 'move_id': move.id})

    def _check_still_certifies_something(self):
        """Re-check the increment under the lock, not before taking it.

        What was true when the surveyor opened the certificate need not be
        true when it posts: another certificate may have claimed the same work
        in between.
        """
        self.ensure_one()
        if self.is_correction:
            return
        if self.currency_id.compare_amounts(self.gross_amount, 0.0) <= 0:
            raise UserError(_(
                "%(name)s now certifies %(gross)s: the work it measures has "
                "been certified by another certificate since it was prepared. "
                "Re-measure it, or raise a correction.",
                name=self.name, gross=self.gross_amount))

    def _sort_key(self):
        """The order certificates stand in: by date, then by number.

        Interim certificates are a sequence, and a sequence needs a defined
        order. Date alone is not enough - two certificates can share a date -
        so the identity breaks the tie, which is also the order they were
        raised in.
        """
        self.ensure_one()
        return (self.date or fields.Date.today(), self._origin.id or 0)

    def _earlier_posted(self):
        """Posted certificates that come before this one.

        Not simply every posted certificate on the contract: one raised for an
        earlier period after a later period was already certified must not
        count the later one as its own history. Reading them all was how a
        January certificate was refused for going backwards against March.
        """
        self.ensure_one()
        key = self._sort_key()
        return self.contract_id.certificate_ids.filtered(
            lambda c: c.state == 'posted' and c._origin.id != self._origin.id
            and c._sort_key() < key)

    def _later_posted(self):
        self.ensure_one()
        key = self._sort_key()
        return self.contract_id.certificate_ids.filtered(
            lambda c: c.state == 'posted' and c._origin.id != self._origin.id
            and c._sort_key() > key)

    def action_cancel(self):
        """Cancel, unless a later certificate was built on this one.

        A later certificate measures cumulatively, so it carries this one's
        figures inside its own. Cancelling underneath it leaves the contract
        claiming work that no invoice covers - measured here as 80,000
        certified against 30,000 billed. The later certificates come off
        first, or the over-measure is corrected rather than cancelled.
        """
        for cert in self:
            later = cert._later_posted()
            if cert.state == 'posted' and later:
                raise UserError(_(
                    "%(name)s cannot be cancelled: %(later)s %(verb)s posted "
                    "after it and %(pronoun)s measure includes it. Cancel "
                    "%(those)s first, or raise a correction certificate "
                    "instead.",
                    name=cert.name,
                    later=", ".join(later.mapped('name')),
                    verb=_("was") if len(later) == 1 else _("were"),
                    pronoun=_("its") if len(later) == 1 else _("their"),
                    those=_("it") if len(later) == 1 else _("them")))
            if cert.move_id and cert.move_id.state == 'posted':
                cert.move_id.button_draft()
                cert.move_id.button_cancel()
            cert.state = 'cancel'

    @api.constrains('is_correction', 'corrected_certificate_id', 'correction_reason')
    def _check_correction(self):
        for cert in self:
            if not cert.is_correction:
                continue
            if not cert.corrected_certificate_id:
                raise ValidationError(_(
                    "A correction must say which certificate it corrects."))
            if not (cert.correction_reason or '').strip():
                raise ValidationError(_(
                    "A correction must record why the earlier measure was wrong."))
            if cert.corrected_certificate_id.contract_id != cert.contract_id:
                raise ValidationError(_(
                    "%s belongs to another contract.",
                    cert.corrected_certificate_id.name))

    def action_draft(self):
        for cert in self:
            if cert.state == 'posted':
                raise UserError(_(
                    "A posted certificate cannot be reset to draft; cancel it "
                    "instead, so its journal entry is reversed rather than left "
                    "behind."))
            cert.state = 'draft'

    # ------------------------------------------------------------------
    # accounting
    # ------------------------------------------------------------------
    def action_view_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
            'view_mode': 'form',
        }

    def _lock_contract(self):
        """Hold the contract while this certificate is posted.

        Two certificates posted at the same moment each read the other as not
        yet posted, so each takes the same increment and the contract is
        certified twice for one piece of work. The row lock makes the second
        wait, and it then recomputes against a history that includes the first.
        """
        self.ensure_one()
        self.env.cr.execute(
            "SELECT id FROM construction_contract WHERE id = %s FOR UPDATE",
            [self.contract_id.id])

    def _create_move(self):
        """A customer invoice, so the certificate sits where finance looks.

        Billing still never touches revenue: the certified value is credited to
        the *contract liability* account. Retention and advance recovery go on
        as negative lines, so the invoice totals the net payable while the
        customer's receivable carries only what is due now.

            Dr  Receivable           net payable   (payment term line)
            Dr  Retention receivable withheld
            Dr  Customer advances    recovered
                Cr  Contract liability   certified value

        Retention must not be on an account of receivable type: Odoo allows
        only the payment-term line to be receivable on a sale document. The
        chart classifies 110303 as another current asset for that reason.
        """
        self.ensure_one()
        contract = self.contract_id
        company = self.company_id
        journal = self.env['account.journal'].search(
            [('type', '=', 'sale'), ('company_id', '=', company.id)], limit=1)
        if not journal:
            raise UserError(_("No sales journal found for %s.", company.display_name))

        receivable = self.partner_id.with_company(company).property_account_receivable_id
        if not receivable:
            raise UserError(_("No receivable account is set on %s.",
                              self.partner_id.display_name))
        retention_account = contract._account(
            'contract_retention_receivable_account_id', _("Retention Receivable"))
        advance_account = contract._account(
            'contract_advance_liability_account_id', _("Customer Advances"))
        liability_account = contract._account(
            'contract_liability_account_id', _("Contract Liability"))
        for account, label in ((retention_account, _("Retention Receivable")),
                               (advance_account, _("Customer Advances"))):
            if account.account_type == 'asset_receivable':
                raise UserError(_(
                    "%(label)s (%(code)s) is of receivable type. Odoo allows "
                    "only the payment-term line to be receivable on a customer "
                    "invoice, so this account must be another current asset.",
                    label=label, code=account.code))

        analytic = ({str(contract.analytic_account_id.id): 100.0}
                    if contract.analytic_account_id else False)
        # A credit note already means "given back", so its amounts are
        # positive: putting the negative figures on it as well would make the
        # document's total negative, which Odoo refuses outright.
        sign = -1.0 if self.gross_amount < 0 else 1.0
        lines = [(0, 0, {
            # the whole certified value, to contract liability - never revenue
            'name': _("%s - certified value", self.name),
            'account_id': liability_account.id,
            'display_type': 'product',
            'quantity': 1.0,
            'price_unit': sign * self.gross_amount,
            'tax_ids': [(5, 0, 0)],
            'analytic_distribution': analytic,
        })]
        if not float_is_zero(self.retention_amount, precision_digits=3):
            # an asset: the customer still owes this, it is NOT less revenue
            lines.append((0, 0, {
                'name': _("%s - retention withheld", self.name),
                'account_id': retention_account.id,
                'display_type': 'product',
                'quantity': 1.0,
                'price_unit': -sign * self.retention_amount,
                'tax_ids': [(5, 0, 0)],
            }))
        if not float_is_zero(self.advance_recovery, precision_digits=3):
            # debiting the advance closes the liability instead of leaving it open
            lines.append((0, 0, {
                'name': _("%s - advance recovered", self.name),
                'account_id': advance_account.id,
                'display_type': 'product',
                'quantity': 1.0,
                'price_unit': -sign * self.advance_recovery,
                'tax_ids': [(5, 0, 0)],
            }))

        return self.env['account.move'].create({
            # a correction gives value back, so it is a credit note
            'move_type': 'out_refund' if self.gross_amount < 0 else 'out_invoice',
            'partner_id': self.partner_id.id,
            'journal_id': journal.id,
            'invoice_date': self.date,
            'date': self.date,
            'ref': _("Payment certificate %(name)s - %(project)s",
                     name=self.name, project=contract.project_id.display_name),
            'company_id': company.id,
            'invoice_line_ids': lines,
        })
