from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_is_zero, float_round

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionRevenueRecognition(models.Model):
    """Period-end percentage-of-completion entry (IFRS 15).

    This is the only place revenue is credited. The amount is always
    ``completion % x contract value`` less what has already been recognised, so
    the revenue balance can never drift above the contract value and can never
    be inflated by billing.
    """
    _name = 'construction.revenue.recognition'
    _description = "Revenue Recognition"
    _inherit = ['mail.thread']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"), tracking=True)
    contract_id = fields.Many2one('construction.contract', required=True,
                                  ondelete='restrict', tracking=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    state = fields.Selection([('draft', "Draft"), ('posted', "Posted"),
                              ('cancel', "Cancelled")], default='draft', tracking=True)

    progress_percent = fields.Float(string="Completion %", readonly=True)
    revenue_earned = fields.Monetary(readonly=True,
                                     help="Completion % x contract value.")
    previously_recognised = fields.Monetary(readonly=True)
    amount = fields.Monetary(string="Recognised This Period", tracking=True,
                             help="Revenue earned to date less revenue already recognised.")
    move_id = fields.Many2one('account.move', string="Journal Entry",
                              readonly=True, copy=False)

    def action_compute(self):
        """Refresh the figures from the contract's current completion."""
        for rec in self:
            contract = rec.contract_id
            rounding = rec.currency_id.rounding or 0.001
            earned = contract.contract_value * contract.progress_percent / 100.0
            already = sum(contract.recognition_ids.filtered(
                lambda r: r.state == 'posted' and r.id != rec._origin.id
            ).mapped('amount'))
            rec.progress_percent = contract.progress_percent
            rec.revenue_earned = float_round(earned, precision_rounding=rounding)
            rec.previously_recognised = float_round(already, precision_rounding=rounding)
            rec.amount = float_round(earned - already, precision_rounding=rounding)
        return True

    def action_post(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only a draft recognition entry can be posted."))
            rec.action_compute()
            if float_is_zero(rec.amount, precision_digits=3):
                raise UserError(_(
                    "There is nothing to recognise: revenue already recognised "
                    "equals revenue earned at %(pct).2f%% completion.",
                    pct=rec.progress_percent))
            contract = rec.contract_id
            if float_compare(rec.previously_recognised + rec.amount,
                             contract.contract_value, precision_digits=3) > 0:
                raise UserError(_(
                    "Recognising %(amt)s would take total revenue above the "
                    "contract value of %(val)s.",
                    amt=rec.amount, val=contract.contract_value))
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.revenue.recognition') or _("New")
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
        contract = self.contract_id
        company = self.company_id
        journal = self.env['account.journal'].search(
            [('type', '=', 'general'), ('company_id', '=', company.id)], limit=1)
        if not journal:
            raise UserError(_("No miscellaneous journal found for %s.",
                              company.display_name))

        asset_account = contract._account('contract_asset_account_id',
                                          _("Contract Asset"))
        revenue_account = contract._account('contract_revenue_account_id',
                                            _("Contract Revenue"))
        analytic = ({str(contract.analytic_account_id.id): 100.0}
                    if contract.analytic_account_id else False)
        label = _("%(name)s - revenue at %(pct).2f%% completion",
                  name=self.name, pct=self.progress_percent)
        amount = self.amount
        debit_asset = amount > 0

        return self.env['account.move'].create({
            'move_type': 'entry',
            'journal_id': journal.id,
            'date': self.date,
            'ref': label,
            'company_id': company.id,
            'line_ids': [
                (0, 0, {
                    'name': label,
                    'account_id': asset_account.id,
                    'debit': amount if debit_asset else 0.0,
                    'credit': 0.0 if debit_asset else -amount,
                }),
                (0, 0, {
                    'name': label,
                    'account_id': revenue_account.id,
                    'debit': 0.0 if debit_asset else -amount,
                    'credit': amount if debit_asset else 0.0,
                    'analytic_distribution': analytic,
                }),
            ],
        })
