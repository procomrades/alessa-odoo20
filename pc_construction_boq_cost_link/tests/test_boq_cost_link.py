"""The link records where cost is collected; it never creates cost."""

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBoqCostLink(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'Link customer'})
        plan = cls.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        cls.project = cls.env['project.project'].create({
            'name': 'Link project',
            'account_id': cls.env['account.analytic.account'].create(
                {'name': 'Link project', 'plan_id': plan.id}).id,
        })
        cls.other_project = cls.env['project.project'].create(
            {'name': 'Another project'})
        cls.node = cls.env['construction.cost.node'].create({
            'name': 'Ground floor', 'code': 'G',
            'node_type': 'floor', 'project_id': cls.project.id})
        cls.foreign_node = cls.env['construction.cost.node'].create({
            'name': 'Elsewhere', 'node_type': 'floor',
            'project_id': cls.other_project.id})

    def _contract(self):
        contract = self.env['construction.contract'].create({
            'name': 'Link contract', 'project_id': self.project.id,
            'partner_id': self.partner.id, 'contract_value': 50000.0,
            'estimated_cost': 40000.0,
        })
        contract.boq_line_ids = [Command.create({
            'code': 'A1', 'name': 'Blockwork',
            'quantity': 1000.0, 'rate': 50.0})]
        return contract

    def test_an_item_can_say_where_its_cost_lands(self):
        contract = self._contract()
        contract.boq_line_ids[0].cost_node_id = self.node
        self.assertEqual(contract.boq_line_ids[0].cost_node_id, self.node)

    def test_many_items_may_share_one_node(self):
        """A floor carries several billed items; that is the normal shape."""
        contract = self._contract()
        contract.boq_line_ids = [Command.create({
            'code': 'A2', 'name': 'Plaster', 'quantity': 500.0, 'rate': 20.0})]
        contract.boq_line_ids.cost_node_id = self.node
        self.assertEqual(len(contract.boq_line_ids), 2)
        self.assertEqual(set(contract.boq_line_ids.mapped('cost_node_id.id')),
                         {self.node.id})

    def test_a_node_of_another_project_is_refused(self):
        contract = self._contract()
        with self.assertRaises(ValidationError):
            contract.boq_line_ids[0].cost_node_id = self.foreign_node

    def test_linking_creates_no_cost_and_no_entry(self):
        """The link records. It must not move a number anywhere."""
        contract = self._contract()
        node = self.node
        budget_before = node.budget_total
        actual_before = node.actual_total
        moves_before = self.env['account.move'].search_count([])

        contract.boq_line_ids[0].cost_node_id = node
        node.invalidate_recordset()

        self.assertEqual(node.budget_total, budget_before)
        self.assertEqual(node.actual_total, actual_before)
        self.assertEqual(self.env['account.move'].search_count([]), moves_before)

    def test_the_node_figures_are_readable_beside_the_item(self):
        contract = self._contract()
        line = contract.boq_line_ids[0]
        line.cost_node_id = self.node
        account = self.env['account.account'].search(
            [('account_type', '=', 'expense_direct_cost')], limit=1) or \
            self.env['account.account'].search([('code', '=', '510101')], limit=1)
        self.env['construction.cost.node.budget'].create({
            'node_id': self.node.id, 'amount': 30000.0,
            'account_id': account.id})
        line.invalidate_recordset()
        self.assertEqual(line.cost_node_budget, 30000.0)
        self.assertEqual(line.amount, 50000.0,
                         "the selling amount is untouched by the cost budget")
