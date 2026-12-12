from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero, float_round

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")

# stage -> (group needed, field recording the approver, next state)
APPROVALS = {
    'qs': ('pc_construction_subcontract.group_subcontract_qs', 'qs_uid', 'pm'),
    'pm': ('pc_construction_subcontract.group_subcontract_pm', 'pm_uid', 'finance'),
    'finance': ('pc_construction_subcontract.group_subcontract_finance',
                'finance_uid', 'approved'),
}


class ConstructionSubcontractCertificate(models.Model):
    """A monthly interim payment certificate for a subcontractor.

    Valued on cumulative quantities: each certificate pays the difference
    against everything already certified, which is how a measured subcontract
    is actually run.
    """
    _name = 'construction.subcontract.certificate'
    _description = "Subcontractor Payment Certificate"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       readonly=True, tracking=True)
    subcontract_id = fields.Many2one('construction.subcontract', required=True,
                                     ondelete='restrict', tracking=True)
    partner_id = fields.Many2one(related='subcontract_id.partner_id', store=True)
    project_id = fields.Many2one(related='subcontract_id.project_id', store=True)
    company_id = fields.Many2one(related='subcontract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    period_start = fields.Date()
    period_end = fields.Date()

    state = fields.Selection([
        ('draft', "Draft"),
        ('qs', "Quantity Surveyor"),
        ('pm', "Project Manager"),
        ('finance', "Finance"),
        ('approved', "Approved"),
        ('posted', "Certified"),
        ('cancel', "Cancelled"),
    ], default='draft', tracking=True, copy=False)

    line_ids = fields.One2many('construction.subcontract.certificate.line',
                               'certificate_id', copy=True)

    # amounts are frozen once the certificate is posted: it is the document the
    # subcontractor was paid against
    cumulative_work = fields.Monetary(compute='_compute_amounts', store=True,
                                      string="Cumulative Work")
    previous_work = fields.Monetary(compute='_compute_amounts', store=True,
                                    string="Previously Certified")
    work_amount = fields.Monetary(compute='_compute_amounts', store=True,
                                  string="Work This Period", tracking=True)
    materials_on_site = fields.Monetary(tracking=True,
                                        help="Materials delivered to site but not "
                                             "yet built in. An asset until consumed.")
    materials_off_site = fields.Monetary(
        tracking=True, help="Materials held off site. Recorded for information; "
                            "not valued in this certificate.")
    gross_amount = fields.Monetary(compute='_compute_amounts', store=True, tracking=True)
    retention_amount = fields.Monetary(compute='_compute_amounts', store=True,
                                       tracking=True)
    advance_recovery = fields.Monetary(compute='_compute_amounts', store=True,
                                       tracking=True)
    net_payable = fields.Monetary(compute='_compute_amounts', store=True, tracking=True)

    # The subcontract's own position, read through to the document that
    # moves it. The rule that refuses this certificate compares the
    # cumulative value against the subcontract value, and the subcontract
    # value was the one figure the screen never showed: a certificate was
    # measured, submitted, and refused by a number the person measuring
    # could not see. Related, not recomputed - the subcontract already
    # knows all of this, and a second copy is a second answer.
    subcontract_value = fields.Monetary(
        related='subcontract_id.contract_value', string="قيمة عقد الباطن")
    subcontract_certified = fields.Monetary(
        related='subcontract_id.certified_to_date',
        string="المعتمد حتى اليوم")
    subcontract_balance = fields.Monetary(
        related='subcontract_id.balance_to_complete',
        string="المتبقي للإكمال")
    advance_outstanding = fields.Monetary(
        related='subcontract_id.advance_outstanding',
        string="الدفعة المقدمة القائمة",
        help="ما لم يُستردّ من الدفعة المقدمة. الاسترداد في هذه الشهادة "
             "محسوبٌ منه ومحدودٌ به.")
    retention_outstanding = fields.Monetary(
        related='subcontract_id.retention_outstanding',
        string="المحتبس القائم")

    qs_uid = fields.Many2one('res.users', string="Quantity Surveyor", readonly=True,
                             copy=False, tracking=True)
    pm_uid = fields.Many2one('res.users', string="Project Manager", readonly=True,
                             copy=False, tracking=True)
    finance_uid = fields.Many2one('res.users', string="Finance", readonly=True,
                                  copy=False, tracking=True)
    prepared_uid = fields.Many2one('res.users', string="Prepared by", copy=False,
                                   default=lambda s: s.env.user, readonly=True)
    move_id = fields.Many2one('account.move', string="Vendor Bill", readonly=True,
                              copy=False)
    rejection_reason = fields.Text(copy=False)

    # ------------------------------------------------------------------
    @api.depends('line_ids.period_amount', 'line_ids.cumulative_qty',
                 'line_ids.rate', 'materials_on_site',
                 'state', 'subcontract_id.retention_percent',
                 'subcontract_id.recovery_percent', 'subcontract_id.advance_percent',
                 'subcontract_id.advance_paid')
    def _compute_amounts(self):
        for cert in self:
            if cert.state in ('posted', 'cancel'):
                # frozen: a certified document does not re-value itself
                continue
            sub = cert.subcontract_id
            rounding = cert.currency_id.rounding or 0.001

            # Value the period line by line: each line already knows what was
            # certified against its own BoQ item before. Subtracting a
            # contract-level previous total instead would go negative whenever a
            # certificate measures only some of the items, which is normal -
            # a month of plaster need not restate last month's blockwork.
            cert.work_amount = float_round(
                sum(cert.line_ids.mapped('period_amount')),
                precision_rounding=rounding)
            previous = sum(sub.certificate_ids.filtered(
                lambda c: c.state == 'posted' and c.id != cert._origin.id
            ).mapped('work_amount'))
            cert.previous_work = float_round(previous, precision_rounding=rounding)
            cert.cumulative_work = float_round(previous + cert.work_amount,
                                               precision_rounding=rounding)
            cert.gross_amount = float_round(cert.work_amount + cert.materials_on_site,
                                            precision_rounding=rounding)
            cert.retention_amount = float_round(
                cert.gross_amount * (sub.retention_percent or 0.0) / 100.0,
                precision_rounding=rounding)

            rate = sub._effective_recovery_percent() if sub else 0.0
            recovery = cert.gross_amount * rate / 100.0
            # cap against the advance still outstanding, worked out from the
            # other posted certificates so the compute does not depend on itself
            others = sum(sub.certificate_ids.filtered(
                lambda c: c.state == 'posted' and c.id != cert._origin.id
            ).mapped('advance_recovery'))
            outstanding = (sub.advance_paid or 0.0) - others
            recovery = min(recovery, max(outstanding, 0.0))
            cert.advance_recovery = float_round(recovery, precision_rounding=rounding)
            cert.net_payable = (cert.gross_amount - cert.retention_amount
                                - cert.advance_recovery)

    @api.constrains('line_ids', 'subcontract_id')
    def _check_within_boq(self):
        for cert in self:
            if float_compare(cert.cumulative_work,
                             cert.subcontract_id.contract_value,
                             precision_digits=3) > 0:
                raise ValidationError(_(
                    "Cumulative certified value (%(cum)s) exceeds the subcontract "
                    "value (%(val)s).", cum=cert.cumulative_work,
                    val=cert.subcontract_id.contract_value))

    @api.constrains('work_amount', 'materials_on_site')
    def _check_not_negative(self):
        for cert in self:
            if float_compare(cert.work_amount, 0.0, precision_digits=3) < 0:
                raise ValidationError(_(
                    "This period's work is negative: cumulative quantities cannot "
                    "fall below what was already certified."))
            if float_compare(cert.materials_on_site, 0.0, precision_digits=3) < 0:
                raise ValidationError(_("Materials on site cannot be negative."))

    # ------------------------------------------------------------------
    # approval
    # ------------------------------------------------------------------
    def action_load_boq(self):
        """Fill the measurement sheet with every bill of quantities item."""
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_("Only a draft certificate can be re-loaded."))
        present = self.line_ids.mapped('boq_line_id')
        missing = self.subcontract_id.boq_line_ids - present
        self.line_ids = [
            (0, 0, {'boq_line_id': boq.id, 'sequence': boq.sequence,
                    'cumulative_qty': boq.certified_qty})
            for boq in missing
        ]
        return True

    def action_submit(self):
        for cert in self:
            if cert.state != 'draft':
                raise UserError(_("Only a draft certificate can be submitted."))
            if not cert.line_ids:
                raise UserError(_("Measure at least one bill of quantities item."))
            # Load BoQ creates a line per item with nothing measured, so the
            # check above passes on a certificate worth nothing. Value is what
            # makes it a certificate: work measured this period, or material
            # delivered to site and not yet built in.
            if cert.currency_id.is_zero(cert.gross_amount):
                # the sequence is only drawn below, so the certificate has no
                # number yet to name here
                raise UserError(_(
                    "This certificate certifies nothing. Measure a quantity "
                    "for this period, or record material delivered to site."))
            if not cert.name or cert.name in UNNUMBERED:
                cert.name = self.env['ir.sequence'].next_by_code(
                    'construction.subcontract.certificate') or _("New")
            cert.state = 'qs'

    def _check_separation(self, stage):
        self.ensure_one()
        if self.env.su:
            return
        user = self.env.user
        if user == self.prepared_uid:
            raise UserError(_(
                "%(user)s prepared %(name)s and cannot also approve it.",
                user=user.display_name, name=self.name))
        held = {'qs': self.qs_uid, 'pm': self.pm_uid, 'finance': self.finance_uid}
        for level, approver in held.items():
            if level != stage and approver and approver == user:
                raise UserError(_(
                    "%(user)s already signed %(name)s as %(level)s. Each stage "
                    "must be a different person.",
                    user=user.display_name, name=self.name, level=level))

    def _approve(self, stage):
        group, field_name, next_state = APPROVALS[stage]
        for cert in self:
            if cert.state != stage:
                raise UserError(_("%(name)s is not awaiting %(stage)s approval.",
                                  name=cert.name, stage=stage))
            if not self.env.su and not self.env.user.has_group(group):
                raise UserError(_("You may not approve at the %s stage.", stage))
            cert._check_separation(stage)
            cert.write({field_name: self.env.uid, 'state': next_state})

    def action_approve_qs(self):
        self._approve('qs')

    def action_approve_pm(self):
        self._approve('pm')

    def action_approve_finance(self):
        self._approve('finance')

    def action_reject(self):
        for cert in self:
            if cert.state in ('draft', 'posted', 'cancel'):
                raise UserError(_("%s cannot be rejected now.", cert.name))
            if not cert.rejection_reason:
                raise UserError(_("Record why %s is being rejected.", cert.name))
            cert.state = 'draft'

    # ------------------------------------------------------------------
    # certification
    # ------------------------------------------------------------------
    def action_post(self):
        for cert in self:
            if cert.state != 'approved':
                raise UserError(_(
                    "Only a certificate approved by all three stages can be "
                    "certified."))
            if float_is_zero(cert.gross_amount, precision_digits=3):
                raise UserError(_("%s certifies nothing.", cert.name))
            move = cert._create_bill()
            move.action_post()
            cert.write({'state': 'posted', 'move_id': move.id})

    def action_cancel(self):
        for cert in self:
            if cert.move_id and cert.move_id.state == 'posted':
                cert.move_id.button_draft()
                cert.move_id.button_cancel()
            cert.state = 'cancel'

    def action_view_bill(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
            'view_mode': 'form',
        }

    def _create_bill(self):
        """A vendor bill, so the amount reaches payables and the ageing.

        Retention and advance recovery are negative lines, so the bill totals
        the net payable while the cost recognised is the gross.
        """
        self.ensure_one()
        sub = self.subcontract_id
        company = self.company_id
        journal = self.env['account.journal'].search(
            [('type', '=', 'purchase'), ('company_id', '=', company.id)], limit=1)
        if not journal:
            raise UserError(_("No purchase journal found for %s.",
                              company.display_name))

        cost = sub._account('subcontract_cost_account_id', _("Subcontracting Cost"))
        retention = sub._account('subcontract_retention_account_id',
                                 _("Retention Payable - Subcontractors"))
        advance = sub._account('subcontract_advance_account_id',
                               _("Advances to Subcontractors"))
        analytic = ({str(sub.analytic_account_id.id): 100.0}
                    if sub.analytic_account_id else False)

        lines = []
        if not float_is_zero(self.work_amount, precision_digits=3):
            lines.append((0, 0, {
                'name': _("%(name)s - work certified", name=self.name),
                'account_id': cost.id,
                'quantity': 1.0,
                'price_unit': self.work_amount,
                'analytic_distribution': analytic,
            }))
        if not float_is_zero(self.materials_on_site, precision_digits=3):
            materials = sub._account('subcontract_materials_account_id',
                                     _("Materials on Site"))
            lines.append((0, 0, {
                'name': _("%(name)s - materials on site", name=self.name),
                'account_id': materials.id,
                'quantity': 1.0,
                'price_unit': self.materials_on_site,
            }))
        if not float_is_zero(self.retention_amount, precision_digits=3):
            # a liability: still owed to the subcontractor, not a reduction in cost
            lines.append((0, 0, {
                'name': _("%(name)s - retention withheld", name=self.name),
                'account_id': retention.id,
                'quantity': 1.0,
                'price_unit': -self.retention_amount,
            }))
        if not float_is_zero(self.advance_recovery, precision_digits=3):
            # crediting the advance account extinguishes the advance
            lines.append((0, 0, {
                'name': _("%(name)s - advance recovered", name=self.name),
                'account_id': advance.id,
                'quantity': 1.0,
                'price_unit': -self.advance_recovery,
            }))

        return self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.partner_id.id,
            'journal_id': journal.id,
            'invoice_date': self.date,
            'date': self.date,
            'ref': _("%(name)s - %(title)s", name=self.name, title=sub.title),
            'company_id': company.id,
            'invoice_line_ids': lines,
        })


class ConstructionSubcontractCertificateLine(models.Model):
    _name = 'construction.subcontract.certificate.line'
    _description = "Subcontractor Certificate Line"
    _order = 'certificate_id, sequence, id'

    certificate_id = fields.Many2one('construction.subcontract.certificate',
                                     required=True, ondelete='cascade')
    company_id = fields.Many2one(related='certificate_id.company_id', store=True)
    currency_id = fields.Many2one(related='certificate_id.currency_id')
    state = fields.Selection(related='certificate_id.state', store=True)
    sequence = fields.Integer(default=10)
    boq_line_id = fields.Many2one('construction.subcontract.boq', required=True,
                                  string="BoQ Item", ondelete='restrict')
    name = fields.Char(related='boq_line_id.name', string="Description")
    uom_id = fields.Many2one(related='boq_line_id.uom_id')
    # frozen with the amounts, not read live off the bill of quantities: a
    # posted certificate showed the CURRENT rate beside the amount it had
    # frozen, so a rate edited from 10 to 20 left the document reading
    # "50 x 20 = 500" on its own face. The amounts were already safe; the
    # document was contradicting itself.
    contract_qty = fields.Float(compute='_compute_terms', store=True,
                                digits='Product Unit', string="Contract Qty")
    rate = fields.Monetary(compute='_compute_terms', store=True)
    previous_qty = fields.Float(compute='_compute_quantities', store=True,
                                digits='Product Unit', string="Previous Qty")
    cumulative_qty = fields.Float(digits='Product Unit', string="Cumulative Qty")
    period_qty = fields.Float(compute='_compute_quantities', store=True,
                              digits='Product Unit', string="This Period")
    cumulative_amount = fields.Monetary(compute='_compute_quantities', store=True)
    period_amount = fields.Monetary(compute='_compute_quantities', store=True)

    @api.depends('boq_line_id.rate', 'boq_line_id.quantity', 'state')
    def _compute_terms(self):
        for line in self:
            if line.state in ('posted', 'cancel'):
                # frozen: these are the terms the money was measured against
                continue
            line.rate = line.boq_line_id.rate
            line.contract_qty = line.boq_line_id.quantity

    @api.depends('cumulative_qty', 'rate', 'boq_line_id', 'state')
    def _compute_quantities(self):
        for line in self:
            if line.state in ('posted', 'cancel'):
                continue
            others = self.search([
                ('boq_line_id', '=', line.boq_line_id._origin.id),
                ('certificate_id.state', '=', 'posted'),
                ('id', '!=', line._origin.id),
            ])
            previous = max(others.mapped('cumulative_qty') or [0.0])
            line.previous_qty = previous
            line.period_qty = line.cumulative_qty - previous
            line.cumulative_amount = line.cumulative_qty * line.rate
            line.period_amount = line.period_qty * line.rate

    @api.constrains('cumulative_qty', 'boq_line_id')
    def _check_within_boq_line(self):
        for line in self:
            if float_compare(line.cumulative_qty, 0.0, precision_digits=3) < 0:
                raise ValidationError(_("A measured quantity cannot be negative."))
            if float_compare(line.cumulative_qty, line.contract_qty,
                             precision_digits=3) > 0:
                raise ValidationError(_(
                    "%(item)s: measured %(qty)s against a contract quantity of "
                    "%(max)s. Raise a variation before over-certifying.",
                    item=line.boq_line_id.name, qty=line.cumulative_qty,
                    max=line.contract_qty))
