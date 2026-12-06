from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    fsm_task_ids = fields.Many2many('project.task', string="Service Visits",
                                    compute='_compute_fsm_tasks')
    fsm_task_count = fields.Integer(compute='_compute_fsm_tasks')

    def _compute_fsm_tasks(self):
        Task = self.env['project.task']
        for order in self:
            tasks = Task.search([('fsm_sale_order_id', '=', order.id),
                                 ('is_fsm', '=', True)])
            order.fsm_task_ids = tasks
            order.fsm_task_count = len(tasks)

    def action_create_service_visit(self):
        """Raise a site visit for this order, in the field service project."""
        self.ensure_one()
        if self.state not in ('sale', 'done'):
            raise UserError(_("Confirm %s before raising a service visit.",
                              self.name))
        project = self.env['project.project'].search(
            [('is_fsm', '=', True), ('company_id', 'in', (self.company_id.id, False))],
            limit=1)
        if not project:
            raise UserError(_(
                "No field service project is set up. Tick Field Service on the "
                "project the visits should live in."))
        # task.sale_order_id is computed from sale_line_id, so link the line
        line = self.order_line.filtered(
            lambda l: l.product_id.type == 'service')[:1] or self.order_line[:1]
        task = self.env['project.task'].create({
            'name': _("Visit for %s", self.name),
            'project_id': project.id,
            'partner_id': self.partner_id.id,
            'fsm_site_partner_id': (self.partner_shipping_id or self.partner_id).id,
            'sale_line_id': line.id if line else False,
            'fsm_sale_order_id': self.id,
            'fsm_type': 'installation',
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'project.task',
            'res_id': task.id,
            'view_mode': 'form',
        }

    def action_view_service_visits(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Service Visits"),
            'res_model': 'project.task',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.fsm_task_ids.ids)],
        }
