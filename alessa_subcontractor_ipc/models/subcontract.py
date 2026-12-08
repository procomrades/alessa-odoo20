from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_round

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
        self.write({'state': 'closed'})

    def action_draft(self):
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
        CertLine = self.env['construction.subcontract.certificate.line']
        for line in self:
            posted = CertLine.search([
                ('boq_line_id', '=', line._origin.id),
                ('certificate_id.state', '=', 'posted'),
            ])
            qty = max(posted.mapped('cumulative_qty') or [0.0])
            line.certified_qty = qty
            line.certified_amount = qty * line.rate
            line.remaining_qty = line.quantity - qty

    @api.constrains('quantity', 'rate')
    def _check_values(self):
        for line in self:
            if float_compare(line.quantity, 0.0, precision_digits=3) < 0:
                raise ValidationError(_("A bill of quantities line cannot be negative."))
