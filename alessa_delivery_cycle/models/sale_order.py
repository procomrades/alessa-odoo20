from odoo import _, api, fields, models
from odoo.exceptions import UserError



class SaleOrder(models.Model):
    _inherit = 'sale.order'

    delivery_plan_written = fields.Boolean(readonly=True, copy=False)
    cycle_id = fields.Many2one(
        'construction.cycle', string="Delivery Cycle",
        help="Confirming the order writes this cycle's stages, their tasks "
             "and the contract.")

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
        """The project the plan is written onto.

        sale_project creates one when a line's product tracks a project. A
        cycle without one has nothing to plan, and saying so here beats a
        confusing failure three steps later.
        """
        self.ensure_one()
        project = self.project_id or self.order_line.mapped('project_id')[:1]
        if not project:
            raise UserError(_(
                "%(order)s carries the cycle %(cycle)s but created no project, "
                "so there is nothing to plan. Put a line on it whose product "
                "creates a project.",
                order=self.name, cycle=self.cycle_id.name))
        return project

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
            Task.create({
                'name': cycle_stage.name,
                'project_id': project.id,
                'stage_id': stage.id,
                'description': description,
                'cycle_stage_id': cycle_stage.id,
                'partner_id': self.partner_id.id,
            })

        # the contract belongs to contracting billing, which not every
        # company installs: a kitchen fit-out is planned the same way and
        # billed differently. The bridge module fills this in where it applies.
        self._write_cycle_milestones(project)
        contract = self._write_delivery_contract(project)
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
