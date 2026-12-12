"""Seed the cost-element mapping from the Kuwaiti chart.

The nine direct-cost accounts of pc_kw_base, in the order
pc_construction_estimating prices them. Keyed by account code rather than by XML id
because the chart is loaded per company from a template: the accounts are
real records in each company's own chart, and the template's ids point at
the template, not at them.
"""
from odoo import api, models

# element -> the chart's account code. 510202 and 510203 are in the list
# even though a timesheet and a plant sheet are classified by their own
# marker before any account is read: a labour or equipment cost that
# arrives by journal entry instead - a payroll posting, a hire invoice
# keyed by hand - then lands in the right bucket rather than in
# "unclassified".
ELEMENT_ACCOUNTS = {
    'material': '510201',
    'labour': '510202',
    'equipment': '510203',
    'tools': '510204',
    'consumables': '510205',
    'services': '510206',
    'subcontract': '510207',
    'general': '510208',
    'indirect': '510209',
}


class ConstructionCostElement(models.Model):
    _inherit = 'construction.cost.element'

    @api.model
    def _seed_kuwait_chart(self, companies=None):
        """Write the mapping for each company that has the chart loaded.

        Idempotent, and it does not overwrite. A company that has moved its
        materials to another account has made a decision, and an upgrade
        that quietly put it back would be the kind of bug nobody finds
        until a month's figures are wrong.
        """
        companies = companies or self.env['res.company'].sudo().search([])
        Account = self.env['account.account'].sudo()
        created = self.browse()
        for company in companies:
            have = set(self.sudo().search(
                [('company_id', '=', company.id)]).mapped('element'))
            values = []
            for element, code in ELEMENT_ACCOUNTS.items():
                if element in have:
                    continue
                account = Account.with_company(company).search(
                    [('code', '=', code),
                     ('company_ids', 'in', company.id)], limit=1)
                if not account:
                    # No such account: this company is not on the Kuwaiti
                    # chart, or has renumbered. Skipped in silence here and
                    # visible where it matters - the node reports the cost
                    # under "unclassified" rather than losing it.
                    continue
                values.append({'company_id': company.id,
                               'element': element,
                               'account_id': account.id,
                               'note': "من دليل حسابات المقاولات الكويتي"})
            if values:
                created |= self.sudo().create(values)
        return created


def post_init_hook(env):
    env['construction.cost.element']._seed_kuwait_chart()
