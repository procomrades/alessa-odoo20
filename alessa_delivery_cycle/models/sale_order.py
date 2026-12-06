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
        result = super().action_confirm()
        for order in self:
            if order.cycle_id and not order.delivery_plan_written:
                order._write_delivery_plan()
        return result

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
        contract = self._write_delivery_contract(project)
        self.message_post(body=_(
            "Delivery plan written from %(cycle)s: %(stages)s stages.",
            cycle=cycle.name, stages=len(cycle.stage_ids)))
        return contract

    def _write_delivery_contract(self, project):
        """Raise the contract for this plan. Nothing to do without billing."""
        return self.env['construction.contract'] if \
            'construction.contract' in self.env else None
