from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionCustomerAdvance(models.Model):
    """An advance received from the customer, held as a liability until it is
    recovered through payment certificates."""
    _name = 'construction.customer.advance'
    _description = "Customer Advance"
    _inherit = ['mail.thread']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    contract_id = fields.Many2one('construction.contract', required=True,
                                  ondelete='restrict', tracking=True)
    partner_id = fields.Many2one(related='contract_id.partner_id', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    amount = fields.Monetary(required=True, tracking=True)
    journal_id = fields.Many2one(
        'account.journal', string="Received In", required=True,
        domain="[('type', 'in', ('bank', 'cash')), ('company_id', '=', company_id)]")
    state = fields.Selection([('draft', "Draft"), ('posted', "Posted"),
                              ('cancel', "Cancelled")], default='draft', tracking=True)
    move_id = fields.Many2one('account.move', readonly=True, copy=False)

    @api.constrains('amount')
    def _check_amount(self):
        for adv in self:
            if float_compare(adv.amount, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_("An advance must be a positive amount."))

    def action_post(self):
        for adv in self:
            if adv.state != 'draft':
                raise UserError(_("Only a draft advance can be posted."))
            if not adv.name or adv.name in UNNUMBERED:
                adv.name = self.env['ir.sequence'].next_by_code(
                    'construction.customer.advance') or _("New")
            move = adv._create_move()
            move.action_post()
            adv.write({'state': 'posted', 'move_id': move.id})

    def action_cancel(self):
        for adv in self:
            if adv.move_id and adv.move_id.state == 'posted':
                adv.move_id.button_draft()
                adv.move_id.button_cancel()
            adv.state = 'cancel'

    def _create_move(self):
        self.ensure_one()
        contract = self.contract_id
        bank_account = self.journal_id.default_account_id
        if not bank_account:
            raise UserError(_("No default account on journal %s.",
                              self.journal_id.display_name))
        advance_account = contract._account(
            'contract_advance_liability_account_id', _("Customer Advances"))
        label = _("%(name)s - advance received", name=self.name)
        return self.env['account.move'].create({
            'move_type': 'entry',
            'journal_id': self.journal_id.id,
            'date': self.date,
            'ref': label,
            'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {'name': label, 'account_id': bank_account.id,
                        'debit': self.amount, 'credit': 0.0,
                        'partner_id': self.partner_id.id}),
                (0, 0, {'name': label, 'account_id': advance_account.id,
                        'debit': 0.0, 'credit': self.amount,
                        'partner_id': self.partner_id.id}),
            ],
        })


class ConstructionRetentionRelease(models.Model):
    """Collection of retention previously withheld by the customer."""
    _name = 'construction.retention.release'
    _description = "Retention Release"
    _inherit = ['mail.thread']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    contract_id = fields.Many2one('construction.contract', required=True,
                                  ondelete='restrict', tracking=True)
    partner_id = fields.Many2one(related='contract_id.partner_id', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    amount = fields.Monetary(required=True, tracking=True)
    retention_outstanding = fields.Monetary(
        related='contract_id.retention_outstanding', string="Still Held")
    journal_id = fields.Many2one(
        'account.journal', string="Received In", required=True,
        domain="[('type', 'in', ('bank', 'cash')), ('company_id', '=', company_id)]")
    state = fields.Selection([('draft', "Draft"), ('posted', "Posted"),
                              ('cancel', "Cancelled")], default='draft', tracking=True)
    move_id = fields.Many2one('account.move', readonly=True, copy=False)

    @api.constrains('amount')
    def _check_amount(self):
        for rel in self:
            if float_compare(rel.amount, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_("A retention release must be positive."))

    def action_post(self):
        for rel in self:
            if rel.state != 'draft':
                raise UserError(_("Only a draft retention release can be posted."))
            # the cap the earlier system did not have: the same retention was
            # collected twice there, driving the balance negative.
            outstanding = rel.contract_id.retention_outstanding
            if float_compare(rel.amount, outstanding, precision_digits=3) > 0:
                raise UserError(_(
                    "Cannot release %(amt)s: only %(out)s of retention is still "
                    "held on %(contract)s.",
                    amt=rel.amount, out=outstanding,
                    contract=rel.contract_id.display_name))
            if not rel.name or rel.name in UNNUMBERED:
                rel.name = self.env['ir.sequence'].next_by_code(
                    'construction.retention.release') or _("New")
            move = rel._create_move()
            move.action_post()
            rel.write({'state': 'posted', 'move_id': move.id})

    def action_cancel(self):
        for rel in self:
            if rel.move_id and rel.move_id.state == 'posted':
                rel.move_id.button_draft()
                rel.move_id.button_cancel()
            rel.state = 'cancel'

    def _create_move(self):
        self.ensure_one()
        contract = self.contract_id
        bank_account = self.journal_id.default_account_id
        if not bank_account:
            raise UserError(_("No default account on journal %s.",
                              self.journal_id.display_name))
        retention_account = contract._account(
            'contract_retention_receivable_account_id', _("Retention Receivable"))
        label = _("%(name)s - retention released", name=self.name)
        return self.env['account.move'].create({
            'move_type': 'entry',
            'journal_id': self.journal_id.id,
            'date': self.date,
            'ref': label,
            'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {'name': label, 'account_id': bank_account.id,
                        'debit': self.amount, 'credit': 0.0,
                        'partner_id': self.partner_id.id}),
                (0, 0, {'name': label, 'account_id': retention_account.id,
                        'debit': 0.0, 'credit': self.amount,
                        'partner_id': self.partner_id.id}),
            ],
        })
