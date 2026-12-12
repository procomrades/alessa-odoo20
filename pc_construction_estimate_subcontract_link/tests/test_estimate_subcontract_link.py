from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestEstimateSubcontractLink(TransactionCase):
    """A subcontractor's claim, read against what his trade was priced at."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.project = cls.env['project.project'].create({'name': "فيلا اختبار"})
        cls.vendor = cls.env['res.partner'].create({
            'name': "مقاول الطابوق", 'supplier_rank': 1})
        cls.other_vendor = cls.env['res.partner'].create({
            'name': "مقاول الأصباغ", 'supplier_rank': 1})
        cls.customer = cls.env['res.partner'].create({'name': "عميل"})

    def _estimate(self, sub_amount=4800.0, quantity=400.0, material=1200.0):
        """One item: 400 m2 of block, part let out, part our own material."""
        estimate = self.env['construction.estimate'].create({
            'partner_id': self.customer.id,
            'markup_percent': 25.0,
            'item_ids': [Command.create({
                'code': 'A/1',
                'name': "أعمال الطابوق",
                'quantity': quantity,
                'cost_ids': [
                    Command.create({
                        'element': 'subcontract',
                        'name': "بناء الطابوق بالمقاولة",
                        'partner_id': self.vendor.id,
                        'quantity': 1.0, 'unit_cost': sub_amount,
                    }),
                    Command.create({
                        'element': 'material',
                        'name': "طابوق",
                        'quantity': 1.0, 'unit_cost': material,
                    }),
                ],
            })],
        })
        estimate.action_approve()
        return estimate

    def _subcontract(self, estimate, partner=None, load=True):
        sub = self.env['construction.subcontract'].create({
            'title': "أعمال الطابوق",
            'project_id': self.project.id,
            'partner_id': (partner or self.vendor).id,
            'estimate_id': estimate.id,
        })
        if load:
            sub.action_load_from_estimate()
        return sub

    def _certificate(self, sub, measured):
        cert = self.env['construction.subcontract.certificate'].create({
            'subcontract_id': sub.id,
        })
        cert.action_load_boq()
        for line in cert.line_ids:
            line.cumulative_qty = measured
        return cert

    # ------------------------------------------------------------------

    def test_loading_carries_the_allowance(self):
        """Only the items that let work out, at the price they were let at."""
        estimate = self._estimate(sub_amount=4800.0, quantity=400.0)
        sub = self._subcontract(estimate)
        self.assertEqual(len(sub.boq_line_ids), 1,
                         "the material-only cost became a subcontract line")
        line = sub.boq_line_ids
        self.assertEqual(line.code, 'A/1')
        self.assertAlmostEqual(line.quantity, 400.0, 3)
        self.assertAlmostEqual(line.estimated_unit_cost, 12.0, 3)
        self.assertAlmostEqual(line.estimated_cost, 4800.0, 3)
        self.assertAlmostEqual(line.amount, 4800.0, 3)
        self.assertAlmostEqual(line.estimated_variance, 0.0, 3)
        self.assertAlmostEqual(sub.allowance_total, 4800.0, 3)

    def test_a_rate_negotiated_down_shows_as_money_saved(self):
        estimate = self._estimate(sub_amount=4800.0, quantity=400.0)
        sub = self._subcontract(estimate)
        sub.boq_line_ids.rate = 10.0
        self.assertAlmostEqual(sub.boq_line_ids.amount, 4000.0, 3)
        self.assertAlmostEqual(sub.boq_line_ids.estimated_variance, 800.0, 3)
        self.assertAlmostEqual(sub.allowance_variance, 800.0, 3)
        self.assertGreater(sub.allowance_variance_percent, 0.0)

    def test_a_rate_negotiated_up_shows_as_an_overrun(self):
        estimate = self._estimate(sub_amount=4800.0, quantity=400.0)
        sub = self._subcontract(estimate)
        sub.boq_line_ids.rate = 15.0
        self.assertAlmostEqual(sub.boq_line_ids.estimated_variance, -1200.0, 3)
        self.assertLess(sub.allowance_variance, 0.0)

    def test_the_certificate_carries_the_allowance_for_what_is_measured(self):
        """40% built is asked about at 40% of the allowance, not all of it."""
        estimate = self._estimate(sub_amount=4800.0, quantity=400.0)
        sub = self._subcontract(estimate)
        sub.action_open()
        cert = self._certificate(sub, measured=160.0)
        line = cert.line_ids
        self.assertAlmostEqual(line.cumulative_amount, 1920.0, 3)
        self.assertAlmostEqual(line.estimated_cost, 1920.0, 3)
        self.assertAlmostEqual(line.estimated_variance, 0.0, 3)
        self.assertAlmostEqual(cert.estimated_cost, 1920.0, 3)
        self.assertFalse(cert.is_over_allowance)

    def test_the_certificate_says_when_the_trade_is_over_its_allowance(self):
        estimate = self._estimate(sub_amount=4800.0, quantity=400.0)
        sub = self._subcontract(estimate)
        sub.boq_line_ids.rate = 15.0
        sub.action_open()
        cert = self._certificate(sub, measured=160.0)
        self.assertAlmostEqual(cert.line_ids.cumulative_amount, 2400.0, 3)
        self.assertAlmostEqual(cert.estimated_cost, 1920.0, 3)
        self.assertAlmostEqual(cert.estimated_variance, -480.0, 3)
        self.assertTrue(cert.is_over_allowance,
                        "a trade 25% over its allowance did not say so")
        self.assertAlmostEqual(cert.estimated_variance_percent, -25.0, 2)

    def test_a_line_with_no_allowance_makes_no_claim(self):
        """Work added later is not reported as a total overrun."""
        estimate = self._estimate()
        sub = self._subcontract(estimate)
        sub.boq_line_ids = [Command.create({
            'code': 'X/1', 'name': "عمل أُضيف", 'quantity': 1.0,
            'rate': 900.0})]
        added = sub.boq_line_ids.filtered(lambda l: l.code == 'X/1')
        self.assertAlmostEqual(added.estimated_cost, 0.0, 3)
        self.assertAlmostEqual(added.estimated_variance, 0.0, 3)
        # and it is left out of the subcontract's comparison entirely
        self.assertAlmostEqual(sub.allowance_total, 4800.0, 3)
        self.assertAlmostEqual(sub.allowance_variance, 0.0, 3)

    def test_one_allowance_cannot_be_spent_twice(self):
        """A trade split between two subcontractors shares its allowance."""
        estimate = self._estimate()
        first = self._subcontract(estimate)
        second = self.env['construction.subcontract'].create({
            'title': "نفس الأعمال، مقاول آخر",
            'project_id': self.project.id,
            'partner_id': self.other_vendor.id,
            'estimate_id': estimate.id,
        })
        with self.assertRaises(ValidationError):
            second.action_load_from_estimate()
        # stated shares are accepted
        first.boq_line_ids.estimate_share_percent = 60.0
        second.boq_line_ids = [Command.create({
            'code': 'A/1', 'name': "النصف الآخر", 'quantity': 400.0,
            'rate': 12.0, 'estimate_item_id': estimate.item_ids.id,
            'estimated_unit_cost': 12.0, 'estimated_quantity': 400.0,
            'estimate_share_percent': 40.0})]
        self.assertAlmostEqual(first.allowance_total, 2880.0, 3)
        self.assertAlmostEqual(second.allowance_total, 1920.0, 3)
        self.assertAlmostEqual(
            first.allowance_total + second.allowance_total, 4800.0, 3)

    def test_loading_twice_is_refused(self):
        estimate = self._estimate()
        sub = self._subcontract(estimate)
        with self.assertRaises(UserError):
            sub.action_load_from_estimate()

    def test_an_estimate_that_lets_nothing_out_is_refused(self):
        estimate = self.env['construction.estimate'].create({
            'partner_id': self.customer.id,
            'item_ids': [Command.create({
                'code': 'M/1', 'name': "مواد فقط", 'quantity': 1.0,
                'cost_ids': [Command.create({
                    'element': 'material', 'name': "حديد",
                    'quantity': 1.0, 'unit_cost': 500.0})],
            })],
        })
        estimate.action_approve()
        sub = self._subcontract(estimate, load=False)
        with self.assertRaises(UserError):
            sub.action_load_from_estimate()

    def test_a_posted_certificate_keeps_its_comparison(self):
        """The document he was paid against does not re-value itself."""
        estimate = self._estimate(sub_amount=4800.0, quantity=400.0)
        sub = self._subcontract(estimate)
        sub.action_open()
        cert = self._certificate(sub, measured=160.0)
        frozen = cert.estimated_cost
        self.assertAlmostEqual(frozen, 1920.0, 3)
        cert.state = 'posted'
        sub.boq_line_ids.estimated_unit_cost = 30.0
        cert.invalidate_recordset()
        self.assertAlmostEqual(cert.estimated_cost, frozen, 3,
                               "a posted certificate re-valued itself")
