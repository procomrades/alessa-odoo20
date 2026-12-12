from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")

URGENCY = [
    ('normal', "Normal"),
    ('urgent', "Urgent"),
    ('critical', "Critical"),
]

STATES = [
    ('draft', "Draft"),
    ('engineer', "Engineer Approval"),
    ('manager', "Project Manager Approval"),
    ('procurement', "Procurement Approval"),
    ('approved', "Approved"),
    ('rejected', "Rejected"),
    ('cancel', "Cancelled"),
]

# Which group may act at each stage, and which field records who did.
APPROVAL_CHAIN = {
    'engineer': ('pc_construction_requisition.group_material_request_engineer',
                 'engineer_uid', 'manager'),
    'manager': ('pc_construction_requisition.group_material_request_manager',
                'manager_uid', 'procurement'),
    'procurement': ('pc_construction_requisition.group_material_request_procurement',
                    'procurement_uid', 'approved'),
}


class MaterialRequest(models.Model):
    _name = 'material.request'
    _description = "Material Request"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'priority desc, date_required, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       readonly=True, tracking=True)
    project_id = fields.Many2one('project.project', string="Project",
                                 required=True, tracking=True)
    analytic_account_id = fields.Many2one(
        'account.analytic.account', compute='_compute_analytic', store=True,
        readonly=False, help="Costs of what is ordered land here.")
    site_name = fields.Char(string="Site / Area", tracking=True,
                            help="Where on the project the materials are needed.")
    phase = fields.Char(string="Phase", tracking=True)
    location_dest_id = fields.Many2one(
        'stock.location', string="Deliver To",
        domain="[('usage', '=', 'internal')]",
        help="Goods ordered from this request are received here, so they arrive "
             "at the site that asked for them.")
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)

    requested_by_id = fields.Many2one('res.users', string="Requested by",
                                      required=True, tracking=True,
                                      default=lambda s: s.env.user)
    date_request = fields.Date(required=True, default=fields.Date.context_today,
                               tracking=True)
    date_required = fields.Date(string="Required By", required=True, tracking=True)
    urgency = fields.Selection(URGENCY, default='normal', required=True, tracking=True)
    priority = fields.Integer(compute='_compute_priority', store=True)
    notes = fields.Text()

    line_ids = fields.One2many('material.request.line', 'request_id', copy=True)
    state = fields.Selection(STATES, default='draft', tracking=True, copy=False)

    engineer_uid = fields.Many2one('res.users', string="Engineer", readonly=True,
                                   copy=False, tracking=True)
    manager_uid = fields.Many2one('res.users', string="Project Manager",
                                  readonly=True, copy=False, tracking=True)
    procurement_uid = fields.Many2one('res.users', string="Procurement",
                                      readonly=True, copy=False, tracking=True)
    rejection_reason = fields.Text(readonly=True, copy=False)

    purchase_order_ids = fields.Many2many(
        'purchase.order', compute='_compute_purchase_orders', compute_sudo=True,
        string="Purchase Orders")
    purchase_order_count = fields.Integer(compute='_compute_purchase_orders',
                                          compute_sudo=True)
    confirmed_order_count = fields.Integer(
        compute='_compute_purchase_orders', compute_sudo=True,
        string="أوامر شراء مؤكَّدة",
        help="الأوامر المؤكَّدة وحدها هي ما يمنع إلغاء الطلب. عدد الأوامر "
             "الكلي يضمّ طلبات عروض لم تُؤكَّد بعد ولا تمنع شيئاً.")

    qty_requested = fields.Float(compute='_compute_totals', compute_sudo=True,
                                 digits='Product Unit')
    qty_ordered = fields.Float(compute='_compute_totals', compute_sudo=True,
                               digits='Product Unit')
    qty_received = fields.Float(compute='_compute_totals', compute_sudo=True,
                                digits='Product Unit')
    fulfilment_status = fields.Selection([
        ('pending', "Not Ordered"),
        ('partial', "Partially Ordered"),
        ('ordered', "Fully Ordered"),
        ('receiving', "Partially Received"),
        ('received', "Fully Received"),
    ], compute='_compute_progress', store=True, compute_sudo=True, tracking=True)
    is_late = fields.Boolean(compute='_compute_is_late', search='_search_is_late',
                             string="Overdue")

    # ------------------------------------------------------------------
    @api.depends('project_id')
    def _compute_analytic(self):
        for req in self:
            if not req.analytic_account_id:
                req.analytic_account_id = req.project_id.account_id

    @api.depends('urgency')
    def _compute_priority(self):
        ranks = {'normal': 0, 'urgent': 1, 'critical': 2}
        for req in self:
            req.priority = ranks.get(req.urgency, 0)

    @api.depends('line_ids.purchase_line_ids.order_id.state')
    def _compute_purchase_orders(self):
        for req in self:
            orders = req.line_ids.mapped('purchase_line_ids.order_id').filtered(
                lambda o: o.state != 'cancel')
            req.purchase_order_ids = orders
            req.purchase_order_count = len(orders)
            # only a confirmed order refuses a cancel; the total count
            # includes quotations that refuse nothing, so showing the total
            # beside a rule that uses this one explained nothing
            req.confirmed_order_count = len(orders.filtered(
                lambda o: o.state in ('purchase', 'done')))

    @api.depends('line_ids.product_qty', 'line_ids.qty_ordered',
                 'line_ids.qty_received')
    def _compute_totals(self):
        for req in self:
            req.qty_requested = sum(req.line_ids.mapped('product_qty'))
            req.qty_ordered = sum(req.line_ids.mapped('qty_ordered'))
            req.qty_received = sum(req.line_ids.mapped('qty_received'))

    @api.depends('line_ids.product_qty', 'line_ids.qty_ordered',
                 'line_ids.qty_received')
    def _compute_progress(self):
        for req in self:
            requested = sum(req.line_ids.mapped('product_qty'))
            ordered = sum(req.line_ids.mapped('qty_ordered'))
            received = sum(req.line_ids.mapped('qty_received'))
            if float_is_zero(requested, precision_digits=3):
                req.fulfilment_status = 'pending'
            elif float_compare(received, requested, precision_digits=3) >= 0:
                req.fulfilment_status = 'received'
            elif not float_is_zero(received, precision_digits=3):
                req.fulfilment_status = 'receiving'
            elif float_compare(ordered, requested, precision_digits=3) >= 0:
                req.fulfilment_status = 'ordered'
            elif not float_is_zero(ordered, precision_digits=3):
                req.fulfilment_status = 'partial'
            else:
                req.fulfilment_status = 'pending'

    @api.depends('date_required', 'fulfilment_status', 'state')
    def _compute_is_late(self):
        today = fields.Date.context_today(self)
        for req in self:
            req.is_late = bool(
                req.date_required and req.date_required < today
                and req.state not in ('rejected', 'cancel')
                and req.fulfilment_status != 'received')

    def _search_is_late(self, operator, value):
        if operator not in ('=', '!=') or not isinstance(value, bool):
            raise UserError(_("Unsupported search on Overdue."))
        today = fields.Date.context_today(self)
        late = self.search([
            ('date_required', '<', today),
            ('state', 'not in', ('rejected', 'cancel')),
            ('fulfilment_status', '!=', 'received'),
        ])
        positive = (operator == '=') == value
        return [('id', 'in' if positive else 'not in', late.ids)]

    @api.constrains('date_required', 'date_request')
    def _check_dates(self):
        for req in self:
            if req.date_required and req.date_request and req.date_required < req.date_request:
                raise ValidationError(_(
                    "%(name)s is required on %(req)s, before it was raised on "
                    "%(raised)s.", name=req.display_name,
                    req=req.date_required, raised=req.date_request))

    # ------------------------------------------------------------------
    # workflow
    # ------------------------------------------------------------------
    def action_submit(self):
        for req in self:
            if req.state != 'draft':
                raise UserError(_("Only a draft request can be submitted."))
            if not req.line_ids:
                raise UserError(_("Add at least one material line."))
            if not req.name or req.name in UNNUMBERED:
                req.name = self.env['ir.sequence'].next_by_code(
                    'material.request') or _("New")
            req.state = 'engineer'

    def _check_separation(self, stage):
        """Nobody may approve their own request, or hold two levels of it.

        The operational test of a comparable system had one ordinary employee
        raise a request and walk it through all three approvals himself, which
        made the chain decorative. These checks are what stop that.
        """
        self.ensure_one()
        user = self.env.user
        if self.env.su:
            return
        if user == self.requested_by_id:
            raise UserError(_(
                "%(user)s raised %(name)s and cannot approve it. Approval must "
                "come from someone else.", user=user.display_name, name=self.name))
        already = {
            'engineer': self.engineer_uid,
            'manager': self.manager_uid,
            'procurement': self.procurement_uid,
        }
        for level, approver in already.items():
            if level != stage and approver and approver == user:
                raise UserError(_(
                    "%(user)s already approved %(name)s at the %(level)s level. "
                    "Each level must be a different person.",
                    user=user.display_name, name=self.name, level=level))

    def _approve_stage(self, stage):
        group_xmlid, field_name, next_state = APPROVAL_CHAIN[stage]
        for req in self:
            if req.state != stage:
                raise UserError(_(
                    "%(name)s is not waiting for %(stage)s approval.",
                    name=req.name, stage=stage))
            if not self.env.su and not self.env.user.has_group(group_xmlid):
                raise UserError(_(
                    "You are not allowed to approve at the %s level.", stage))
            req._check_separation(stage)
            req.write({field_name: self.env.uid, 'state': next_state})

    def action_approve_engineer(self):
        self._approve_stage('engineer')

    def action_approve_manager(self):
        self._approve_stage('manager')

    def action_approve_procurement(self):
        self._approve_stage('procurement')

    def action_reject(self):
        for req in self:
            if req.state in ('approved', 'rejected', 'cancel'):
                raise UserError(_("%s can no longer be rejected.", req.name))
            if not req.rejection_reason:
                raise UserError(_(
                    "Record why %s is being rejected.", req.name))
            req.state = 'rejected'

    def action_cancel(self):
        for req in self:
            # read the orders with sudo: a site storekeeper has no purchase
            # rights, and without this the guard would simply see nothing and
            # let them cancel a request that is already on order
            confirmed = req.sudo().purchase_order_ids.filtered(
                lambda o: o.state in ('purchase', 'done'))
            if confirmed:
                raise UserError(_(
                    "%(name)s is already on a confirmed purchase order (%(orders)s). "
                    "Cancel the order first.",
                    name=req.name, orders=", ".join(confirmed.mapped('name'))))
            req.state = 'cancel'

    def action_reset_draft(self):
        """Send a request back to draft, and say what that erased.

        This had no guard of any kind: no state, no right, no record. The
        storekeeper who raises a requisition could take one that the
        engineer, the project manager and procurement had all signed, press
        this, and the three stamps were gone - then edit the quantities and
        send it round again. The chain that exists to check him was
        erasable by him, which made it decorative in the one case it
        matters.

        What is allowed now:

        * An in-flight or rejected request goes back for correction by
          whoever raised it or by any approver. That is the ordinary loop.
        * A fully approved request is only unwound by somebody holding the
          final approval, because unwinding it withdraws a commitment the
          company has already made.
        * Never once it is on a purchase order. The order is the commitment;
          the request behind it is not rewritten.

        And in every case the approvals cleared are named in the chatter, so
        the trail survives the reset. An approval that can vanish without a
        trace is not an approval.
        """
        for req in self:
            if req.state == 'draft':
                continue
            orders = req.sudo().purchase_order_ids
            if orders:
                raise UserError(_(
                    "%(name)s is on %(orders)s. A request that has been "
                    "ordered is not sent back to draft: cancel the order "
                    "first, or raise a new request.",
                    name=req.name,
                    orders=", ".join(orders.mapped('name'))))
            if req.state == 'approved' and not self.env.su and not \
                    self.env.user.has_group(
                        'pc_construction_requisition.'
                        'group_material_request_procurement'):
                raise UserError(_(
                    "%(name)s is fully approved. Withdrawing approvals that "
                    "have already been given needs the procurement "
                    "approval right.", name=req.name))

            cleared = [
                label for field, label in (
                    ('engineer_uid', _("engineer")),
                    ('manager_uid', _("project manager")),
                    ('procurement_uid', _("procurement")))
                if req[field]
            ]
            stamps = ", ".join(
                f"{label} ({req[field].display_name})"
                for field, label in (
                    ('engineer_uid', _("engineer")),
                    ('manager_uid', _("project manager")),
                    ('procurement_uid', _("procurement")))
                if req[field])
            req.write({
                'state': 'draft', 'engineer_uid': False, 'manager_uid': False,
                'procurement_uid': False, 'rejection_reason': False,
            })
            if cleared:
                req.message_post(body=_(
                    "Sent back to draft by %(user)s. Approvals cleared: "
                    "%(stamps)s. They must be given again.",
                    user=self.env.user.display_name, stamps=stamps))
            else:
                req.message_post(body=_(
                    "Sent back to draft by %(user)s.",
                    user=self.env.user.display_name))

    # ------------------------------------------------------------------
    # purchasing
    # ------------------------------------------------------------------
    def _lines_to_order(self):
        self.ensure_one()
        return self.line_ids.filtered(
            lambda l: float_compare(l.qty_ordered, l.product_qty,
                                    precision_digits=3) < 0)

    def action_create_rfq(self):
        """One-click: raise a single RFQ for whatever is still outstanding."""
        self.ensure_one()
        if self.state != 'approved':
            raise UserError(_("Only an approved request can be turned into an RFQ."))
        return {
            'type': 'ir.actions.act_window',
            'name': _("Create Request for Quotation"),
            'res_model': 'material.request.rfq',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_request_id': self.id},
        }

    def action_view_purchase_orders(self):
        self.ensure_one()
        if not self.env.user.has_group('purchase.group_purchase_user'):
            raise UserError(_(
                "Purchase orders are visible to the purchasing team. The "
                "ordered and received quantities on this request are shown above."))
        return {
            'type': 'ir.actions.act_window',
            'name': _("Purchase Orders for %s", self.name),
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.purchase_order_ids.ids)],
        }

    # ------------------------------------------------------------------
    @api.model
    def _cron_check_late(self):
        """Chase requests past their required date that are not fully received."""
        today = fields.Date.context_today(self)
        late = self.search([
            ('date_required', '<', today),
            ('state', 'not in', ('rejected', 'cancel')),
            ('fulfilment_status', '!=', 'received'),
        ])
        activity_type = self.env.ref('mail.mail_activity_data_todo',
                                     raise_if_not_found=False)
        for req in late:
            if self.env['mail.activity'].search_count([
                    ('res_model', '=', self._name), ('res_id', '=', req.id),
                    ('summary', '=', "Material request overdue")]):
                continue
            req.activity_schedule(
                activity_type_id=activity_type.id if activity_type else False,
                summary="Material request overdue",
                note=_("%(name)s was required by %(date)s and is still %(status)s.",
                       name=req.name, date=req.date_required,
                       status=req.fulfilment_status),
                user_id=req.procurement_uid.id or req.requested_by_id.id or self.env.uid,
            )
        return len(late)


class MaterialRequestLine(models.Model):
    _name = 'material.request.line'
    _description = "Material Request Line"
    _order = 'request_id, id'

    request_id = fields.Many2one('material.request', required=True, ondelete='cascade')
    company_id = fields.Many2one(related='request_id.company_id', store=True)
    project_id = fields.Many2one(related='request_id.project_id', store=True)
    state = fields.Selection(related='request_id.state', store=True)
    product_id = fields.Many2one('product.product', string="Material", required=True)
    name = fields.Char(string="Description")
    product_qty = fields.Float(string="Requested", required=True, default=1.0,
                               digits='Product Unit')
    uom_id = fields.Many2one('uom.uom', string="Unit")
    date_required = fields.Date()

    purchase_line_ids = fields.One2many(
        'purchase.order.line', 'material_request_line_id', string="Purchase Lines")
    qty_ordered = fields.Float(compute='_compute_quantities', store=True,
                               compute_sudo=True, digits='Product Unit',
                               string="Ordered")
    qty_received = fields.Float(compute='_compute_quantities', store=True,
                                compute_sudo=True, digits='Product Unit',
                                string="Received")
    qty_outstanding = fields.Float(compute='_compute_quantities', store=True,
                                   compute_sudo=True, digits='Product Unit',
                                   string="Outstanding")

    @api.depends('purchase_line_ids.product_qty', 'purchase_line_ids.qty_received',
                 'purchase_line_ids.state', 'product_qty')
    def _compute_quantities(self):
        for line in self:
            live = line.purchase_line_ids.filtered(lambda p: p.state != 'cancel')
            line.qty_ordered = sum(live.mapped('product_qty'))
            line.qty_received = sum(live.mapped('qty_received'))
            line.qty_outstanding = max(line.product_qty - line.qty_ordered, 0.0)

    @api.onchange('product_id')
    def _onchange_product(self):
        for line in self:
            if line.product_id:
                line.name = line.name or line.product_id.display_name
                line.uom_id = line.product_id.uom_id

    @api.constrains('product_qty')
    def _check_qty(self):
        for line in self:
            if float_compare(line.product_qty, 0.0, precision_digits=3) <= 0:
                raise ValidationError(_("Requested quantity must be positive."))
