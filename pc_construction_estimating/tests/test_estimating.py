
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestEstimating(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.estimator = cls.env['res.users'].create({
            'name': "مقدِّر الاختبار", 'login': 'test.estimator',
            'group_ids': [(6, 0, [
                cls.env.ref('base.group_user').id,
                cls.env.ref('pc_construction_estimating.group_estimator').id])],
        })
        cls.manager = cls.env['res.users'].create({
            'name': "معتمد الاختبار", 'login': 'test.estimate.approver',
            'group_ids': [(6, 0, [
                cls.env.ref('base.group_user').id,
                cls.env.ref(
                    'pc_construction_estimating.group_estimate_approver').id,
                # offering a price to a customer is a salesperson's act
                cls.env.ref('sales_team.group_sale_salesman').id])],
        })
        cls.customer = cls.env['res.partner'].create({'name': "عميل اختبار"})

    def _estimate(self, **values):
        base = {
            'title': "فيلا اختبار",
            'partner_id': self.customer.id,
            'markup_percent': 25.0,
            'driver_ids': [(0, 0, {
                'code': 'BUILT', 'name': "مسطح البناء", 'value': 960.0})],
        }
        base.update(values)
        return self.env['construction.estimate'].with_user(
            self.estimator).create(base)

    # ------------------------------------------------------------------
    def test_a_driven_quantity_follows_its_driver(self):
        """960 ÷ 16 is sixty tons, and it stays true when 960 changes."""
        estimate = self._estimate()
        driver = estimate.driver_ids[0]
        item = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'code': 'BOQ-003',
            'name': "أعمال الخرسانة المسلحة",
        })
        line = self.env['construction.estimate.cost'].create({
            'item_id': item.id, 'element': 'material',
            'name': "توريد حديد تسليح", 'driver_id': driver.id,
            'coefficient': 1.0, 'divisor': 16.0, 'unit_cost': 210.0,
        })
        self.assertAlmostEqual(line.quantity, 60.0, places=3)
        self.assertAlmostEqual(line.amount, 12600.0, places=3)
        self.assertFalse(line.is_manual_qty)

        # the second villa is priced by changing one number
        driver.value = 1200.0
        line.invalidate_recordset()
        self.assertAlmostEqual(line.quantity, 75.0, places=3)

    def test_a_typed_quantity_is_left_alone(self):
        """A count of doors is not a function of floor area."""
        estimate = self._estimate()
        item = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'name': "أعمال الأبواب"})
        line = self.env['construction.estimate.cost'].create({
            'item_id': item.id, 'element': 'subcontract',
            'name': "أبواب داخلية", 'quantity': 35.0, 'unit_cost': 70.0,
        })
        self.assertTrue(line.is_manual_qty)
        self.assertAlmostEqual(line.amount, 2450.0, places=3)

    def test_waste_is_cost_and_markup_is_on_top_of_it(self):
        estimate = self._estimate()
        item = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'name': "بند", 'quantity': 10.0})
        self.env['construction.estimate.cost'].create({
            'item_id': item.id, 'element': 'material', 'name': "مادة",
            'quantity': 100.0, 'unit_cost': 1.0, 'waste_percent': 5.0,
        })
        item.invalidate_recordset()
        self.assertAlmostEqual(item.cost_subtotal, 105.0, places=3)
        self.assertAlmostEqual(item.sell_subtotal, 131.25, places=3)
        self.assertAlmostEqual(item.unit_rate, 13.125, places=3)
        estimate.invalidate_recordset()
        # 25% on cost is 20% of the selling price, and the estimate says
        # both rather than letting a reader guess which one it means.
        self.assertAlmostEqual(estimate.margin_percent, 20.0, places=3)

    def test_a_provisional_item_carries_no_price(self):
        estimate = self._estimate()
        priced = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'name': "مُسعَّر"})
        self.env['construction.estimate.cost'].create({
            'item_id': priced.id, 'element': 'material', 'name': "مادة",
            'quantity': 1.0, 'unit_cost': 1000.0})
        later = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'name': "يُسعَّر لاحقاً",
            'is_provisional': True})
        self.env['construction.estimate.cost'].create({
            'item_id': later.id, 'element': 'services', 'name': "تدعيم",
            'quantity': 1.0, 'unit_cost': 9999.0})
        estimate.invalidate_recordset()
        self.assertAlmostEqual(estimate.cost_total, 1000.0, places=3)
        self.assertAlmostEqual(estimate.sell_total, 1250.0, places=3)
        self.assertEqual(estimate.provisional_count, 1)

    def test_the_estimator_cannot_approve_their_own_estimate(self):
        estimate = self._estimate()
        item = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'name': "بند"})
        self.env['construction.estimate.cost'].create({
            'item_id': item.id, 'element': 'material', 'name': "مادة",
            'quantity': 1.0, 'unit_cost': 100.0})
        with self.assertRaises(UserError):
            estimate.with_user(self.estimator).action_approve()
        estimate.with_user(self.manager).action_approve()
        self.assertEqual(estimate.state, 'approved')
        self.assertTrue(estimate.name.startswith('EST/'))

    def test_an_estimate_worth_nothing_is_not_approved(self):
        estimate = self._estimate()
        self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'name': "بند بلا تكلفة"})
        with self.assertRaises(UserError):
            estimate.with_user(self.manager).action_approve()

    def test_a_template_prices_the_next_job_from_one_number(self):
        template = self.env['construction.estimate.template'].create({
            'name': "فيلا مفتاح كامل",
            'markup_percent': 25.0,
            'driver_ids': [(0, 0, {
                'code': 'BUILT', 'name': "مسطح البناء",
                'default_value': 960.0})],
            'item_ids': [(0, 0, {
                'code': 'BOQ-003', 'name': "خرسانة",
                'cost_ids': [(0, 0, {
                    'element': 'material', 'name': "حديد",
                    'driver_code': 'BUILT', 'coefficient': 1.0,
                    'divisor': 16.0, 'unit_cost': 210.0})],
            })],
        })
        estimate = self.env['construction.estimate'].with_user(
            self.estimator).create({
                'title': "فيلا ثانية", 'partner_id': self.customer.id,
                'template_id': template.id})
        estimate.action_load_template()
        self.assertEqual(len(estimate.item_ids), 1)
        self.assertAlmostEqual(estimate.cost_total, 12600.0, places=3)

        # one number, and the whole estimate follows it
        estimate.driver_ids.filtered(lambda d: d.code == 'BUILT').value = 480.0
        estimate.invalidate_recordset()
        self.assertAlmostEqual(estimate.cost_total, 6300.0, places=3)

    def test_a_template_is_not_loaded_over_existing_items(self):
        template = self.env['construction.estimate.template'].create({
            'name': "قالب", 'item_ids': [(0, 0, {'name': "بند"})]})
        estimate = self._estimate(template_id=template.id)
        self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'name': "بند مكتوب بيد المقدِّر"})
        with self.assertRaises(UserError):
            estimate.action_load_template()

    def test_the_quotation_carries_the_estimate_s_price(self):
        estimate = self._estimate()
        item = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'code': 'BOQ-001',
            'name': "تجهيز الموقع", 'quantity': 1.0})
        self.env['construction.estimate.cost'].create({
            'item_id': item.id, 'element': 'general', 'name': "حارس",
            'quantity': 18.0, 'unit_cost': 150.0})
        estimate.with_user(self.manager).action_approve()
        estimate.with_user(self.manager).action_make_quotation()
        order = estimate.order_id
        self.assertTrue(order)
        self.assertEqual(estimate.state, 'quoted')
        self.assertAlmostEqual(order.amount_untaxed, estimate.sell_total,
                               places=3)
        with self.assertRaises(UserError):
            estimate.with_user(self.manager).action_make_quotation()

    def test_a_quoted_estimate_does_not_go_back_to_draft(self):
        estimate = self._estimate()
        item = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'name': "بند"})
        self.env['construction.estimate.cost'].create({
            'item_id': item.id, 'element': 'material', 'name': "مادة",
            'quantity': 1.0, 'unit_cost': 100.0})
        estimate.with_user(self.manager).action_approve()
        estimate.with_user(self.manager).action_make_quotation()
        with self.assertRaises(UserError):
            estimate.action_reset()

    def test_the_administrator_can_open_it_and_still_not_self_approve(self):
        """The grant that made the module usable must not undo its rule.

        The groups shipped empty, so every screen refused everybody and the
        module was installed and unusable; the administrator now holds both.
        Holding both is not permission to approve your own price - that is
        checked on the record, against whoever prepared it.
        """
        admin = self.env.ref('base.user_admin')
        self.assertTrue(admin.has_group('pc_construction_estimating.group_estimator'),
                        "the administrator cannot open the estimating screens")
        self.assertTrue(
            admin.has_group('pc_construction_estimating.group_estimate_approver'))
        estimate = self.env['construction.estimate'].with_user(admin).create({
            'title': "فيلا المدير",
            'partner_id': self.customer.id,
            'item_ids': [(0, 0, {
                'code': 'S/1', 'name': "بند",
                'cost_ids': [(0, 0, {
                    'element': 'material', 'name': "مادة",
                    'quantity': 1.0, 'unit_cost': 100.0})],
            })],
        })
        with self.assertRaises(UserError):
            estimate.with_user(admin).action_approve()

    def test_the_breakdown_adds_up_to_the_cost_it_sits_beside(self):
        """The nine elements, and the total they must agree with.

        A provisional item carries no cost yet and is left out of both, so
        the breakdown and the total are on one basis. A breakdown that does
        not add up to the figure next to it is one nobody reads twice.
        """
        estimate = self._estimate()
        item = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'code': 'B/1', 'name': "بند",
            'quantity': 1.0,
            'cost_ids': [
                (0, 0, {'element': 'material', 'name': "مادة",
                        'quantity': 1.0, 'unit_cost': 1000.0}),
                (0, 0, {'element': 'subcontract', 'name': "باطن",
                        'quantity': 1.0, 'unit_cost': 400.0}),
                (0, 0, {'element': 'labour', 'name': "عمالة",
                        'quantity': 2.0, 'unit_cost': 50.0}),
            ],
        })
        self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'code': 'B/2',
            'name': "بند يُسعَّر لاحقاً", 'quantity': 1.0,
            'is_provisional': True,
            'cost_ids': [(0, 0, {'element': 'material', 'name': "لاحقاً",
                                 'quantity': 1.0, 'unit_cost': 9999.0})],
        })
        self.assertAlmostEqual(estimate.cost_material, 1000.0, 3)
        self.assertAlmostEqual(estimate.cost_subcontract, 400.0, 3)
        self.assertAlmostEqual(estimate.cost_labour, 100.0, 3)
        self.assertAlmostEqual(estimate.cost_equipment, 0.0, 3)
        elements = ('material', 'labour', 'equipment', 'tools', 'consumables',
                    'services', 'subcontract', 'general', 'indirect')
        total = sum(estimate[f'cost_{e}'] for e in elements)
        self.assertAlmostEqual(total, estimate.cost_total, 3,
                               "the breakdown does not add up to the total")
        self.assertAlmostEqual(estimate.cost_total, 1500.0, 3)
        # and every line is reachable from the estimate, not only from its item
        self.assertEqual(len(estimate.cost_line_ids), 4)
        self.assertIn(item.cost_ids[0], estimate.cost_line_ids)

    def test_the_item_breakdown_adds_up_to_its_own_cost(self):
        """Each rate's build-up reconciles with the rate, and with the whole.

        Two breakdowns now exist - the estimate's and the item's - and they
        share one helper so they cannot drift apart. The sum of the items'
        elements must equal the estimate's elements, element by element.
        """
        estimate = self._estimate()
        first = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'code': 'C/1', 'name': "خرسانة",
            'quantity': 10.0,
            'cost_ids': [
                (0, 0, {'element': 'material', 'name': "خرسانة",
                        'quantity': 10.0, 'unit_cost': 30.0}),
                (0, 0, {'element': 'subcontract', 'name': "صبّ",
                        'quantity': 10.0, 'unit_cost': 12.0}),
            ],
        })
        second = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'code': 'C/2', 'name': "أصباغ",
            'quantity': 100.0,
            'cost_ids': [(0, 0, {'element': 'subcontract', 'name': "صبغ",
                                 'quantity': 100.0, 'unit_cost': 3.0})],
        })
        self.assertAlmostEqual(first.element_material, 300.0, 3)
        self.assertAlmostEqual(first.element_subcontract, 120.0, 3)
        self.assertAlmostEqual(first.element_labour, 0.0, 3)
        elements = ('material', 'labour', 'equipment', 'tools', 'consumables',
                    'services', 'subcontract', 'general', 'indirect')
        self.assertAlmostEqual(
            sum(first[f'element_{e}'] for e in elements),
            first.cost_subtotal, 3,
            "the item's breakdown does not add up to the item's cost")
        # the two breakdowns agree, element by element
        for e in elements:
            self.assertAlmostEqual(
                first[f'element_{e}'] + second[f'element_{e}'],
                estimate[f'cost_{e}'], 3,
                f"the items and the estimate disagree on {e}")

    def test_a_provisional_item_shows_no_build_up(self):
        """It charges nothing yet, so it shows nothing yet."""
        estimate = self._estimate()
        item = self.env['construction.estimate.item'].create({
            'estimate_id': estimate.id, 'code': 'C/3', 'name': "لاحقاً",
            'quantity': 1.0, 'is_provisional': True,
            'cost_ids': [(0, 0, {'element': 'material', 'name': "مادة",
                                 'quantity': 1.0, 'unit_cost': 500.0})],
        })
        self.assertAlmostEqual(item.cost_subtotal, 0.0, 3)
        self.assertAlmostEqual(item.element_material, 0.0, 3)
