"""Choosing a quotation is a recorded decision, and not a confirmation.

What Odoo already does is not retested here: purchase_alternative's own
suite covers the comparison and the clearing. These tests cover what was
added - the reason, the person, the moment, and the two things the brief
asked be kept apart.
"""

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPurchaseSelection(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env['product.product'].create({
            'name': 'SEL Rebar 16mm', 'type': 'consu', 'is_storable': True,
            'standard_price': 100.0, 'purchase_method': 'receive'})
        cls.vendors = cls.env['res.partner'].create([
            {'name': 'SEL Vendor A'}, {'name': 'SEL Vendor B'},
            {'name': 'SEL Vendor C'}])

    def _confirm_keeping_alternatives(self, order):
        """Confirm through Odoo's own warning, which is how a person does it.

        Standard purchase_alternative answers button_confirm with a dialog
        offering to keep or cancel the other quotations, so nothing is
        cancelled without somebody saying so. Driving that dialog here keeps
        the test honest about what actually happens on screen.
        """
        action = order.button_confirm()
        self.assertIsInstance(action, dict,
                             "Odoo asks about the alternatives first")
        self.assertEqual(action['res_model'], 'purchase.alternative.warning')
        wizard = self.env['purchase.alternative.warning'].with_context(
            **action['context']).create({})
        wizard.action_keep_alternatives()
        return order

    def _rfq(self, vendor, price):
        return self.env['purchase.order'].create({
            'partner_id': vendor.id,
            'order_line': [Command.create({
                'product_id': self.product.id,
                'product_qty': 100.0, 'price_unit': price})],
        })

    def _three_quotations(self):
        a = self._rfq(self.vendors[0], 100.0)
        b = self._rfq(self.vendors[1], 92.0)
        c = self._rfq(self.vendors[2], 97.0)
        group = self.env['purchase.order.group'].create({
            'order_ids': [Command.set((a | b | c).ids)]})
        self.assertTrue(group)
        return a, b, c

    # --- the decision is recorded ------------------------------------------
    def test_the_alternatives_exclude_the_order_itself(self):
        """A domain on a related field filters the view, not the value."""
        a, b, c = self._three_quotations()
        self.assertIn(a.id, a.alternative_po_ids.ids,
                      "standard Odoo's field does include self in Python")
        self.assertEqual(a.alternative_count, 2,
                         "two others, not three")
        self.assertNotIn(a.id, a._other_quotations().ids)

    def test_a_choice_needs_a_reason(self):
        a, b, c = self._three_quotations()
        with self.assertRaises(UserError):
            a.action_select_quotation()
        a.selection_reason = (
            "Dearer than B by 800, but the only one that could deliver "
            "before the slab pour.")
        a.action_select_quotation()
        self.assertTrue(a.is_selected)
        self.assertEqual(a.selected_uid, self.env.user)
        self.assertTrue(a.selected_on)

    def test_the_reason_is_on_the_record_afterwards(self):
        a, b, c = self._three_quotations()
        a.selection_reason = "Delivery before the pour"
        a.action_select_quotation()
        self.assertTrue(any("Delivery before the pour" in (m.body or '')
                            for m in a.message_ids),
                        "the file answers why without the person who decided")

    def test_a_single_quotation_is_not_a_comparison(self):
        lone = self._rfq(self.vendors[0], 100.0)
        lone.selection_reason = "Only quote"
        with self.assertRaises(UserError):
            lone.action_select_quotation()

    # --- choosing is not confirming ----------------------------------------
    def test_choosing_does_not_confirm_the_order(self):
        a, b, c = self._three_quotations()
        a.selection_reason = "Best terms"
        a.action_select_quotation()
        self.assertEqual(a.state, 'draft',
                         "choosing says what we want; confirming commits it")

    def test_choosing_clears_the_others_without_cancelling_them(self):
        a, b, c = self._three_quotations()
        a.selection_reason = "Best terms"
        a.action_select_quotation()
        a.invalidate_recordset()
        self.assertEqual(sum(a.order_line.mapped('product_qty')), 100.0,
                         "the CHOSEN quotation keeps its quantity: clearing "
                         "its own lines left the chosen order worth nothing, "
                         "because alternative_po_ids includes self in Python")
        self.assertEqual(sum((b | c).order_line.mapped('product_qty')), 0.0,
                         "the alternatives are cleared")
        for other in (b, c):
            self.assertNotEqual(other.state, 'cancel',
                                "cleared is not cancelled: the quotation is "
                                "still on file with its prices")

    def test_a_comparison_cannot_be_settled_by_confirming(self):
        a, b, c = self._three_quotations()
        with self.assertRaises(UserError):
            a.button_confirm()
        self.assertEqual(a.state, 'draft')

    def test_an_ordinary_order_confirms_as_before(self):
        lone = self._rfq(self.vendors[0], 100.0)
        lone.button_confirm()
        self.assertEqual(lone.state, 'purchase',
                         "an order with no alternatives is untouched by this")

    # --- a live order is never overridden ----------------------------------
    def test_a_confirmed_alternative_is_not_undone(self):
        a, b, c = self._three_quotations()
        b.selection_reason = "Cheapest"
        b.action_select_quotation()
        self._confirm_keeping_alternatives(b)
        self.assertEqual(b.state, 'purchase')
        a.selection_reason = "Changed our minds"
        with self.assertRaises(UserError):
            a.action_select_quotation()
        self.assertEqual(b.state, 'purchase',
                         "a committed order is settled with the vendor, not "
                         "undone by a later choice")

    def test_the_choice_is_not_edited_after_it_is_made(self):
        a, b, c = self._three_quotations()
        a.selection_reason = "Delivery"
        a.action_select_quotation()
        with self.assertRaises(UserError):
            a.action_select_quotation()
