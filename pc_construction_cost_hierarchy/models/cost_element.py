"""Which cost element an account belongs to.

The estimate prices a job in nine elements — material, labour, equipment,
tools, consumables, services, subcontract, general, indirect — and the
chart carries one account for each. So the actual side can be read in the
same nine, which is the only way "we budgeted 40,000 of material for this
zone and spent 46,500" is a sentence anyone can say.

Why a mapping and not nine hardcoded account codes: the codes are this
chart's, and another company's chart numbers its direct costs differently.
The mapping is data, seeded for the Kuwaiti chart by
pc_kw_cost_elements and editable where a company has put its materials
somewhere else.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# The same nine, in the same order, as pc_construction_estimating's COST_ELEMENTS.
# The names are duplicated rather than imported because this module does not
# depend on estimating and must not: a cost node reads actuals whether or
# not anybody ever wrote an estimate. The ORDER and the KEYS are the
# contract between them, and the test asserts they still agree.
COST_ELEMENTS = [
    ('material', "مواد"),
    ('labour', "عمالة"),
    ('equipment', "معدات"),
    ('tools', "أدوات"),
    ('consumables', "مستهلكات"),
    ('services', "خدمات"),
    ('subcontract', "مقاولات من الباطن"),
    ('general', "مصاريف عمومية"),
    ('indirect', "تكلفة غير مباشرة"),
]

# Everything that reaches a node without landing in one of the nine. Named
# rather than dropped: a breakdown whose parts do not add up to the total it
# sits beside is a breakdown nobody believes, and the honest way to show an
# unclassified cost is to show it.
UNCLASSIFIED = 'other'


class ConstructionCostElement(models.Model):
    _name = 'construction.cost.element'
    _description = "Cost Element Account"
    _order = 'company_id, element'

    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company,
                                 string="الشركة")
    element = fields.Selection(COST_ELEMENTS, required=True,
                               string="عنصر التكلفة")
    account_id = fields.Many2one(
        'account.account', required=True, string="الحساب",
        domain="[('company_ids', 'in', company_id)]",
        help="الحساب الذي تُحمَّل عليه تكاليف هذا العنصر. ما يُرحَّل إليه "
             "يُقرأ على عقدة التكلفة تحت هذا العنصر.")
    note = fields.Char(string="ملاحظة")

    _element_once_per_company = models.Constraint(
        'unique(company_id, element)',
        "عنصر التكلفة مُسجَّل مرتين في الشركة نفسها.")
    _account_once_per_company = models.Constraint(
        'unique(company_id, account_id)',
        "الحساب مربوط بعنصرين. والحساب الواحد يتبع عنصراً واحداً، وإلا "
        "حُسبت تكلفته مرتين.")

    @api.depends('element', 'account_id')
    def _compute_display_name(self):
        labels = dict(COST_ELEMENTS)
        for mapping in self:
            mapping.display_name = "%s → %s" % (
                labels.get(mapping.element, mapping.element),
                mapping.account_id.display_name or '')

    @api.constrains('account_id', 'company_id')
    def _check_account_belongs_to_the_company(self):
        for mapping in self:
            companies = mapping.account_id.company_ids
            if companies and mapping.company_id not in companies:
                raise ValidationError(_(
                    "%(account)s لا يتبع %(company)s.",
                    account=mapping.account_id.display_name,
                    company=mapping.company_id.display_name))

    @api.model
    def _element_by_account(self, company):
        """{account id: element} for one company, read once per compute."""
        return {
            mapping.account_id.id: mapping.element
            for mapping in self.sudo().search(
                [('company_id', '=', company.id)])
        }
