"""The phase card must not be billable as the work inside it."""
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPhaseCard(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': "Phase card test"})
        cls.product = cls.env['product.product'].create({
            'name': "Villa works", 'type': 'service',
            'service_tracking': 'task_in_project'})
        cls.cycle = cls.env['construction.cycle'].create({
            'name': "Phase card cycle",
            'stage_ids': [
                (0, 0, {'sequence': 10, 'name': "Foundations",
                        'is_payment_stage': True, 'payment_percent': 60.0}),
                (0, 0, {'sequence': 20, 'name': "Finishing",
                        'is_payment_stage': True, 'payment_percent': 40.0}),
            ]})
        cls.manager = cls.env['res.users'].create({
            'name': "Phase PM", 'login': 'phase.card.pm',
            'group_ids': [(4, cls.env.ref('project.group_project_manager').id),
                          (4, cls.env.ref('sales_team.group_sale_salesman').id)]})

    def _order(self):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id, 'cycle_id': self.cycle.id,
            'order_line': [(0, 0, {'product_id': self.product.id,
                                   'product_uom_qty': 1,
                                   'price_unit': 100000.0})]})
        if 'acceptance_mode' in order._fields:
            order.write({'acceptance_mode': 'document',
                         'acceptance_reference': 'PHASE/TEST'})
            order.action_record_acceptance()
        order.action_confirm()
        return order

    def test_a_phase_card_refuses_to_be_marked_reached(self):
        """It is the work order, not the work: marking it certified twice."""
        order = self._order()
        phases = self.env['job.order'].sudo().search(
            [('project_id.project_id', '=', order.project_id.id)]).mapped('task_id')
        self.assertTrue(phases, "the bridge wrote no phase card to test")
        with self.assertRaises(UserError):
            phases[0].with_user(self.manager).action_stage_reached()

    def test_the_work_under_it_is_still_marked_normally(self):
        """The guard holds the phase only, never the items inside it."""
        order = self._order()
        phases = self.env['job.order'].sudo().search(
            [('project_id.project_id', '=', order.project_id.id)]).mapped('task_id')
        work = self.env['project.task'].search([
            ('project_id', '=', order.project_id.id),
            ('cycle_stage_id', '!=', False),
            ('id', 'not in', phases.ids)])
        self.assertTrue(work, "the plan wrote no work to mark")
        work[0].with_user(self.manager).action_stage_reached()
        self.assertTrue(work[0].stage_reached)
