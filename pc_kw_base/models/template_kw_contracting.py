from odoo import models
from odoo.addons.account.models.chart_template import template


class AccountChartTemplate(models.AbstractModel):
    _inherit = 'account.chart.template'

    @template('kw_contracting')
    def _get_kw_contracting_template_data(self):
        return {
            'name': 'Contracting',
            'country': 'kw',
            'code_digits': '6',
        }

    @template('kw_contracting', 'res.company')
    def _get_kw_contracting_res_company(self):
        return {
            self.env.company.id: {
                'account_fiscal_country_id': 'base.kw',
                'currency_id': 'base.KWD',
                'bank_account_code_prefix': '1102',
                'cash_account_code_prefix': '1101',
                'transfer_account_code_prefix': '11070',

                # Receivable / payable defaults
                'receivable_account_id': 'kwc_110301',
                'payable_account_id': 'kwc_210101',

                # Default income / expense for products
                'income_account_id': 'kwc_410101',
                'expense_account_id': 'kwc_510101',

                # Bank & payment plumbing
                'account_journal_suspense_account_id': 'kwc_110701',
                'transfer_account_id': 'kwc_110702',
                # NOTE: outstanding receipts (110703) / payments (210401) are set
                # per journal in Odoo 20, not on the company. Wired post-load.

                # Currency / rounding / cash differences
                'income_currency_exchange_account_id': 'kwc_410202',
                'expense_currency_exchange_account_id': 'kwc_710101',
                'default_cash_difference_income_account_id': 'kwc_410204',
                'default_cash_difference_expense_account_id': 'kwc_710104',
                'account_cash_basis_base_account_id': 'kwc_110705',

                # Early payment discounts
                'account_journal_early_pay_discount_gain_account_id': 'kwc_410205',
                'account_journal_early_pay_discount_loss_account_id': 'kwc_610114',

                # Deferrals
                'deferred_expense_account_id': 'kwc_110504',
                'deferred_revenue_account_id': 'kwc_210501',

                # Stock valuation
                'account_stock_valuation_id': 'kwc_110401',
                'account_production_wip_account_id': 'kwc_110404',
                'account_production_wip_overhead_account_id': 'kwc_510209',
            },
        }
