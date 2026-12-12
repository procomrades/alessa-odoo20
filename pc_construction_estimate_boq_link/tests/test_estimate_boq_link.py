from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestEstimateBoqLink(TransactionCase):
    """The estimate's cost, followed through to the signed contract."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': "عميل التقدير"})
        # a contract is written only for an order that follows a delivery
        # cycle, which is the only way the works are ever sold here
        cls.cycle = cls.env['construction.cycle'].create({
            'name': "دورة تقدير",
            'stage_ids': [
                Command.create({'sequence': 10, 'name': "الأساسات",
                                'is_payment_stage': True,
                                'payment_percent': 50.0}),
                Command.create({'sequence': 20, 'name': "التشطيبات",
                                'is_payment_stage': True,
                                'payment_percent': 50.0}),
            ],
        })
        cls.estimator = cls.env['res.users'].create({
            'name': "مقدِّر", 'login': 'estimator_boq_link',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref('sales_team.group_sale_salesman').id,
                cls.env.ref('pc_construction_estimating.group_estimator').id,
            ])],
        })

    def _estimate(self, quantity=100.0, unit_cost=12.0, markup=25.0):
        """One item, one cost line, so the arithmetic is checkable by hand."""
        estimate = self.env['construction.estimate'].with_user(
            self.estimator).create({
                'partner_id': self.partner.id,
                'cycle_id': self.cycle.id,
                'markup_percent': markup,
                'item_ids': [Command.create({
                    'code': 'A/1',
                    'name': "خرسانة الأساسات",
                    'quantity': quantity,
                    'cost_ids': [Command.create({
                        'element': 'material',
                        'name': "خرسانة جاهزة",
                        'quantity': quantity,
                        'unit_cost': unit_cost,
                    })],
                })],
            })
        # approval is somebody else's: the estimator who prepared it cannot
        estimate.sudo().action_approve()
        return estimate

    def _contract_from(self, estimate, edit_lines=None):
        estimate.with_user(self.estimator).action_make_quotation()
        order = estimate.order_id
        if edit_lines:
            edit_lines(order)
        # the contract waits for the customer, not for us
        order.sudo().write({'acceptance_mode': 'document',
                            'acceptance_reference': 'LOA/EST/TEST'})
        order.sudo().action_record_acceptance()
        order.sudo().action_confirm()
        return self.env['construction.contract'].sudo().search(
            [('sale_order_id', '=', order.id)], limit=1)

    # ------------------------------------------------------------------

    def test_cost_reaches_the_contract(self):
        """The item's estimated cost arrives on the schedule of values."""
        estimate = self._estimate()
        contract = self._contract_from(estimate)
        self.assertTrue(contract, "confirming produced no contract")
        line = contract.boq_line_ids.filtered(lambda l: l.code == 'A/1')
        self.assertEqual(len(line), 1)
        item = estimate.item_ids
        self.assertEqual(line.estimate_item_id, item,
                         "the schedule item does not know its estimate item")
        self.assertAlmostEqual(line.estimated_unit_cost, 12.0, 3)
        self.assertAlmostEqual(line.estimated_quantity, 100.0, 3)
        self.assertAlmostEqual(line.estimated_cost, 1200.0, 3)
        self.assertAlmostEqual(line.amount, 1500.0, 3)
        self.assertAlmostEqual(line.estimated_margin, 300.0, 3)
        self.assertFalse(line.is_quantity_renegotiated)

    def test_markup_on_cost_is_margin_on_sales(self):
        """25% added to cost is 20% of the selling price, and says so."""
        estimate = self._estimate(markup=25.0)
        contract = self._contract_from(estimate)
        line = contract.boq_line_ids.filtered(lambda l: l.code == 'A/1')
        self.assertAlmostEqual(line.estimated_margin_percent, 20.0, 2)
        self.assertAlmostEqual(contract.estimated_margin_percent, 20.0, 2)

    def test_contract_totals_the_estimated_part_only(self):
        """An item nobody estimated is left out of both sides."""
        estimate = self._estimate()

        def add_unestimated(order):
            order.sudo().write({'order_line': [Command.create({
                'name': "بند أُضيف في التفاوض",
                'product_uom_qty': 1.0,
                'price_unit': 500.0,
                'boq_code': 'Z/9',
            })]})

        contract = self._contract_from(estimate, add_unestimated)
        added = contract.boq_line_ids.filtered(lambda l: l.code == 'Z/9')
        self.assertEqual(len(added), 1)
        self.assertFalse(added.estimate_item_id)
        self.assertAlmostEqual(added.estimated_cost, 0.0, 3)
        # the 500 it sells for is not reported as 500 of margin
        self.assertAlmostEqual(added.estimated_margin, 0.0, 3)
        self.assertAlmostEqual(added.estimated_margin_percent, 0.0, 3)
        # and the contract's margin is of the estimated items alone
        self.assertAlmostEqual(contract.estimated_cost_total, 1200.0, 3)
        self.assertAlmostEqual(contract.estimated_margin_total, 300.0, 3)
        self.assertAlmostEqual(contract.estimated_margin_percent, 20.0, 2)

    def test_renegotiated_quantity_is_flagged(self):
        """A quantity cut in the negotiation follows the estimated rate.

        And says that it is no longer the quantity that was estimated: the
        cost is then the estimator's rate extrapolated, not his figure.
        """
        estimate = self._estimate(quantity=100.0)

        def halve(order):
            order.order_line.filtered('estimate_item_id').sudo().write(
                {'product_uom_qty': 60.0})

        contract = self._contract_from(estimate, halve)
        line = contract.boq_line_ids.filtered(lambda l: l.code == 'A/1')
        self.assertAlmostEqual(line.quantity, 60.0, 3)
        self.assertAlmostEqual(line.estimated_quantity, 100.0, 3)
        self.assertAlmostEqual(line.estimated_unit_cost, 12.0, 3)
        self.assertAlmostEqual(line.estimated_cost, 720.0, 3)
        self.assertTrue(line.is_quantity_renegotiated,
                        "the schedule does not say the quantity changed")

    def test_discount_shows_as_lost_margin(self):
        """A rate cut below cost reports a negative margin, not a cheer."""
        estimate = self._estimate(quantity=100.0, unit_cost=12.0, markup=25.0)

        def undercut(order):
            order.order_line.filtered('estimate_item_id').sudo().write(
                {'price_unit': 10.0})

        contract = self._contract_from(estimate, undercut)
        line = contract.boq_line_ids.filtered(lambda l: l.code == 'A/1')
        self.assertAlmostEqual(line.amount, 1000.0, 3)
        self.assertAlmostEqual(line.estimated_cost, 1200.0, 3)
        self.assertAlmostEqual(line.estimated_margin, -200.0, 3)
        self.assertLess(line.estimated_margin_percent, 0.0)
        self.assertLess(contract.estimated_margin_total, 0.0)

    def test_frozen_against_a_later_estimate_change(self):
        """What the contract was signed on does not move afterwards."""
        estimate = self._estimate()
        contract = self._contract_from(estimate)
        line = contract.boq_line_ids.filtered(lambda l: l.code == 'A/1')
        estimate.item_ids.cost_ids.sudo().write({'unit_cost': 30.0})
        line.invalidate_recordset()
        self.assertAlmostEqual(line.estimated_unit_cost, 12.0, 3,
                               "a repriced estimate moved a signed contract")
        self.assertAlmostEqual(line.estimated_cost, 1200.0, 3)

    def test_sections_carry_no_estimate_item(self):
        """A section heading is read, not measured, and is not an item."""
        estimate = self._estimate()
        order = estimate.with_user(self.estimator).action_make_quotation() \
            and estimate.order_id
        sections = order.order_line.filtered(
            lambda l: l.display_type == 'line_section')
        for section in sections:
            self.assertFalse(section.estimate_item_id)

    # ------------------------------------------------------------------
    def test_an_estimate_a_live_contract_is_measured_on_is_not_lost(self):
        """Measured on the live database before this was fixed.

        EST/2026/0081, quoted, its quotation S02756 confirmed as a sale,
        and sixteen contract schedule lines priced from its items. One call
        to action_lost and the register said a tender we had won was lost.
        """
        estimate = self._estimate()
        contract = self._contract_from(estimate)
        priced = contract.boq_line_ids.filtered('estimate_item_id')
        self.assertTrue(priced, "the contract is priced from the estimate")

        estimate.invalidate_recordset()
        blockers = estimate.sudo()._lost_blockers()
        self.assertEqual(len(blockers), 2,
                         "the confirmed order and the priced contract")
        self.assertIn(contract.name, estimate.sudo().lost_blockers or '',
                      "the form names the contract before the press")
        with self.assertRaises(UserError):
            estimate.sudo().action_lost()
        self.assertEqual(estimate.state, 'quoted')

    def test_a_quotation_the_customer_refused_is_lost(self):
        """The case the form used to hide, which is the whole point of it."""
        estimate = self._estimate()
        estimate.with_user(self.estimator).action_make_quotation()
        self.assertEqual(estimate.state, 'quoted')
        self.assertFalse(estimate.sudo()._lost_blockers(),
                         "nothing was won: the quotation is not confirmed")
        estimate.sudo().action_lost()
        self.assertEqual(estimate.state, 'lost')
        self.assertTrue(
            any('خاسر' in (m.body or '') for m in estimate.message_ids),
            "and it is on the record")
