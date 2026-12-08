from odoo import _, api, fields, models
from odoo.exceptions import UserError

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionHandover(models.Model):
    """Taking over the works: once provisionally, once finally.

    The governing rule of this design is that technical completion, handover
    and financial closure are three separate states and none is derived from
    another. This model carries the middle one, and carries it twice: the
    provisional handover starts the defects liability period, and the final
    handover ends it. Between them the snags are worked off.
    """
    _name = 'construction.handover'
    _description = "Handover"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'contract_id, date, id'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       tracking=True)
    contract_id = fields.Many2one('construction.contract', required=True,
                                  index=True, ondelete='cascade',
                                  tracking=True)
    project_id = fields.Many2one(related='contract_id.project_id', store=True)
    partner_id = fields.Many2one(related='contract_id.partner_id', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    handover_type = fields.Selection(
        [('provisional', "Provisional handover"),
         ('final', "Final handover")],
        required=True, default='provisional', tracking=True)
    date = fields.Date(required=True, default=fields.Date.context_today,
                       tracking=True)
    consultant_id = fields.Many2one(
        'res.partner', string="Consultant",
        help="Who inspected the works and signed the certificate.")
    reference = fields.Char(string="Certificate reference", tracking=True)
    scope = fields.Text(string="Works handed over")

    state = fields.Selection(
        [('draft', "Draft"),
         ('inspected', "Inspected"),
         ('accepted', "Accepted"),
         ('cancel', "Cancelled")],
        default='draft', required=True, tracking=True)
    accepted_uid = fields.Many2one('res.users', string="Accepted by",
                                   readonly=True, copy=False)
    accepted_on = fields.Datetime(readonly=True, copy=False)

    snag_ids = fields.One2many('construction.snag', 'handover_id',
                               string="Snag List")
    open_snag_count = fields.Integer(compute='_compute_snags', store=True)
    snag_count = fields.Integer(compute='_compute_snags', store=True)

    # the defects liability period runs from the provisional handover
    warranty_months = fields.Integer(
        string="Defects liability (months)", default=12, tracking=True,
        help="How long the company carries the defects after handover. A "
             "demo default: the real period comes from each contract.")
    warranty_end = fields.Date(compute='_compute_warranty_end', store=True,
                               string="Defects liability until")
    # deliberately NOT stored: it depends on today's date, and a stored value
    # would stay false for ever because no data change triggers the recompute
    # when a day simply passes
    is_warranty_elapsed = fields.Boolean(compute='_compute_warranty_elapsed')

    @api.depends('snag_ids.state')
    def _compute_snags(self):
        for rec in self:
            rec.snag_count = len(rec.snag_ids)
            rec.open_snag_count = len(rec.snag_ids.filtered(
                lambda s: s.state not in ('closed', 'waived')))

    @api.depends('date', 'warranty_months', 'handover_type', 'state')
    def _compute_warranty_end(self):
        for rec in self:
            if rec.handover_type == 'provisional' and rec.state == 'accepted' \
                    and rec.date and rec.warranty_months:
                rec.warranty_end = fields.Date.add(
                    rec.date, months=rec.warranty_months)
            else:
                rec.warranty_end = False

    @api.depends('warranty_end')
    def _compute_warranty_elapsed(self):
        today = fields.Date.context_today(self)
        for rec in self:
            rec.is_warranty_elapsed = bool(
                rec.warranty_end and rec.warranty_end <= today)

    # ------------------------------------------------------------------
    def action_inspect(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("Only a draft handover can be inspected."))
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.handover') or _("New")
            rec.state = 'inspected'

    def action_accept(self):
        """Accept the handover, which no open snag allows.

        A handover accepted with the snag list still open is how a defects
        period starts against work nobody agreed was finished.
        """
        for rec in self:
            if rec.state != 'inspected':
                raise UserError(_(
                    "%s has to be inspected before it is accepted.", rec.name))
            if rec.open_snag_count:
                raise UserError(_(
                    "%(name)s has %(count)s open snag(s). Close them, or "
                    "waive them with a reason, before the works are taken "
                    "over.", name=rec.name, count=rec.open_snag_count))
            if rec.handover_type == 'final':
                rec._check_final_handover_is_due()
            else:
                existing = self.search([
                    ('contract_id', '=', rec.contract_id.id),
                    ('handover_type', '=', 'provisional'),
                    ('state', '=', 'accepted'), ('id', '!=', rec.id)], limit=1)
                if existing:
                    raise UserError(_(
                        "%(other)s already took the works over provisionally. "
                        "The second handover is the final one.",
                        other=existing.name))
            rec.write({'state': 'accepted', 'accepted_uid': self.env.uid,
                       'accepted_on': fields.Datetime.now()})
            # a note on the contract is the system recording an event, not the
            # user editing the contract: a surveyor or site engineer has
            # read access only, and would otherwise be unable to finish a
            # step the system itself logs
            rec.contract_id.sudo().message_post(body=_(
                "<p>%(type)s accepted on %(date)s: %(name)s.</p>",
                type=dict(rec._fields['handover_type'].selection)[
                    rec.handover_type],
                date=rec.date, name=rec.name))

    def _check_final_handover_is_due(self):
        self.ensure_one()
        provisional = self.search([
            ('contract_id', '=', self.contract_id.id),
            ('handover_type', '=', 'provisional'),
            ('state', '=', 'accepted')], limit=1)
        if not provisional:
            raise UserError(_(
                "The works were never taken over provisionally, so there is "
                "no defects period to end. Raise the provisional handover "
                "first."))
        if not provisional.is_warranty_elapsed:
            raise UserError(_(
                "The defects liability period on %(name)s runs until "
                "%(until)s. A final handover before it ends releases the "
                "company from defects it still carries.",
                name=provisional.name, until=provisional.warranty_end))

    def action_cancel(self):
        for rec in self:
            if rec.state == 'accepted':
                raise UserError(_(
                    "%s was accepted by the client. It is a certificate that "
                    "was issued, not a draft.", rec.name))
            rec.state = 'cancel'


class ConstructionSnag(models.Model):
    """One defect on the snag list, and who has to put it right."""
    _name = 'construction.snag'
    _description = "Snag"
    _inherit = ['mail.thread']
    _order = 'handover_id, sequence, id'

    name = fields.Char(string="Defect", required=True, tracking=True)
    sequence = fields.Integer(default=10)
    handover_id = fields.Many2one('construction.handover', required=True,
                                  ondelete='cascade', index=True)
    project_id = fields.Many2one(related='handover_id.project_id', store=True)
    company_id = fields.Many2one(related='handover_id.company_id', store=True)
    location = fields.Char(help="Where on site the defect is.")
    raised_by = fields.Selection(
        [('consultant', "Consultant"), ('client', "Client"),
         ('internal', "Internal")], default='consultant', required=True)
    responsible_uid = fields.Many2one('res.users', string="Responsible",
                                      tracking=True)
    subcontract_id = fields.Many2one(
        'construction.subcontract', string="Subcontractor",
        help="Set when the defect belongs to a subcontractor's work, so the "
             "cost of putting it right is theirs to carry.")
    deadline = fields.Date(tracking=True)
    state = fields.Selection(
        [('open', "Open"), ('in_progress', "In progress"),
         ('closed', "Closed"), ('waived', "Waived")],
        default='open', required=True, tracking=True)
    closed_uid = fields.Many2one('res.users', string="Closed by",
                                 readonly=True, copy=False)
    closed_on = fields.Date(readonly=True, copy=False)
    waiver_reason = fields.Text()

    def action_start(self):
        self.filtered(lambda s: s.state == 'open').state = 'in_progress'

    def action_close(self):
        for snag in self:
            if snag.state in ('closed', 'waived'):
                raise UserError(_("%s is already settled.", snag.name))
            snag.write({'state': 'closed', 'closed_uid': self.env.uid,
                        'closed_on': fields.Date.context_today(self)})

    def action_waive(self):
        for snag in self:
            if not (snag.waiver_reason or '').strip():
                raise UserError(_(
                    "A snag let through says why: %s has no reason.",
                    snag.name))
            snag.write({'state': 'waived', 'closed_uid': self.env.uid,
                        'closed_on': fields.Date.context_today(self)})
