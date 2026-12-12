from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionWorkInspection(models.Model):
    """One inspection of one quantity of one item of work.

    The unit of inspection is a quantity, not an item. A villa pours thirty
    columns against a single bill of quantities line; two of them failing is
    not a reason to refuse payment for the twenty-eight that passed. So the
    inspection carries the quantity it covers, and a rejection blocks that
    quantity and no more.

    Nothing here says a quantity is good: it records that somebody inspected
    it and what they found. Re-inspection is a new record that follows the
    one it replaces, so the first finding is still on file.
    """
    _name = 'construction.work.inspection'
    _description = "Work Inspection"
    _inherit = ['mail.thread']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"))
    contract_id = fields.Many2one('construction.contract', required=True,
                                  index=True, ondelete='cascade',
                                  tracking=True)
    project_id = fields.Many2one(related='contract_id.project_id', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    boq_line_id = fields.Many2one(
        'construction.contract.boq', string="Item of Work", required=True,
        index=True, ondelete='restrict', tracking=True,
        domain="[('contract_id', '=', contract_id)]")
    task_id = fields.Many2one('project.task', string="Work",
                              domain="[('project_id', '=', project_id)]",
                              help="The work on site this inspection covers.")
    uom_id = fields.Many2one(related='boq_line_id.uom_id')
    quantity = fields.Float(
        string="Quantity Inspected", required=True, digits='Product Unit',
        tracking=True,
        help="How much of the item this inspection covers. A finding applies "
             "to this quantity, not to the whole item.")
    batch_reference = fields.Char(
        string="Batch or Lot",
        help="The pour, delivery or batch the quantity belongs to.")
    document_reference = fields.Char(
        string="Document",
        help="The inspection request, test report or consultant's letter "
             "this finding came on.")
    date = fields.Date(required=True, default=fields.Date.context_today,
                       tracking=True)
    is_mandatory = fields.Boolean(
        string="Mandatory", default=True, tracking=True,
        help="A mandatory inspection blocks its quantity until it passes. An "
             "optional one records a finding without holding payment.")
    state = fields.Selection(
        [('pending', "Awaiting inspection"),
         ('passed', "Passed"),
         ('failed', "Rejected"),
         ('waived', "Waived by approval")],
        default='pending', required=True, tracking=True)

    inspector_uid = fields.Many2one('res.users', string="Inspected by",
                                    readonly=True, copy=False)
    inspection_on = fields.Datetime(readonly=True, copy=False)
    finding = fields.Text(help="What the inspector found.")

    # a re-inspection follows the finding it answers, and does not erase it
    previous_inspection_id = fields.Many2one(
        'construction.work.inspection', string="Re-inspection of",
        readonly=True, copy=False, ondelete='restrict')
    next_inspection_ids = fields.One2many(
        'construction.work.inspection', 'previous_inspection_id',
        string="Re-inspected by")
    is_superseded = fields.Boolean(
        compute='_compute_is_superseded', store=True,
        help="A finding answered by a later inspection no longer holds the "
             "quantity: the later one does.")

    waiver_reason = fields.Text(string="Reason for the waiver")
    waiver_uid = fields.Many2one('res.users', string="Waived by",
                                 readonly=True, copy=False)

    @api.depends('next_inspection_ids.state')
    def _compute_is_superseded(self):
        for rec in self:
            rec.is_superseded = bool(rec.next_inspection_ids.filtered(
                lambda r: r.state in ('passed', 'failed', 'waived')))

    @api.constrains('quantity')
    def _check_quantity_is_positive(self):
        for rec in self:
            if float_compare(rec.quantity, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_(
                    "An inspection covers a quantity, so %(name)s needs one "
                    "greater than zero.", name=rec.name))

    @api.constrains('quantity', 'boq_line_id')
    def _check_within_the_item(self):
        for rec in self:
            boq = rec.boq_line_id
            if float_compare(rec.quantity, boq.quantity,
                             precision_digits=3) > 0:
                raise ValidationError(_(
                    "%(item)s carries %(contract)s in the contract, so an "
                    "inspection cannot cover %(qty)s of it.",
                    item=boq.name, contract=boq.quantity, qty=rec.quantity))

    @api.constrains('quantity', 'boq_line_id', 'previous_inspection_id')
    def _check_the_item_is_not_covered_twice(self):
        """One quantity is inspected once, not once per inspection raised.

        Two inspections of 28 against an item of 30 was measured: the same
        work covered twice, so a quantity accepted once could be presented
        again. A re-inspection does not add, because it answers an earlier
        finding rather than covering new work.
        """
        for rec in self:
            boq = rec.boq_line_id
            siblings = self.search([
                ('boq_line_id', '=', boq.id),
                ('previous_inspection_id', '=', False),
                ('id', '!=', rec.id),
            ])
            covered = sum(siblings.mapped('quantity'))
            if rec.previous_inspection_id:
                continue
            if float_compare(covered + rec.quantity, boq.quantity,
                             precision_digits=3) > 0:
                raise ValidationError(_(
                    "%(item)s carries %(contract)s and %(covered)s is already "
                    "under inspection, so %(qty)s more would cover the same "
                    "work twice. Re-inspect the existing record instead of "
                    "raising another.",
                    item=boq.name, contract=boq.quantity,
                    covered=covered, qty=rec.quantity))

    @api.constrains('quantity', 'previous_inspection_id')
    def _check_a_reinspection_keeps_its_scope(self):
        """A re-inspection answers the quantity that failed, and no more.

        Widening one from 2 to 30 released a hold on 28 units nobody looked
        at, which was measured. The second look is at the same work.
        """
        for rec in self.filtered('previous_inspection_id'):
            original = rec.previous_inspection_id.quantity
            if float_compare(rec.quantity, original, precision_digits=3) > 0:
                raise ValidationError(_(
                    "%(name)s re-inspects %(orig)s, so it cannot cover "
                    "%(qty)s. Work that was never inspected is not released "
                    "by looking again at work that was: raise its own "
                    "inspection.",
                    name=rec.previous_inspection_id.name,
                    orig=original, qty=rec.quantity))

    # ------------------------------------------------------------------
    # the findings
    # ------------------------------------------------------------------
    def _record_finding(self, state):
        self.ensure_one()
        if self.state != 'pending':
            raise UserError(_(
                "%(name)s was already recorded as %(state)s. A finding is not "
                "edited: raise a re-inspection.",
                name=self.name, state=self.state))
        if not self.name or self.name in UNNUMBERED:
            self.name = self.env['ir.sequence'].next_by_code(
                'construction.work.inspection') or _("New")
        self.write({'state': state, 'inspector_uid': self.env.uid,
                    'inspection_on': fields.Datetime.now()})

    def action_pass(self):
        for rec in self:
            rec._record_finding('passed')
        return True

    already_certified_qty = fields.Float(
        compute='_compute_already_certified', digits='Product Unit',
        string="Already certified",
        help="How much of this item is already on a posted certificate. Work "
             "rejected after it was paid for is a claim to settle, not an "
             "edit to make.")

    @api.depends('boq_line_id', 'state')
    def _compute_already_certified(self):
        for rec in self:
            posted = self.env['construction.payment.certificate.line'].search([
                ('boq_line_id', '=', rec.boq_line_id.id),
                ('certificate_id.state', '=', 'posted'),
            ])
            latest = posted.sorted(
                key=lambda l: l.certificate_id._sort_key())[-1:]
            rec.already_certified_qty = latest.cumulative_qty if latest else 0.0

    def _raise_the_alarm_on_certified_work(self):
        """A rejection of work already paid for is escalated, never hidden.

        The posted certificate is not touched: it is a document that was
        issued, and correcting it is a correction certificate somebody
        decides to raise. What happens here is that the people who have to
        decide are told, on the contract, with the figures.
        """
        for rec in self:
            certified = rec.already_certified_qty
            if float_compare(certified, 0.0, precision_digits=3) <= 0:
                continue
            body = _(
                "<p><b>Rejected work has already been certified.</b></p>"
                "<p>%(ref)s rejects %(qty)s of %(item)s, and %(certified)s of "
                "that item is on a posted certificate. The posted certificate "
                "is unchanged and will not be edited.</p>"
                "<p>Finding: %(finding)s</p>"
                "<p>This needs a decision: raise a correction certificate to "
                "reduce the measure, recover it against the next one, or "
                "waive the rejection with a reason.</p>",
                ref=rec.name, qty=rec.quantity, item=rec.boq_line_id.name,
                certified=certified, finding=rec.finding or '')
            # see above: the system logs, the inspector does not edit
            rec.contract_id.sudo().message_post(body=body)
            rec.message_post(body=body)
            rec.contract_id.sudo().activity_schedule(
                'mail.mail_activity_data_todo',
                summary=_("Rejected work already certified: %s", rec.name),
                note=body,
                user_id=rec.contract_id.create_uid.id)

    def action_fail(self):
        for rec in self:
            if not (rec.finding or '').strip():
                raise UserError(_(
                    "A rejection says what was wrong: %s has no finding.",
                    rec.name))
            rec._record_finding('failed')
        self._raise_the_alarm_on_certified_work()
        return True

    def action_reinspect(self):
        """A second look at the same quantity, which answers the first."""
        self.ensure_one()
        if self.state == 'pending':
            raise UserError(_(
                "%s has not been inspected yet, so there is nothing to "
                "re-inspect.", self.name))
        again = self.copy({
            'name': _("New"),
            'state': 'pending',
            'date': fields.Date.context_today(self),
            'previous_inspection_id': self.id,
            'inspector_uid': False,
            'inspection_on': False,
            'finding': False,
            'waiver_reason': False,
        })
        self.message_post(body=_(
            "Re-inspection %s raised for the same quantity.", again.name))
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': again.id,
            'view_mode': 'form',
        }

    def action_waive(self):
        """Let a rejected quantity through, on a named person's authority.

        A waiver is a decision somebody makes and owns, so it needs the right
        to make it and a reason on the record. Without both it is a rejection
        that quietly stopped counting.
        """
        self.ensure_one()
        if not self.env.user.has_group(
                'pc_construction_inspection.group_inspection_waiver'):
            raise UserError(_(
                "Letting rejected work through needs the inspection waiver "
                "right. Inspecting and waiving are not the same permission."))
        if self.state != 'failed':
            raise UserError(_(
                "Only a rejected inspection is waived. %(name)s is %(state)s.",
                name=self.name, state=self.state))
        if not (self.waiver_reason or '').strip():
            raise UserError(_(
                "A waiver says why the rejected work is accepted anyway."))
        self.write({'state': 'waived', 'waiver_uid': self.env.uid})
        self.message_post(body=_(
            "Rejection waived by %(user)s: %(reason)s",
            user=self.env.user.display_name, reason=self.waiver_reason))
        return True

    # ------------------------------------------------------------------
    # what this holds back
    # ------------------------------------------------------------------
    @api.model
    def _blocked_quantity(self, boq_line):
        """How much of this item may not be certified yet, and why.

        Only the quantity under a standing finding is held: a rejection that
        a later inspection answered is history, a passed inspection holds
        nothing, and a waiver releases what it waived. An optional inspection
        never holds anything.
        """
        held = self.search([
            ('boq_line_id', '=', boq_line.id),
            ('is_mandatory', '=', True),
            ('is_superseded', '=', False),
            ('state', 'in', ('pending', 'failed')),
        ])
        return sum(held.mapped('quantity')), held
