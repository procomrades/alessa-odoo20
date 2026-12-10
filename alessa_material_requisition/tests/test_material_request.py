"""The two failures this module exists to prevent, plus the ordinary path.

Both come from operational testing of a comparable Kuwaiti implementation:

* an approved request ended in a dead end - no purchase order, no link, no
  quantity tracking, and the buyer re-keyed everything;
* one ordinary employee raised a request and approved it through all three
  levels himself, which made the approval chain decorative.
"""
from datetime import timedelta

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestMaterialRequest(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.context_today(cls.env['material.request'])
        cls.project = cls.env['project.project'].create({'name': 'Site A - test'})
        cls.vendor = cls.env['res.partner'].create(
            {'name': 'Vendor - test', 'supplier_rank': 1})
        cls.vendor2 = cls.env['res.partner'].create(
            {'name': 'Vendor 2 - test', 'supplier_rank': 1})
        cls.steel = cls.env['product.product'].create({
            'name': 'Rebar 16mm - test', 'type': 'consu', 'is_storable': True})
        cls.cement = cls.env['product.product'].create({
            'name': 'Cement - test', 'type': 'consu', 'is_storable': True})

        def user(login, *groups):
            return cls.env['res.users'].create({
                'name': login, 'login': login,
                'group_ids': [Command.set(
                    [cls.env.ref('base.group_user').id]
                    + [cls.env.ref(g).id for g in groups])],
            })

        base = 'alessa_material_requisition.'
        cls.storekeeper = user('storekeeper.test', base + 'group_material_request_user')
        cls.engineer = user('engineer.test', base + 'group_material_request_engineer')
        cls.manager = user('pmanager.test', base + 'group_material_request_manager')
        cls.buyer = user('buyer.test', base + 'group_material_request_procurement',
                         'purchase.group_purchase_user')

    def _request(self, user=None, **kw):
        values = {
            'project_id': self.project.id,
            'site_name': 'Block B',
            'date_required': self.today + timedelta(days=7),
            'line_ids': [
                Command.create({'product_id': self.steel.id, 'product_qty': 20}),
                Command.create({'product_id': self.cement.id, 'product_qty': 50}),
            ],
        }
        values.update(kw)
        model = self.env['material.request']
        if user:
            model = model.with_user(user)
            values.setdefault('requested_by_id', user.id)
        return model.create(values)

    def _approve_all(self, req):
        req.with_user(self.engineer).action_approve_engineer()
        req.with_user(self.manager).action_approve_manager()
        req.with_user(self.buyer).action_approve_procurement()

    # ------------------------------------------------------------------
    # failure 1: the approval chain was decorative
    # ------------------------------------------------------------------
    def test_requester_cannot_approve_their_own_request(self):
        req = self._request(user=self.engineer)
        req.with_user(self.engineer).action_submit()
        with self.assertRaises(UserError):
            req.with_user(self.engineer).action_approve_engineer()

    def test_one_person_cannot_hold_two_approval_levels(self):
        """The exact scenario from the audit, with a user who holds every group."""
        omni = self.env['res.users'].create({
            'name': 'omni.test', 'login': 'omni.test',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref('alessa_material_requisition.group_material_request_engineer').id,
                self.env.ref('alessa_material_requisition.group_material_request_manager').id,
                self.env.ref('alessa_material_requisition.group_material_request_procurement').id,
            ])],
        })
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        req.with_user(omni).action_approve_engineer()
        self.assertEqual(req.state, 'manager')
        with self.assertRaises(UserError):
            req.with_user(omni).action_approve_manager()

    def test_approval_requires_the_right_group(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        with self.assertRaises(UserError):
            req.with_user(self.storekeeper).action_approve_engineer()

    def test_three_different_people_walk_it_through(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self.assertNotEqual(req.name, 'New')
        self._approve_all(req)
        self.assertEqual(req.state, 'approved')
        self.assertEqual(req.engineer_uid, self.engineer)
        self.assertEqual(req.manager_uid, self.manager)
        self.assertEqual(req.procurement_uid, self.buyer)

    def test_rejection_needs_a_reason(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        with self.assertRaises(UserError):
            req.action_reject()
        req.rejection_reason = 'Already in stock on site.'
        req.action_reject()
        self.assertEqual(req.state, 'rejected')

    # ------------------------------------------------------------------
    # failure 2: approval led nowhere
    # ------------------------------------------------------------------
    def test_approved_request_becomes_a_linked_purchase_order(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        self.assertEqual(req.fulfilment_status, 'pending')

        wizard = self.env['material.request.rfq'].with_context(
            default_request_id=req.id).create({'partner_id': self.vendor.id})
        self.assertEqual(len(wizard.line_ids), 2)
        wizard.action_create()

        req.invalidate_recordset()
        self.assertEqual(req.purchase_order_count, 1,
                         "Approval must produce a purchase order, not a dead end.")
        order = req.sudo().purchase_order_ids
        self.assertEqual(order.material_request_id, req)
        # every order line points back at the request line it serves
        for line in order.sudo().order_line:
            self.assertTrue(line.material_request_line_id)
            self.assertEqual(line.material_request_line_id.request_id, req)
        self.assertEqual(req.fulfilment_status, 'ordered')
        self.assertAlmostEqual(req.qty_ordered, 70.0, places=2)

    def test_quantities_are_tracked_against_the_request(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        steel_line = req.line_ids.filtered(lambda l: l.product_id == self.steel)

        wizard = self.env['material.request.rfq'].with_context(
            default_request_id=req.id).create({'partner_id': self.vendor.id})
        # order only part of the steel
        wizard.line_ids.filtered(
            lambda l: l.product_id == self.steel).product_qty = 12.0
        wizard.line_ids.filtered(
            lambda l: l.product_id == self.cement).product_qty = 0.0
        wizard.action_create()

        req.invalidate_recordset()
        self.assertAlmostEqual(steel_line.qty_ordered, 12.0, places=2)
        self.assertAlmostEqual(steel_line.qty_outstanding, 8.0, places=2)
        self.assertEqual(req.fulfilment_status, 'partial',
                         "A partly served request must stay visible as such.")

        # the rest can still be ordered, from a second vendor
        wizard2 = self.env['material.request.rfq'].with_context(
            default_request_id=req.id).create({'partner_id': self.vendor2.id})
        self.assertAlmostEqual(
            wizard2.line_ids.filtered(
                lambda l: l.product_id == self.steel).product_qty, 8.0, places=2,
            msg="The wizard must offer only what is still outstanding.")

    def test_one_request_can_be_split_across_vendors(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        wizard = self.env['material.request.rfq'].with_context(
            default_request_id=req.id).create({})
        wizard.line_ids.filtered(
            lambda l: l.product_id == self.steel).partner_id = self.vendor
        wizard.line_ids.filtered(
            lambda l: l.product_id == self.cement).partner_id = self.vendor2
        wizard.action_create()
        req.invalidate_recordset()
        self.assertEqual(req.purchase_order_count, 2)
        self.assertEqual(set(req.sudo().purchase_order_ids.mapped('partner_id')),
                         {self.vendor, self.vendor2})

    def test_rfq_refuses_a_line_with_no_vendor(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        wizard = self.env['material.request.rfq'].with_context(
            default_request_id=req.id).create({})
        wizard.line_ids.partner_id = False
        with self.assertRaises(UserError):
            wizard.action_create()

    def test_cannot_raise_an_rfq_before_approval(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        with self.assertRaises(UserError):
            req.action_create_rfq()

    def test_receipts_are_routed_to_the_requesting_site(self):
        site = self.env['stock.location'].create({
            'name': 'Site A store', 'usage': 'internal',
            'location_id': self.env.ref('stock.stock_location_stock').id})
        req = self._request(user=self.storekeeper, location_dest_id=site.id)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        self.env['material.request.rfq'].with_context(
            default_request_id=req.id).create(
                {'partner_id': self.vendor.id}).action_create()
        order = req.sudo().purchase_order_ids
        self.assertEqual(order._get_destination_location(), site.id)

    # ------------------------------------------------------------------
    def test_overdue_requests_are_flagged_and_chased(self):
        late = self._request(user=self.storekeeper,
                             date_request=self.today - timedelta(days=10),
                             date_required=self.today - timedelta(days=3))
        late.with_user(self.storekeeper).action_submit()
        self.assertTrue(late.is_late)
        self.assertIn(late, self.env['material.request'].search(
            [('is_late', '=', True)]))
        self.env['material.request']._cron_check_late()
        self.assertEqual(self.env['mail.activity'].search_count([
            ('res_model', '=', 'material.request'), ('res_id', '=', late.id)]), 1)
        # re-running must not pile up duplicates
        self.env['material.request']._cron_check_late()
        self.assertEqual(self.env['mail.activity'].search_count([
            ('res_model', '=', 'material.request'), ('res_id', '=', late.id)]), 1)

    def test_required_date_cannot_precede_the_request_date(self):
        with self.assertRaises(ValidationError):
            self._request(date_required=self.today - timedelta(days=1),
                          date_request=self.today)

    def test_empty_request_cannot_be_submitted(self):
        req = self.env['material.request'].create({
            'project_id': self.project.id,
            'date_required': self.today + timedelta(days=3),
        })
        with self.assertRaises(UserError):
            req.action_submit()

    def test_cannot_cancel_once_an_order_is_confirmed(self):
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        self.env['material.request.rfq'].with_context(
            default_request_id=req.id).create(
                {'partner_id': self.vendor.id}).action_create()
        req.sudo().purchase_order_ids.button_confirm()
        req.invalidate_recordset()
        with self.assertRaises(UserError):
            req.action_cancel()

    def test_the_administrator_can_open_it_and_not_walk_the_chain(self):
        """The grant that made the module usable must not undo its chain.

        All four groups shipped empty and nothing else grants
        material.request, so no user in the system - the administrator
        included - could open a single requisition. He now holds all four
        levels, which is not permission to approve his own request nor to
        approve twice: that is checked on the record, against who raised it
        and who has already signed.
        """
        admin = self.env.ref('base.user_admin')
        for xmlid in ('group_material_request_user',
                      'group_material_request_engineer',
                      'group_material_request_manager',
                      'group_material_request_procurement'):
            self.assertTrue(
                admin.has_group(f'alessa_material_requisition.{xmlid}'),
                f"the administrator cannot open the module: {xmlid}")

        request = self._request(user=admin)
        request.with_user(admin).action_submit()
        with self.assertRaises(UserError):
            request.with_user(admin).action_approve_engineer()

    # ------------------------------------------------------------------
    # failure 4: the chain was erasable by the person it checks
    # ------------------------------------------------------------------
    def test_the_storekeeper_cannot_wipe_a_full_approval(self):
        """Reset to Draft had no guard at all.

        No state check, no right, no record. The storekeeper who raises a
        requisition could take one the engineer, the project manager and
        procurement had all signed, press this, and the three stamps were
        gone - then edit the quantities and send it round again. The chain
        that exists to check him was erasable by him.
        """
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        self.assertEqual(req.state, 'approved')
        with self.assertRaises(UserError):
            req.with_user(self.storekeeper).action_reset_draft()
        self.assertEqual(req.state, 'approved')
        self.assertTrue(req.engineer_uid and req.manager_uid
                        and req.procurement_uid,
                        "the approval stamps were cleared")

    def test_unwinding_a_full_approval_is_recorded(self):
        """Procurement may unwind it, and what was cleared is written down."""
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        before = len(req.message_ids)
        req.with_user(self.buyer).action_reset_draft()
        self.assertEqual(req.state, 'draft')
        self.assertFalse(req.engineer_uid)
        self.assertGreater(len(req.message_ids), before,
                           "the reset left no trace in the chatter")
        body = req.message_ids[0].body
        for name in (self.engineer.display_name, self.manager.display_name,
                     self.buyer.display_name):
            self.assertIn(name, body,
                          "the note does not name the approvals it cleared")

    def test_an_in_flight_request_still_goes_back_for_correction(self):
        """The ordinary loop is untouched: nothing is approved to protect."""
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self.assertEqual(req.state, 'engineer')
        req.with_user(self.storekeeper).action_reset_draft()
        self.assertEqual(req.state, 'draft')

    def test_the_count_that_refuses_a_cancel_is_the_one_shown(self):
        """Only confirmed orders refuse it; quotations refuse nothing."""
        req = self._request(user=self.storekeeper)
        req.with_user(self.storekeeper).action_submit()
        self._approve_all(req)
        order = self.env['purchase.order'].create({
            'partner_id': self.vendor.id,
            'order_line': [Command.create({
                'product_id': self.steel.id, 'product_qty': 5,
                'price_unit': 10.0,
                'material_request_line_id': req.line_ids[0].id,
            })],
        })
        req.invalidate_recordset()
        self.assertEqual(req.purchase_order_count, 1)
        self.assertEqual(req.confirmed_order_count, 0,
                         "a quotation was counted as a block")
        order.button_confirm()
        req.invalidate_recordset()
        self.assertEqual(req.confirmed_order_count, 1)
        with self.assertRaises(UserError):
            req.with_user(self.buyer).action_cancel()
        with self.assertRaises(UserError):
            req.with_user(self.buyer).action_reset_draft()
