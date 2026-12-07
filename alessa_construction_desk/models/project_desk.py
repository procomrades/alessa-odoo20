from odoo import _, api, fields, models


class ProjectProject(models.Model):
    """One screen per job, and a straight answer to "what now?".

    The app had fourteen menus organised by record type, and following one
    villa meant visiting six of them and filtering by project each time.
    A contractor works job by job, so the job is the screen: everything
    about it in one place, and - because a manager's real question is never
    "how many certificates are there" but "what is waiting for me" - a list
    of what is actually blocked, in plain words.
    """
    _inherit = 'project.project'

    next_actions = fields.Html(compute='_compute_next_actions',
                               string="What is waiting")
    waiting_count = fields.Integer(compute='_compute_next_actions')

    certificate_count = fields.Integer(compute='_compute_desk_counts')
    drawing_count = fields.Integer(compute='_compute_desk_counts')
    drawing_pending = fields.Integer(compute='_compute_desk_counts')
    inspection_open = fields.Integer(compute='_compute_desk_counts')
    variation_pending = fields.Integer(compute='_compute_desk_counts')
    handover_count = fields.Integer(compute='_compute_desk_counts')

    def _desk_contract(self):
        self.ensure_one()
        return self.env['construction.contract'].sudo().search(
            [('project_id', '=', self.id)], limit=1)

    @api.depends('name')
    def _compute_desk_counts(self):
        for project in self:
            contract = project._desk_contract()
            drawings = self.env['construction.drawing'].sudo().search(
                [('project_id', '=', project.id)])
            project.certificate_count = len(contract.certificate_ids)
            project.drawing_count = len(drawings)
            project.drawing_pending = len(drawings.filtered(
                lambda d: d.is_mandatory and not d.is_released))
            project.inspection_open = self.env[
                'construction.work.inspection'].sudo().search_count([
                    ('contract_id', '=', contract.id),
                    ('state', 'in', ('pending', 'failed')),
                    ('is_superseded', '=', False)]) if contract else 0
            project.variation_pending = len(contract.change_order_ids.filtered(
                lambda v: v.state in ('draft', 'submitted')))
            project.handover_count = len(contract.handover_ids)

    @api.depends('name')
    def _compute_next_actions(self):
        """What is blocked, who it is blocked on, and where to go.

        Written as sentences rather than counters: "3 certificates" tells a
        manager nothing he can act on, while "IPC/2026/1277 is approved and
        not posted" tells him to go and post it.
        """
        for project in self:
            waiting = project._desk_waiting()
            project.waiting_count = len(waiting)
            if not waiting:
                project.next_actions = _(
                    "<p class='text-muted'>Nothing is waiting on a "
                    "decision.</p>")
            else:
                project.next_actions = "<ul>%s</ul>" % "".join(
                    "<li>%s</li>" % line for line in waiting)

    def _desk_waiting(self):
        """Everything standing still, in the order a job meets it."""
        self.ensure_one()
        env = self.env(su=True)
        contract = self._desk_contract()
        waiting = []
        if not contract:
            order = env['sale.order'].search(
                [('project_id', '=', self.id), ('state', '=', 'sale')],
                limit=1)
            if not order:
                waiting.append(_(
                    "No contract yet: the accepted quotation has not been "
                    "confirmed."))
            return waiting

        # A job that has just been confirmed has nothing blocked, and said
        # so - which read as "you are done" on the day the work starts.
        # What it is actually waiting for is the first move in each strand.
        drawings_all = env['construction.drawing'].search_count(
            [('project_id', '=', self.id)])
        if not drawings_all:
            waiting.append(_(
                "No drawings are on the register yet: the work cannot be "
                "released to be built until they are approved."))
        measured = env['project.task'].search_count([
            ('project_id', '=', self.id), ('qty_executed', '>', 0)])
        if not measured:
            waiting.append(_(
                "Nothing is measured on the board yet, so there is nothing "
                "to certify."))
        elif not contract.certificate_ids:
            waiting.append(_(
                "%(count)s item(s) are measured and no certificate has been "
                "raised: measure one from the board.", count=measured))
        key = str(self.account_id.id) if self.account_id else None
        if key:
            committed = env['purchase.order.line'].search_count([
                ('state', '=', 'purchase'),
                ('analytic_distribution', '!=', False)])
            if not self.commitment_remaining and not self.purchase_invoiced:
                waiting.append(_(
                    "Nothing has been bought against this job yet: compare "
                    "vendors and raise the first order."))
            elif self.received_not_invoiced > 0:
                waiting.append(_(
                    "%(amount)s of goods are received and not invoiced: the "
                    "vendor's bill is outstanding.",
                    amount=f"{self.received_not_invoiced:,.3f}"))
            elif self.received_not_invoiced < 0:
                waiting.append(_(
                    "%(amount)s is billed ahead of receipt, which is an "
                    "adjustment owed.",
                    amount=f"{abs(self.received_not_invoiced):,.3f}"))
        subs = env['construction.subcontract'].search([
            ('project_id', '=', self.id)])
        if not subs:
            waiting.append(_(
                "No subcontractor is engaged on this job yet."))
        else:
            unposted = env['construction.subcontract.certificate'].search_count([
                ('subcontract_id', 'in', subs.ids),
                ('state', 'not in', ('posted', 'cancel'))])
            if unposted:
                waiting.append(_(
                    "%(count)s subcontractor certificate(s) are not posted.",
                    count=unposted))
        if self.owner_partner_id and not self.owner_material_location_id:
            waiting.append(_(
                "A material owner is named but no client material store "
                "exists: create it before anything is received."))
        if not contract.handover_ids and contract.certified_to_date \
                and contract.certified_to_date >= contract.contract_value:
            waiting.append(_(
                "Everything is certified and no handover has been raised."))

        pending = contract.change_order_ids.filtered(
            lambda v: v.state in ('draft', 'submitted'))
        for variation in pending:
            waiting.append(_(
                "%(name)s awaits approval: %(amount)s",
                name=variation.name, amount=f"{variation.amount:,.3f}"))

        drawings = env['construction.drawing'].search([
            ('project_id', '=', self.id), ('is_mandatory', '=', True),
            ('is_released', '=', False)])
        if drawings:
            waiting.append(_(
                "%(count)s drawing(s) are not approved, so the work they "
                "release cannot close: %(codes)s",
                count=len(drawings),
                codes=", ".join(drawings.mapped('code')[:6])))

        rejected = env['construction.work.inspection'].search([
            ('contract_id', '=', contract.id), ('state', '=', 'failed'),
            ('is_superseded', '=', False)])
        for inspection in rejected:
            waiting.append(_(
                "%(name)s rejects %(qty)s of %(item)s: re-inspect it or "
                "waive it with a reason",
                name=inspection.name, qty=inspection.quantity,
                item=inspection.boq_line_id.name))

        for cert in contract.certificate_ids:
            if cert.state == 'draft':
                waiting.append(_(
                    "%(name)s is a draft worth %(amount)s: submit it",
                    name=cert.name, amount=f"{cert.gross_amount:,.3f}"))
            elif cert.state == 'submitted':
                waiting.append(_(
                    "%(name)s awaits approval", name=cert.name))
            elif cert.state == 'approved':
                waiting.append(_(
                    "%(name)s is approved and not posted, so the customer "
                    "has not been billed", name=cert.name))

        open_snags = env['construction.snag'].search_count([
            ('handover_id.contract_id', '=', contract.id),
            ('state', 'not in', ('closed', 'waived'))])
        if open_snags:
            waiting.append(_(
                "%(count)s snag(s) are open, so the handover cannot be "
                "accepted", count=open_snags))

        provisional = contract.handover_ids.filtered(
            lambda h: h.handover_type == 'provisional'
            and h.state == 'accepted')
        if provisional and provisional.is_warranty_elapsed \
                and contract.retention_outstanding:
            waiting.append(_(
                "The defects period ended on %(date)s and %(amount)s of "
                "retention is still held",
                date=provisional.warranty_end,
                amount=f"{contract.retention_outstanding:,.3f}"))

        closure = contract.closure_ids[:1]
        if closure and closure.state != 'closed':
            blockers = closure._closure_blockers()
            if not blockers:
                waiting.append(_(
                    "Everything is settled: the project can be closed"))
        return waiting

    # ------------------------------------------------------------------
    # one click per thing, from the job
    # ------------------------------------------------------------------
    def _desk_action(self, name, model, domain, context=None, views=None):
        self.ensure_one()
        action = {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': model,
            'view_mode': views or 'list,form',
            'domain': domain,
            'context': dict(context or {}),
        }
        return action

    def action_desk_contract(self):
        contract = self._desk_contract()
        if not contract:
            return self._desk_action(
                _("Contract"), 'construction.contract',
                [('project_id', '=', self.id)])
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'construction.contract',
            'res_id': contract.id, 'view_mode': 'form',
        }

    def action_desk_board(self):
        return self._desk_action(
            _("Work on %s", self.name), 'project.task',
            [('project_id', '=', self.id)],
            {'default_project_id': self.id}, 'kanban,list,form')

    def action_desk_measure(self):
        """One screen the surveyor types the month's measure into.

        Measuring item by item meant opening thirty-eight cards and saving
        each: the work a surveyor does in one pass through a site took
        thirty-eight passes through the system, which is how a measure ends
        up on paper and typed in later, or not at all.
        """
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Measure work on %s", self.name),
            'res_model': 'project.task',
            'view_mode': 'list',
            'views': [(self.env.ref(
                'alessa_construction_desk.project_task_measure_list').id,
                'list')],
            'domain': [('project_id', '=', self.id),
                       ('qty_agreed', '>', 0)],
            'context': {'default_project_id': self.id},
        }

    def action_desk_purchases(self):
        """What has been bought against this job."""
        self.ensure_one()
        key = str(self.account_id.id) if self.account_id else '-'
        lines = self.env['purchase.order.line'].search(
            [('analytic_distribution', '!=', False)])
        orders = lines.filtered(
            lambda l: key in (l.analytic_distribution or {})).mapped('order_id')
        return {
            'type': 'ir.actions.act_window',
            'name': _("Purchases for %s", self.name),
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'domain': [('id', 'in', orders.ids)],
        }

    def action_desk_subcontracts(self):
        self.ensure_one()
        return self._desk_action(
            _("Subcontracts"), 'construction.subcontract',
            [('project_id', '=', self.id)],
            {'default_project_id': self.id})

    def action_desk_certificates(self):
        return self._desk_action(
            _("Payment Certificates"), 'construction.payment.certificate',
            [('contract_id', '=', self._desk_contract().id)],
            {'default_contract_id': self._desk_contract().id})

    def action_desk_drawings(self):
        return self._desk_action(
            _("Drawings"), 'construction.drawing',
            [('project_id', '=', self.id)],
            {'default_project_id': self.id})

    def action_desk_inspections(self):
        return self._desk_action(
            _("Work Inspections"), 'construction.work.inspection',
            [('contract_id', '=', self._desk_contract().id)],
            {'default_contract_id': self._desk_contract().id})

    def action_desk_variations(self):
        return self._desk_action(
            _("Variations"), 'construction.change.order',
            [('contract_id', '=', self._desk_contract().id)],
            {'default_contract_id': self._desk_contract().id})

    def action_desk_handovers(self):
        return self._desk_action(
            _("Handovers"), 'construction.handover',
            [('contract_id', '=', self._desk_contract().id)],
            {'default_contract_id': self._desk_contract().id})

    def action_desk_closure(self):
        contract = self._desk_contract()
        if not contract:
            return False
        return contract.action_open_closure()
