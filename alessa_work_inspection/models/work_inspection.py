from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare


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
        if not self.name or self.name == _("New"):
            self.name = self.env['ir.sequence'].next_by_code(
                'construction.work.inspection') or _("New")
        self.write({'state': state, 'inspector_uid': self.env.uid,
                    'inspection_on': fields.Datetime.now()})

    def action_pass(self):
        for rec in self:
            rec._record_finding('passed')
        return True

    def action_fail(self):
        for rec in self:
            if not (rec.finding or '').strip():
                raise UserError(_(
                    "A rejection says what was wrong: %s has no finding.",
                    rec.name))
            rec._record_finding('failed')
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
                'alessa_work_inspection.group_inspection_waiver'):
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
