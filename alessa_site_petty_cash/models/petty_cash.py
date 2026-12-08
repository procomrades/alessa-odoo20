from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionPettyCash(models.Model):
    """A petty cash custody (عهدة نثرية) held by one custodian for one site."""
    _name = 'construction.petty.cash'
    _description = "Petty Cash Custody"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    custodian_id = fields.Many2one('res.users', string="Custodian", required=True, tracking=True)
    project_id = fields.Many2one('project.project', string="Project / Site", tracking=True)
    analytic_account_id = fields.Many2one('account.analytic.account',
                                          compute='_compute_analytic', store=True, readonly=False)
    company_id = fields.Many2one('res.company', required=True, default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')

    float_limit = fields.Monetary(
        string="Float Limit", tracking=True,
        help="The ceiling for this custody. Funding is refused while it is zero: "
             "that control stopped an unlimited custody being funded in testing.")
    custody_account_id = fields.Many2one(
        'account.account', string="Petty Cash Account", required=True,
        domain="[('account_type', '=', 'asset_cash')]")
    bank_journal_id = fields.Many2one(
        'account.journal', string="Funded From", required=True,
        domain="[('type', 'in', ('bank', 'cash')), ('company_id', '=', company_id)]")

    topup_ids = fields.One2many('construction.petty.cash.topup', 'petty_cash_id')
    voucher_ids = fields.One2many('construction.petty.cash.voucher', 'petty_cash_id')

    funded_total = fields.Monetary(compute='_compute_balance')
    settled_total = fields.Monetary(compute='_compute_balance')
    returned_total = fields.Monetary(compute='_compute_balance')
    balance = fields.Monetary(compute='_compute_balance',
                              help="Cash still in the custodian's hands.")
    state = fields.Selection([('draft', "Draft"), ('open', "Open"), ('closed', "Closed")],
                             default='draft', tracking=True)

    @api.depends('project_id')
    def _compute_analytic(self):
        for rec in self:
            if not rec.analytic_account_id:
                rec.analytic_account_id = rec.project_id.account_id

    @api.depends('topup_ids.state', 'topup_ids.amount', 'topup_ids.is_return',
                 'voucher_ids.state', 'voucher_ids.amount')
    def _compute_balance(self):
        for rec in self:
            posted = rec.topup_ids.filtered(lambda t: t.state == 'posted')
            rec.funded_total = sum(posted.filtered(lambda t: not t.is_return).mapped('amount'))
            rec.returned_total = sum(posted.filtered('is_return').mapped('amount'))
            rec.settled_total = sum(
                rec.voucher_ids.filtered(lambda v: v.state == 'settled').mapped('amount'))
            rec.balance = rec.funded_total - rec.returned_total - rec.settled_total

    @api.constrains('float_limit')
    def _check_float_limit(self):
        for rec in self:
            if float_compare(rec.float_limit, 0.0, precision_digits=3) < 0:
                raise ValidationError(_("The float limit cannot be negative."))

    def action_open(self):
        for rec in self:
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.petty.cash') or _("New")
        self.write({'state': 'open'})

    def action_close(self):
        for rec in self:
            if not float_is_zero(rec.balance, precision_digits=3):
                raise UserError(_(
                    "%(name)s still holds %(bal)s. Return it to the bank before "
                    "closing the custody.", name=rec.name, bal=rec.balance))
            rec.state = 'closed'

    def action_return_balance(self):
        """Return the unspent balance to the bank, so the custody can close."""
        self.ensure_one()
        if float_is_zero(self.balance, precision_digits=3):
            raise UserError(_("There is nothing left to return."))
        return self.env['construction.petty.cash.topup'].create({
            'petty_cash_id': self.id,
            'amount': self.balance,
            'is_return': True,
        })


class ConstructionPettyCashTopup(models.Model):
    """Funding the custody, or returning its balance to the bank."""
    _name = 'construction.petty.cash.topup'
    _description = "Petty Cash Top-up"
    _inherit = ['mail.thread']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    petty_cash_id = fields.Many2one('construction.petty.cash', required=True,
                                    ondelete='cascade', tracking=True)
    company_id = fields.Many2one(related='petty_cash_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today)
    amount = fields.Monetary(required=True, tracking=True)
    is_return = fields.Boolean(string="Return to Bank",
                               help="Money handed back rather than advanced.")
    state = fields.Selection([('draft', "Draft"), ('posted', "Posted"),
                              ('cancel', "Cancelled")], default='draft', tracking=True)
    move_id = fields.Many2one('account.move', readonly=True, copy=False)

    @api.constrains('amount')
    def _check_amount(self):
        for rec in self:
            if float_compare(rec.amount, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_("The amount must be positive."))

    def action_post(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only a draft movement can be posted."))
            custody = rec.petty_cash_id
            if not rec.is_return:
                # refuse to fund a custody with no ceiling defined
                if float_is_zero(custody.float_limit, precision_digits=3):
                    raise UserError(_(
                        "No float limit is defined for %(name)s. Set one before "
                        "funding the custody.", name=custody.name))
                if float_compare(custody.balance + rec.amount,
                                 custody.float_limit, precision_digits=3) > 0:
                    raise UserError(_(
                        "Funding %(amt)s would take the custody to %(new)s, above "
                        "its float limit of %(lim)s.",
                        amt=rec.amount, new=custody.balance + rec.amount,
                        lim=custody.float_limit))
            elif float_compare(rec.amount, custody.balance, precision_digits=3) > 0:
                raise UserError(_(
                    "Cannot return %(amt)s: the custody only holds %(bal)s.",
                    amt=rec.amount, bal=custody.balance))
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.petty.cash.topup') or _("New")
            move = rec._create_move()
            move.action_post()
            rec.write({'state': 'posted', 'move_id': move.id})

    def action_cancel(self):
        for rec in self:
            if rec.move_id and rec.move_id.state == 'posted':
                rec.move_id.button_draft()
                rec.move_id.button_cancel()
            rec.state = 'cancel'

    def _create_move(self):
        self.ensure_one()
        custody = self.petty_cash_id
        bank_account = custody.bank_journal_id.default_account_id
        if not bank_account:
            raise UserError(_("No default account on journal %s.",
                              custody.bank_journal_id.display_name))
        label = _("%(name)s - %(kind)s", name=self.name,
                  kind=_("returned to bank") if self.is_return else _("custody funded"))
        debit, credit = ((bank_account, custody.custody_account_id) if self.is_return
                         else (custody.custody_account_id, bank_account))
        return self.env['account.move'].create({
            'move_type': 'entry',
            'journal_id': custody.bank_journal_id.id,
            'date': self.date,
            'ref': label,
            'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {'name': label, 'account_id': debit.id,
                        'debit': self.amount, 'credit': 0.0}),
                (0, 0, {'name': label, 'account_id': credit.id,
                        'debit': 0.0, 'credit': self.amount}),
            ],
        })


class ConstructionPettyCashVoucher(models.Model):
    """A petty cash expense voucher (سند مصروف نثرية) with its receipt."""
    _name = 'construction.petty.cash.voucher'
    _description = "Petty Cash Voucher"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    petty_cash_id = fields.Many2one('construction.petty.cash', required=True,
                                    ondelete='restrict', tracking=True)
    company_id = fields.Many2one(related='petty_cash_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    project_id = fields.Many2one(related='petty_cash_id.project_id', store=True)
    date = fields.Date(required=True, default=fields.Date.context_today)
    description = fields.Char(required=True)
    amount = fields.Monetary(required=True, tracking=True)
    expense_account_id = fields.Many2one(
        'account.account', string="Charged To", required=True,
        domain="[('account_type', 'in', ('expense', 'expense_direct_cost', 'asset_current'))]",
        help="Site spending is normally charged to work in progress.")
    receipt_ids = fields.Many2many('ir.attachment', string="Receipt")
    state = fields.Selection([('draft', "Draft"), ('settled', "Settled"),
                              ('cancel', "Cancelled")], default='draft', tracking=True)
    move_id = fields.Many2one('account.move', readonly=True, copy=False)

    @api.constrains('amount')
    def _check_amount(self):
        for rec in self:
            if float_compare(rec.amount, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_("The amount must be positive."))

    def action_settle(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only a draft voucher can be settled."))
            if float_compare(rec.amount, rec.petty_cash_id.balance,
                             precision_digits=3) > 0:
                raise UserError(_(
                    "Cannot settle %(amt)s: the custody only holds %(bal)s.",
                    amt=rec.amount, bal=rec.petty_cash_id.balance))
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.petty.cash.voucher') or _("New")
            move = rec._create_move()
            move.action_post()
            rec.write({'state': 'settled', 'move_id': move.id})

    def action_unsettle(self):
        """Reverse the entry rather than leave it posted.

        Resetting a confirmed document to draft while its journal entry stayed
        posted is what let the same expense be booked twice in testing.
        """
        for rec in self:
            if rec.state != 'settled':
                raise UserError(_("Only a settled voucher can be un-settled."))
            if rec.move_id and rec.move_id.state == 'posted':
                # cancel=True posts the reversal and reconciles it against the
                # original; posting it again raises "must be in draft"
                rec.move_id._reverse_moves(
                    [{'date': rec.date,
                      'ref': _("Reversal of %s", rec.move_id.name)}], cancel=True)
            rec.write({'state': 'draft', 'move_id': False})

    def action_cancel(self):
        for rec in self:
            if rec.state == 'settled':
                rec.action_unsettle()
            rec.state = 'cancel'

    def _create_move(self):
        self.ensure_one()
        custody = self.petty_cash_id
        analytic = ({str(custody.analytic_account_id.id): 100.0}
                    if custody.analytic_account_id else False)
        label = _("%(name)s - %(desc)s", name=self.name, desc=self.description)
        journal = self.env['account.journal'].search(
            [('type', '=', 'general'), ('company_id', '=', self.company_id.id)], limit=1)
        if not journal:
            raise UserError(_("No miscellaneous journal found."))
        return self.env['account.move'].create({
            'move_type': 'entry',
            'journal_id': journal.id,
            'date': self.date,
            'ref': label,
            'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {'name': label, 'account_id': self.expense_account_id.id,
                        'debit': self.amount, 'credit': 0.0,
                        'analytic_distribution': analytic}),
                (0, 0, {'name': label, 'account_id': custody.custody_account_id.id,
                        'debit': 0.0, 'credit': self.amount}),
            ],
        })
