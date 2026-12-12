"""Client material: valued at nothing, and tied to its own job.

Both facts were measured on the database before this module existed. These
tests hold them in place.
"""

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestOwnerMaterials(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.client = cls.env['res.partner'].create({'name': 'OM Client'})
        cls.villa_a = cls.env['project.project'].create({
            'name': 'OM Villa A', 'owner_partner_id': cls.client.id})
        cls.villa_b = cls.env['project.project'].create({
            'name': 'OM Villa B', 'owner_partner_id': cls.client.id})
        cls.marble = cls.env['product.product'].create({
            'name': 'OM Marble', 'type': 'consu', 'is_storable': True,
            'standard_price': 250.0})
        cls.store_a = cls.villa_a.action_prepare_owner_store()
        cls.store_b = cls.villa_b.action_prepare_owner_store()

    def _receive(self, location, qty, owner):
        ptype = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming')], limit=1)
        pick = self.env['stock.picking'].create({
            'picking_type_id': ptype.id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': location.id,
            'owner_id': owner.id if owner else False,
            'move_ids': [Command.create({
                'product_id': self.marble.id, 'product_uom_qty': qty,
                'location_id': self.env.ref(
                    'stock.stock_location_suppliers').id,
                'location_dest_id': location.id})],
        })
        pick.action_confirm()
        pick.action_assign()
        for mv in pick.move_ids:
            mv.quantity = qty
            mv.picked = True
        pick.button_validate()
        return pick

    # --- it is not our stock ------------------------------------------------
    def test_client_material_is_valued_at_nothing(self):
        self._receive(self.store_a, 40.0, self.client)
        quants = self.env['stock.quant'].search([
            ('product_id', '=', self.marble.id),
            ('location_id', '=', self.store_a.id)])
        self.assertTrue(quants)
        self.assertEqual(sum(quants.mapped('value')), 0.0,
                         "the client's material is not the company's asset")
        for q in quants:
            self.assertTrue(q._should_exclude_for_valuation())

    def test_our_own_stock_in_the_same_place_is_still_valued(self):
        self._receive(self.store_a, 10.0, False)
        ours = self.env['stock.quant'].search([
            ('product_id', '=', self.marble.id),
            ('location_id', '=', self.store_a.id),
            ('owner_id', '=', False)])
        self.assertEqual(sum(ours.mapped('value')), 2500.0,
                         "ownership is what excludes it, not the location")

    # --- it belongs to one job ----------------------------------------------
    def test_one_clients_two_jobs_are_kept_apart(self):
        """owner_id is one partner, so it cannot separate two of the same
        client's villas. The location does."""
        self.assertEqual(self.villa_a.owner_partner_id,
                         self.villa_b.owner_partner_id)
        self.assertNotEqual(self.villa_a.owner_material_location_id,
                            self.villa_b.owner_material_location_id)

    def test_material_cannot_drift_to_another_job(self):
        self._receive(self.store_a, 40.0, self.client)
        # this warehouse may not run internal transfers, so the type is
        # made rather than assumed to exist
        warehouse = self.env['stock.warehouse'].search([], limit=1)
        ptype = warehouse.int_type_id or self.env['stock.picking.type'].create({
            'name': 'OM Internal', 'code': 'internal',
            'sequence_code': 'OMINT', 'warehouse_id': warehouse.id,
            'default_location_src_id': self.store_a.id,
            'default_location_dest_id': self.store_b.id})
        move = self.env['stock.picking'].create({
            'picking_type_id': ptype.id,
            'location_id': self.store_a.id,
            'location_dest_id': self.store_b.id,
            'owner_id': self.client.id,
            'move_ids': [Command.create({
                'product_id': self.marble.id, 'product_uom_qty': 10.0,
                'location_id': self.store_a.id,
                'location_dest_id': self.store_b.id})],
        })
        move.action_confirm()
        move.action_assign()
        for mv in move.move_ids:
            mv.quantity = 10.0
            mv.picked = True
        with self.assertRaises(UserError):
            move.button_validate()

    def test_an_authorised_transfer_needs_the_right_and_a_reason(self):
        plain = self.env['res.users'].create({
            'name': 'OM Storeman', 'login': 'om.storeman',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref('stock.group_stock_user').id])]})
        with self.assertRaises(UserError):
            self.env['stock.move.line'].with_user(
                plain).authorise_cross_project_use('needed on B')
        boss = self.env['res.users'].create({
            'name': 'OM Manager', 'login': 'om.manager',
            'group_ids': [Command.set([
                self.env.ref('base.group_user').id,
                self.env.ref('stock.group_stock_manager').id,
                self.env.ref(
                    'pc_construction_owner_materials.'
                    'group_owner_material_authoriser').id])]})
        with self.assertRaises(UserError):
            self.env['stock.move.line'].with_user(
                boss).authorise_cross_project_use('')
        ctx = self.env['stock.move.line'].with_user(
            boss).authorise_cross_project_use('Client agreed in writing, L/77')
        self.assertTrue(ctx['owner_material_authorised'])

    def test_the_store_is_created_without_moving_anything(self):
        villa = self.env['project.project'].create({
            'name': 'OM Villa C', 'owner_partner_id': self.client.id})
        before = self.env['stock.move'].search_count([])
        villa.action_prepare_owner_store()
        self.assertTrue(villa.owner_material_location_id)
        self.assertEqual(self.env['stock.move'].search_count([]), before,
                         "creating the place moves no stock")

    def test_a_store_needs_an_owner_first(self):
        villa = self.env['project.project'].create({'name': 'OM Villa D'})
        with self.assertRaises(UserError):
            villa.action_prepare_owner_store()
