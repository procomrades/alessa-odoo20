from odoo import fields, models


class ResCompany(models.Model):
    """Where an indemnity is posted, and who the employer is on a wage file."""
    _inherit = 'res.company'

    kw_eos_exclude_unpaid_leave = fields.Boolean(
        string="استثناء الإجازة بلا أجر من مدة الخدمة", default=True,
        help="مكافأة نهاية الخدمة تُبنى على مدة خدمة مستمرة، والفترة التي "
             "لم يعمل فيها الموظف ولم يُدفع له لا تبنيها. يُترك مفعّلاً "
             "إلا إذا نصّت عقود الشركة على غير ذلك.")
    kw_indemnity_journal_id = fields.Many2one(
        'account.journal', string="يومية تسوية نهاية الخدمة",
        domain="[('type', '=', 'general')]")
    kw_indemnity_provision_account_id = fields.Many2one(
        'account.account', string="حساب مخصص نهاية الخدمة",
        help="المخصص المكوَّن سابقاً. التسوية تُقفله بما استُحق منه.")
    kw_indemnity_expense_account_id = fields.Many2one(
        'account.account', string="حساب مصروف نهاية الخدمة",
        help="ما يزيد على المخصص يُحمَّل مصروفاً.")
    kw_indemnity_payable_account_id = fields.Many2one(
        'account.account', string="حساب المستحق للموظف",
        help="الطرف الدائن من التسوية: ما صار للموظف ولم يُدفع بعد.")
    kw_wps_employer_id = fields.Char(
        string="رقم صاحب العمل (حماية الأجور)",
        help="رقم المنشأة لدى الهيئة العامة للقوى العاملة، كما يُكتب في "
             "ملف حماية الأجور.")
    kw_wps_employer_bank_code = fields.Char(
        string="رمز بنك صاحب العمل",
        help="البنك الذي يُحوّل منه الراتب، كما يطلبه ملف البنك.")
    kw_wps_employer_account = fields.Char(
        string="حساب صاحب العمل",
        help="حساب الشركة الذي تُخصم منه الرواتب.")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    kw_eos_exclude_unpaid_leave = fields.Boolean(
        related='company_id.kw_eos_exclude_unpaid_leave', readonly=False)
    kw_indemnity_journal_id = fields.Many2one(
        related='company_id.kw_indemnity_journal_id', readonly=False)
    kw_indemnity_provision_account_id = fields.Many2one(
        related='company_id.kw_indemnity_provision_account_id', readonly=False)
    kw_indemnity_expense_account_id = fields.Many2one(
        related='company_id.kw_indemnity_expense_account_id', readonly=False)
    kw_indemnity_payable_account_id = fields.Many2one(
        related='company_id.kw_indemnity_payable_account_id', readonly=False)
    kw_wps_employer_id = fields.Char(
        related='company_id.kw_wps_employer_id', readonly=False)
    kw_wps_employer_bank_code = fields.Char(
        related='company_id.kw_wps_employer_bank_code', readonly=False)
    kw_wps_employer_account = fields.Char(
        related='company_id.kw_wps_employer_account', readonly=False)
