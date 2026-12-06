from odoo import SUPERUSER_ID, _, api, fields, models
from odoo.exceptions import UserError



class SaleOrder(models.Model):
    _inherit = 'sale.order'

    delivery_plan_written = fields.Boolean(readonly=True, copy=False)
    cycle_id = fields.Many2one(
        'construction.cycle', string="Delivery Cycle",
        help="Confirming the order writes this cycle's stages, their tasks "
             "and the contract.")
    # Deliberately NOT defaulted here. A quotation raised from an
    # opportunity inherits that opportunity's cycle through the context,
    # which is where a job starts. Defaulting it on every quotation planned
    # a delivery cycle for an ordinary sale of nothing in particular, and a
    # contract with it.

    @api.onchange('cycle_id')
    def _onchange_cycle_loads_its_template(self):
        """Choosing the cycle brings the schedule its jobs are priced from.

        Only onto a quotation that has no lines yet: loading a template
        over work somebody has already priced would throw it away.
        """
        for order in self:
            template = order.cycle_id.sale_order_template_id
            if not template or order.order_line:
                continue
            if order.sale_order_template_id == template:
                continue
            order.sale_order_template_id = template
            order._onchange_sale_order_template_id()

    opportunity_cycle_id = fields.Many2one(
        related='opportunity_id.cycle_id', string="Opportunity's Cycle")

    @api.model_create_multi
    def create(self, vals_list):
        """Carry the cycle down from the opportunity.

        The button that makes a quotation from an opportunity passes the cycle
        in the context, but a quotation linked to an opportunity any other way
        would otherwise lose it and plan nothing on confirmation.
        """
        for values in vals_list:
            if values.get('opportunity_id') and not values.get('cycle_id'):
                lead = self.env['crm.lead'].browse(values['opportunity_id'])
                if lead.cycle_id:
                    values['cycle_id'] = lead.cycle_id.id
        return super().create(vals_list)

    def action_confirm(self):
        # confirm first: the project the plan hangs on is created there
        for order in self.filtered('cycle_id'):
            order._check_payment_schedule()
        result = super().action_confirm()
        for order in self:
            if order.cycle_id and not order.delivery_plan_written:
                order._write_delivery_plan()
        return result


    def action_build_payment_schedule(self):
        """Divide the priced work into one line per payment stage.

        It divides rather than adds. A schedule written as extra lines beside
        the work doubles the contract - the first version of this did exactly
        that, and a 100,000 villa confirmed at 200,000.

        The salesman prices the work, presses this, and gets a line per stage
        at the cycle's share of what he priced. He can change any amount
        afterwards: from then on the line is what gets billed, because the
        line is what the customer agreed to.
        """
        self.ensure_one()
        if not self.cycle_id:
            raise UserError(_("Choose a delivery cycle first."))
        stages = self.cycle_id.stage_ids.filtered('is_payment_stage')
        if not stages:
            raise UserError(_(
                "%s has no payment stages, so there is no schedule to build.",
                self.cycle_id.name))

        # A quotation arranged as a bill of quantities already IS the
        # schedule: its items are what the customer priced and what the
        # contract will carry. Replacing them with six percentage lines
        # threw that away - the schedule of works vanished and every line
        # came back carrying the first item's description.
        if self.order_line.filtered('boq_code'):
            return self._assign_items_to_payment_stages(stages)

        if self.order_line.filtered('cycle_stage_id'):
            raise UserError(_(
                "%s already has a payment schedule. Remove its stage lines to "
                "build it again.", self.name))

        work = self.order_line.filtered(
            lambda l: not l.display_type and not l.cycle_stage_id)
        base = sum(work.mapped('price_subtotal'))
        if not base:
            raise UserError(_(
                "Price the work first: the schedule is a share of it."))

        # the split keeps the product, so whatever the work line was going to
        # do - create the project, be invoiced on milestones - it still does
        product = work[0].product_id
        Line = self.env['sale.order.line']
        for index, stage in enumerate(stages):
            Line.create({
                'order_id': self.id,
                'name': Line._cycle_stage_label(stage),
                'product_id': product.id,
                'product_uom_qty': 1.0,
                'price_unit': base * stage.payment_percent / 100.0,
                'cycle_stage_id': stage.id,
                'sequence': 500 + index,
            })
        work.unlink()
        return True

    def _assign_items_to_payment_stages(self, stages):
        """Point the bill of quantities at the stages it is paid on.

        Nothing is created and nothing is removed: the customer's schedule
        stays exactly as priced, and each item simply says which stage its
        money falls due on. The stage's value is then the sum of its own
        items - measured work, not a percentage of a total - so the
        certificate and the schedule cannot disagree.
        """
        self.ensure_one()
        grouped = self._cycle_items_by_stage(self.cycle_id)
        if not grouped:
            # a flat bill of quantities with no sections: the items are
            # spread over the paying stages in the order they were priced
            items = self.order_line.filtered(
                lambda l: not l.display_type and l.boq_code)
            grouped = {}
            if items and stages:
                per = max(len(items) // len(stages), 1)
                for index, stage in enumerate(stages):
                    chunk = items[index * per:(index + 1) * per] \
                        if index < len(stages) - 1 else items[index * per:]
                    if chunk:
                        grouped[stage.id] = list(chunk)

        paying = {stage.id for stage in stages}
        summary = []
        for stage in self.cycle_id.stage_ids:
            lines = grouped.get(stage.id) or []
            if not lines:
                continue
            target = stage if stage.id in paying else stages[-1]
            for line in lines:
                line.cycle_stage_id = target.id
            summary.append((target, sum(l.price_subtotal for l in lines)))

        if not summary:
            raise UserError(_(
                "No item on %s could be matched to a payment stage. Arrange "
                "the quotation in sections, one per stage, and build it "
                "again.", self.name))

        merged = {}
        for stage, amount in summary:
            merged[stage] = merged.get(stage, 0.0) + amount
        self.message_post(body=_(
            "<p>Payment schedule set on the bill of quantities. Nothing was "
            "added or removed: each item now says which stage it is paid "
            "on.</p><ul>%s</ul>",
            "".join("<li>%s: %s</li>" % (stage.name, f"{amount:,.3f}")
                    for stage, amount in merged.items())))
        return True

    def _check_payment_schedule(self):
        """Refuse to confirm a schedule that cannot be billed.

        A payment line whose product is not invoiced on milestones would be
        invoiced the moment the order is confirmed, which is the opposite of
        paying on a stage - the customer would be billed for work nobody has
        done. It is refused here, with the reason, rather than discovered
        when the first stage is reached.
        """
        self.ensure_one()
        if self.cycle_id.billing_mode != 'invoice':
            return
        wrong = self.order_line.filtered(
            lambda l: l.cycle_stage_id and l.qty_delivered_method != 'milestones')
        if wrong:
            raise UserError(_(
                "These lines are paid on a stage but are not invoiced on "
                "milestones, so reaching the stage would bill nothing:\n%(lines)s",
                lines="\n".join(f"  - {l.name}: {l.product_id.display_name}"
                                 for l in wrong)))

    def _plan_project(self):
        """The project the plan is written onto, made if there is none.

        A contracting job always needs one: it carries the task board, the
        analytic account the cost lands on, and the contract. Refusing to
        confirm until somebody adds a line whose product happens to create
        a project put that burden on the estimator for no reason - the
        system knows the customer, the job and the cycle, which is
        everything a project needs.
        """
        self.ensure_one()
        project = self.project_id or self.order_line.mapped('project_id')[:1]
        if project:
            return project
        project = self.env['project.project'].sudo().create({
            'name': self._cycle_project_name(),
            'partner_id': self.partner_id.id,
            'company_id': self.company_id.id,
            'allow_billable': True,
            'user_id': self.user_id.id or self.env.uid,
        })
        if not project.account_id:
            plan = self.env['account.analytic.plan'].sudo().search(
                [('parent_id', '=', False)], limit=1)
            if plan:
                project.account_id = self.env[
                    'account.analytic.account'].sudo().create({
                        'name': project.name,
                        'plan_id': plan.id,
                        'company_id': self.company_id.id,
                    }).id
        self.sudo().project_id = project.id
        self.message_post(body=_(
            "Project %(project)s opened for this job: a cycle plans onto a "
            "project, and this order had none.", project=project.name))
        return project

    def _cycle_project_name(self):
        """Name it after the job, not after the order number.

        A board called S01712 tells a site engineer nothing. The
        opportunity's name is what the job is called in conversation.
        """
        self.ensure_one()
        if self.opportunity_id:
            return self.opportunity_id.name
        if self.partner_id:
            return _("%(customer)s - %(ref)s",
                     customer=self.partner_id.name, ref=self.name)
        return self.name

    def _cycle_items_by_stage(self, cycle):
        """Put the quotation's own items under the stage that builds them.

        A board whose every column holds one card named after the column is
        a board nobody can work from: it says the villa has six phases,
        which the column headings already said, and nothing about what has
        to be built. The work is the quotation's items, so those become the
        tasks and the stages become the columns they sit in.

        The grouping is the quotation's own: a section heading opens a group
        and the priced lines under it belong to it, which is how the
        estimator already arranged them. Sections map onto stages in order,
        because a template's phases and a cycle's stages describe the same
        sequence. Where the counts disagree, the extra items fall into the
        last stage rather than disappearing.
        """
        self.ensure_one()
        stages = cycle.stage_ids
        if not stages:
            return {}
        # Only a quotation arranged as a bill of quantities plans this way.
        # A flat order - one line for a kitchen fit-out, say - is planned by
        # its stages as it always was: its single line is not a schedule of
        # works, and spreading it across six columns would say less, not
        # more.
        if not self.order_line.filtered(
                lambda l: l.display_type == 'line_section'):
            return {}
        groups = []
        current = None
        for line in self.order_line.sorted(lambda l: (l.sequence, l.id)):
            if line.display_type == 'line_section':
                current = []
                groups.append(current)
            elif not line.display_type:
                if current is None:
                    # priced work above the first heading still belongs
                    # somewhere, so it opens the first group
                    current = []
                    groups.append(current)
                current.append(line)
        groups = [g for g in groups if g]
        if not groups:
            return {}
        by_stage = {}
        for index, group in enumerate(groups):
            stage = stages[index] if index < len(stages) else stages[-1]
            by_stage.setdefault(stage.id, []).extend(group)
        return by_stage

    @api.model
    def _cycle_check_values(self, cycle_stage):
        """The stage's checklist, as lines somebody ticks.

        The checklist was text in the description, which is a note and not a
        record: nobody can tell afterwards which of five checks were made,
        by whom, or on what evidence. One line per check, and the task
        refuses to close while any is blank.
        """
        checks = [c.strip() for c in (cycle_stage.checklist or '').splitlines()
                  if c.strip()]
        return [fields.Command.create({'name': check, 'sequence': i * 10})
                for i, check in enumerate(checks, start=1)]

    @api.model
    def _cycle_task_name(self, line):
        """The item's own reference and description, so the card says the work."""
        label = (line.name or line.product_id.display_name or '').strip()
        label = label.splitlines()[0] if label else _("Item")
        code = line.boq_code or line.product_id.default_code
        return f"{code} — {label}" if code else label

    @api.model
    def _cycle_task_description(self, line, stage_description):
        """What has to be built, in the quantity the customer agreed to."""
        uom = line.product_uom_id.name if 'product_uom_id' in line._fields \
            else ''
        parts = [_(
            "<p><b>%(qty)s %(uom)s</b> of %(name)s</p>",
            qty=f"{line.product_uom_qty:,.2f}", uom=uom,
            name=line.name or line.product_id.display_name)]
        if stage_description:
            parts.append("<p>%s</p>" % stage_description.replace(
                "\n", "<br/>"))
        return "".join(parts)

    def _write_delivery_plan(self):
        """Write the whole plan at confirmation: stages, tasks, contract.

        Nobody builds the plan by hand, so two projects of the same kind
        cannot be planned differently, and the checklist the site works to is
        the one the cycle says.
        """
        self.ensure_one()
        cycle = self.cycle_id
        if not cycle.stage_ids:
            raise UserError(_(
                "The cycle %s has no stages, so confirming would plan "
                "nothing.", cycle.name))

        self.delivery_plan_written = True
        project = self._plan_project()
        Stage = self.env['project.task.type']
        Task = self.env['project.task']

        # the cycle owns the board: Odoo's default stages would otherwise sit
        # beside the cycle's and the columns would not be the delivery plan
        project.type_ids = [fields.Command.clear()]

        grouped = self._cycle_items_by_stage(cycle)
        for index, cycle_stage in enumerate(cycle.stage_ids):
            stage = Stage.create({
                'name': cycle_stage.name,
                'sequence': (index + 1) * 10,
                'project_ids': [fields.Command.link(project.id)],
            })
            # the checklist travels with the task, so the site reads the works
            # where the work is recorded rather than in a separate document
            description = cycle_stage.checklist or ''
            if cycle_stage.is_payment_stage:
                description = _(
                    "Payment stage: %(pct).2f%% of the contract is certified "
                    "when this stage is marked reached.\n\n",
                    pct=cycle_stage.payment_percent) + description
            items = grouped.get(cycle_stage.id)
            if not items:
                # no priced work under this heading, so the stage itself is
                # the thing to track
                Task.create({
                    'name': cycle_stage.name,
                    'project_id': project.id,
                    'stage_id': stage.id,
                    'description': description,
                    'cycle_stage_id': cycle_stage.id,
                    'partner_id': self.partner_id.id,
                    'check_ids': self._cycle_check_values(cycle_stage),
                })
                continue
            for sequence, line in enumerate(items, start=1):
                Task.create({
                    'name': self._cycle_task_name(line),
                    'project_id': project.id,
                    'stage_id': stage.id,
                    'sequence': sequence * 10,
                    'description': self._cycle_task_description(
                        line, description),
                    'cycle_stage_id': cycle_stage.id,
                    'sale_line_id': line.id,
                    'partner_id': self.partner_id.id,
                    # the agreed quantity comes from the line the customer
                    # accepted, so the board and the money start from one
                    # figure instead of two that drift
                    'qty_agreed': line.product_uom_qty,
                    'boq_uom_id': line.product_uom_id.id
                    if 'product_uom_id' in line._fields else False,
                    'check_ids': self._cycle_check_values(cycle_stage),
                })

        # the contract belongs to contracting billing, which not every
        # company installs: a kitchen fit-out is planned the same way and
        # billed differently. The bridge module fills this in where it applies.
        self._write_cycle_milestones(project)
        # the whole contract step runs as the system, not just its create:
        # a tracked field written anywhere inside it makes Odoo author a
        # chatter note as the current user, and the salesperson confirming
        # the order holds no rights on contracts, so that note was refused
        # and the confirmation failed
        contract = self.with_user(SUPERUSER_ID)._write_delivery_contract(
            project)
        self.message_post(body=_(
            "Delivery plan written from %(cycle)s: %(stages)s stages.",
            cycle=cycle.name, stages=len(cycle.stage_ids)))
        return contract

    def _write_cycle_milestones(self, project):
        """A milestone per payment stage, tied to the line it is paid on.

        Odoo's own milestone is what delivers the line when it is reached, so
        the stage becomes one rather than something parallel to it.
        """
        self.ensure_one()
        project.allow_milestones = True
        Milestone = self.env['project.milestone']
        made = Milestone
        for line in self.order_line.filtered('cycle_stage_id'):
            stage = line.cycle_stage_id
            made |= Milestone.create({
                'name': stage.name,
                'project_id': project.id,
                'sale_line_id': line.id if line.qty_delivered_method == 'milestones' else False,
                'cycle_stage_id': stage.id,
            })
        # the stage's tasks belong to its milestone, which is what lets the
        # stage notice that its work is finished
        for milestone in made:
            tasks = project.task_ids.filtered(
                lambda t: t.cycle_stage_id == milestone.cycle_stage_id)
            tasks.milestone_id = milestone.id
        return made

    def _write_delivery_contract(self, project):
        """Raise the contract for this plan. Nothing to do without billing."""
        return self.env['construction.contract'] if \
            'construction.contract' in self.env else None
