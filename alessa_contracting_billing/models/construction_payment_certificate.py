from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero, float_round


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
            others = cert.contract_id.certificate_ids.filtered(
                lambda c: c.state == 'posted' and c.id != cert._origin.id)
            cert.previous_amount = sum(others.mapped('gross_amount'))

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
    @api.constrains('cumulative_amount', 'contract_id')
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
            if float_compare(cert.gross_amount, 0.0, precision_digits=3) < 0:
                raise ValidationError(_(
                    "This period's value is negative. The cumulative value "
                    "cannot be lower than what was already certified."))

    # ------------------------------------------------------------------
    # workflow
    # ------------------------------------------------------------------
    def action_submit(self):
        for cert in self:
            if cert.state != 'draft':
                raise UserError(_("Only a draft certificate can be submitted."))
            if not cert.name or cert.name == _("New"):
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
            move = cert._create_move()
            move.action_post()
            cert.write({'state': 'posted', 'move_id': move.id})

    def action_cancel(self):
        for cert in self:
            if cert.move_id and cert.move_id.state == 'posted':
                cert.move_id.button_draft()
                cert.move_id.button_cancel()
            cert.state = 'cancel'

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
        lines = [(0, 0, {
            # the whole certified value, to contract liability - never revenue
            'name': _("%s - certified value", self.name),
            'account_id': liability_account.id,
            'display_type': 'product',
            'quantity': 1.0,
            'price_unit': self.gross_amount,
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
                'price_unit': -self.retention_amount,
                'tax_ids': [(5, 0, 0)],
            }))
        if not float_is_zero(self.advance_recovery, precision_digits=3):
            # debiting the advance closes the liability instead of leaving it open
            lines.append((0, 0, {
                'name': _("%s - advance recovered", self.name),
                'account_id': advance_account.id,
                'display_type': 'product',
                'quantity': 1.0,
                'price_unit': -self.advance_recovery,
                'tax_ids': [(5, 0, 0)],
            }))

        return self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner_id.id,
            'journal_id': journal.id,
            'invoice_date': self.date,
            'date': self.date,
            'ref': _("Payment certificate %(name)s - %(project)s",
                     name=self.name, project=contract.project_id.display_name),
            'company_id': company.id,
            'invoice_line_ids': lines,
        })
