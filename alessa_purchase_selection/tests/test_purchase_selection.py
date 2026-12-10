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
        """The domain on that related field excludes nothing, anywhere.

        It was recorded here as filtering the view and not the value. It
        does neither: measured on a group of two, the form's own read
        returns this order among its alternatives just as Python does.
        """
        a, b, c = self._three_quotations()
        self.assertIn(a.id, a.alternative_po_ids.ids,
                      "standard Odoo's field does include self in Python")
        read = a.web_read({'alternative_po_ids': {'fields': {'name': {}}}})
        self.assertIn(a.id, [r['id'] for r in read[0]['alternative_po_ids']],
                      "and the form is served the same value")
        self.assertEqual(a.alternative_count, 2,
                         "two others, not three")
        self.assertNotIn(a.id, a._other_quotations().ids)
        self.assertNotIn(a.id, a.other_quotation_ids.ids,
                         "the field the comparison list reads")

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

    # --- what the screen says, and what the buttons then do ----------------
    def test_a_quotation_left_alone_in_a_group_is_not_deadlocked(self):
        """Three sent, two vendors never answered, their drafts deleted.

        Confirm gated on alternative_po_ids, which still held this order
        itself, so it refused an undecided comparison; Choose refused a
        comparison with nothing to compare. The order could not be taken
        forward at all, and nothing on the form explained why.
        """
        lone = self._rfq(self.vendors[0], 100.0)
        self.env['purchase.order.group'].create({
            'order_ids': [Command.set(lone.ids)]})
        lone.invalidate_recordset()
        self.assertTrue(lone.alternative_po_ids,
                        "the group leaves the field holding this order")
        self.assertFalse(lone.other_quotation_ids,
                         "but there is nothing to compare it with")
        self.assertFalse(lone.can_choose, "so no choice is offered")
        self.assertFalse(lone.is_comparison, "and no comparison is claimed")
        lone.button_confirm()
        self.assertEqual(lone.state, 'purchase',
                         "a lone quotation goes forward like any other")

    def test_the_form_names_the_blockers_the_refusal_raises(self):
        """Asserted against the helper, not against English.

        These databases run in Arabic, so the banner and the error box both
        come back translated. Comparing them with each other - and with the
        list both are built from - is what the claim actually is: the screen
        says what the refusal will say.
        """
        a, b, c = self._three_quotations()
        self.assertTrue(a.can_choose)
        blockers = a._selection_blockers()
        self.assertEqual(len(blockers), 1, "the reason is missing")
        for blocker in blockers:
            self.assertIn(blocker, a.selection_blockers or '',
                          "the form names it before the press")
        with self.assertRaises(UserError) as caught:
            a.action_select_quotation()
        for blocker in blockers:
            self.assertIn(blocker, str(caught.exception),
                          "and the refusal says the same thing")
        a.selection_reason = "Only vendor who could deliver before the pour"
        a.invalidate_recordset()
        self.assertFalse(a._selection_blockers(),
                         "nothing stands in the way now")
        self.assertNotIn("<ul>", a.selection_blockers or '',
                         "no blocker list left on the banner")
        self.assertTrue(a.selection_blockers,
                        "but it still says the choice is unrecorded")
        a.action_select_quotation()
        self.assertTrue(a.is_selected)

    def test_a_committed_alternative_is_named_before_the_press(self):
        """The one blocker no amount of typing clears."""
        a, b, c = self._three_quotations()
        b.selection_reason = "Cheapest"
        b.action_select_quotation()
        self._confirm_keeping_alternatives(b)
        a.selection_reason = "Changed our minds"
        a.invalidate_recordset()
        self.assertIn(b.name, a.selection_blockers or '',
                      "the form names the committed order, not the error box")

    def test_an_order_outside_a_comparison_says_nothing(self):
        lone = self._rfq(self.vendors[0], 100.0)
        self.assertFalse(lone.can_choose)
        self.assertFalse(lone.selection_blockers,
                         "no banner on an ordinary purchase order")

    def test_the_banner_clears_once_the_choice_is_made(self):
        a, b, c = self._three_quotations()
        a.selection_reason = "Delivery"
        a.action_select_quotation()
        a.invalidate_recordset()
        self.assertFalse(a.can_choose, "there is nothing left to choose")
        self.assertFalse(a.selection_blockers)
