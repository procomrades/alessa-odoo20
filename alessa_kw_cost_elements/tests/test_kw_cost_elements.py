"""Seeding the mapping from the Kuwaiti chart.

What is tested is the seeding, not the breakdown: that the nine direct-cost
accounts of alessa_kw_base reach the cost elements a node reports, that
running it again changes nothing, and - the one that matters on an upgrade
- that it does not overwrite a company that has moved an account.
"""
from odoo.tests import TransactionCase, tagged

from odoo.addons.alessa_kw_cost_elements.models.cost_element import (
    ELEMENT_ACCOUNTS)


@tagged('post_install', '-at_install')
class TestKwCostElements(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.Element = cls.env['construction.cost.element']

    def _mapping(self):
        return {
            row.element: row.account_id
            for row in self.Element.search(
                [('company_id', '=', self.company.id)])
        }

    def test_all_nine_elements_are_mapped(self):
        """Installed by post_init_hook; asserted here against the chart."""
        mapping = self._mapping()
        self.assertEqual(set(mapping), set(ELEMENT_ACCOUNTS))
        for element, code in ELEMENT_ACCOUNTS.items():
            self.assertEqual(
                mapping[element].with_company(self.company).code, code,
                "%s should point at %s" % (element, code))

    def test_material_and_subcontract_point_where_the_chart_says(self):
        """The two the cost node reports as fields of their own."""
        mapping = self._mapping()
        self.assertEqual(
            mapping['material'].with_company(self.company).code, '510201')
        self.assertEqual(
            mapping['subcontract'].with_company(self.company).code, '510207')

    def test_seeding_again_adds_nothing(self):
        before = self.Element.search_count(
            [('company_id', '=', self.company.id)])
        self.Element._seed_kuwait_chart(self.company)
        self.assertEqual(
            self.Element.search_count([('company_id', '=', self.company.id)]),
            before)

    def test_seeding_does_not_overwrite_a_company_that_moved_an_account(self):
        """The one that matters on an upgrade. A company that has put its
        materials somewhere else has made a decision, and an upgrade that
        quietly put it back is a bug nobody finds until a month's figures
        are wrong."""
        moved = self.env['account.account'].create({
            'code': '510299', 'name': 'Materials, our own account',
            'account_type': 'expense_direct_cost'})
        row = self.Element.search([('company_id', '=', self.company.id),
                                   ('element', '=', 'material')])
        row.account_id = moved
        self.Element._seed_kuwait_chart(self.company)
        row.invalidate_recordset()
        self.assertEqual(row.account_id, moved)

    def test_labour_and_equipment_are_mapped_too(self):
        """Even though a timesheet and a plant sheet are classified by
        their own marker first: a labour or hire cost that arrives by
        journal entry instead - a payroll posting, an invoice keyed by hand
        - then lands in the right bucket rather than in unclassified."""
        mapping = self._mapping()
        self.assertEqual(
            mapping['labour'].with_company(self.company).code, '510202')
        self.assertEqual(
            mapping['equipment'].with_company(self.company).code, '510203')
