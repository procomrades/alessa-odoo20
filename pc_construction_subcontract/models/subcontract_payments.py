from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionSubcontractAdvance(models.Model):
    """An advance paid to the subcontractor, recovered on later certificates."""
    _name = 'construction.subcontract.advance'
    _description = "Subcontractor Advance"
    _inherit = ['mail.thread']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       readonly=True, tracking=True)
    subcontract_id = fields.Many2one('construction.subcontract', required=True,
                                     ondelete='restrict', tracking=True)
    partner_id = fields.Many2one(related='subcontract_id.partner_id', store=True)
    company_id = fields.Many2one(related='subcontract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today)
    amount = fields.Monetary(required=True, tracking=True)
    journal_id = fields.Many2one(
        'account.journal', string="Paid From", required=True,
        domain="[('type', 'in', ('bank', 'cash')), ('company_id', '=', company_id)]")
    state = fields.Selection([('draft', "Draft"), ('posted', "Posted"),
                              ('cancel', "Cancelled")], default='draft', tracking=True)
    move_id = fields.Many2one('account.move', readonly=True, copy=False)

    @api.constrains('amount')
    def _check_amount(self):
        for rec in self:
            if float_compare(rec.amount, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_("An advance must be positive."))

    def action_post(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only a draft advance can be posted."))
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.subcontract.advance') or _("New")
            move = rec._create_move()
            move.action_post()
            rec.write({'state': 'posted', 'move_id': move.id})

    def action_cancel(self):
        for rec in self:
            recovered = rec.subcontract_id.advance_recovered
            if rec.state == 'posted' and float_compare(
                    recovered, 0.0, precision_digits=3) > 0:
                raise UserError(_(
                    "%(amount)s of advance has already been recovered on "
                    "certificates. Cancel those first.", amount=recovered))
            if rec.move_id and rec.move_id.state == 'posted':
                rec.move_id.button_draft()
                rec.move_id.button_cancel()
            rec.state = 'cancel'

    def _create_move(self):
        self.ensure_one()
        sub = self.subcontract_id
        bank = self.journal_id.default_account_id
        if not bank:
            raise UserError(_("No default account on journal %s.",
                              self.journal_id.display_name))
        advance = sub._account('subcontract_advance_account_id',
                               _("Advances to Subcontractors"))
        label = _("%(name)s - advance to subcontractor", name=self.name)
        return self.env['account.move'].create({
            'move_type': 'entry', 'journal_id': self.journal_id.id,
            'date': self.date, 'ref': label, 'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {'name': label, 'account_id': advance.id,
                        'debit': self.amount, 'credit': 0.0,
                        'partner_id': self.partner_id.id}),
                (0, 0, {'name': label, 'account_id': bank.id,
                        'debit': 0.0, 'credit': self.amount,
                        'partner_id': self.partner_id.id}),
            ],
        })


class ConstructionSubcontractRetention(models.Model):
    """Release of retention held from the subcontractor."""
    _name = 'construction.subcontract.retention'
    _description = "Subcontractor Retention Release"
    _inherit = ['mail.thread']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       readonly=True, tracking=True)
    subcontract_id = fields.Many2one('construction.subcontract', required=True,
                                     ondelete='restrict', tracking=True)
    partner_id = fields.Many2one(related='subcontract_id.partner_id', store=True)
    company_id = fields.Many2one(related='subcontract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today)
    amount = fields.Monetary(required=True, tracking=True)
    retention_outstanding = fields.Monetary(
        related='subcontract_id.retention_outstanding', string="Still Held")
    journal_id = fields.Many2one(
        'account.journal', string="Paid From", required=True,
        domain="[('type', 'in', ('bank', 'cash')), ('company_id', '=', company_id)]")
    state = fields.Selection([('draft', "Draft"), ('posted', "Posted"),
                              ('cancel', "Cancelled")], default='draft', tracking=True)
    move_id = fields.Many2one('account.move', readonly=True, copy=False)

    @api.constrains('amount')
    def _check_amount(self):
        for rec in self:
            if float_compare(rec.amount, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_("A retention release must be positive."))

    def action_post(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only a draft release can be posted."))
            outstanding = rec.subcontract_id.retention_outstanding
            if float_compare(rec.amount, outstanding, precision_digits=3) > 0:
                raise UserError(_(
                    "Cannot release %(amt)s: only %(out)s is still held on "
                    "%(sub)s.", amt=rec.amount, out=outstanding,
                    sub=rec.subcontract_id.name))
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.subcontract.retention') or _("New")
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
        sub = self.subcontract_id
        bank = self.journal_id.default_account_id
        if not bank:
            raise UserError(_("No default account on journal %s.",
                              self.journal_id.display_name))
        retention = sub._account('subcontract_retention_account_id',
                                 _("Retention Payable - Subcontractors"))
        label = _("%(name)s - retention released", name=self.name)
        return self.env['account.move'].create({
            'move_type': 'entry', 'journal_id': self.journal_id.id,
            'date': self.date, 'ref': label, 'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {'name': label, 'account_id': retention.id,
                        'debit': self.amount, 'credit': 0.0,
                        'partner_id': self.partner_id.id}),
                (0, 0, {'name': label, 'account_id': bank.id,
                        'debit': 0.0, 'credit': self.amount,
                        'partner_id': self.partner_id.id}),
            ],
        })
