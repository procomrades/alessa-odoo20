"""سجل المعدات والآليات - the register of what the site has to work with.

One record per machine, owned or hired. What it costs is here because it
is a fact about the machine and the agreement behind it, not about the day
it happened to work; the deployment sheet asks the register what a unit is
worth and records the answer it got.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_is_zero

# The plant a Kuwaiti site actually books. A sheet is read by category
# before it is read by plate: two excavators and a breaker is the line a
# site engineer checks.
CATEGORIES = [
    ('excavator', "حفار"),
    ('crane', "رافعة"),
    ('loader', "شيول"),
    ('mixer', "خلاطة"),
    ('generator', "مولد"),
    ('scaffolding', "سقالات"),
    ('vehicle', "مركبة نقل"),
]

OWNERSHIP = [
    ('owned', "ملك الشركة"),
    ('rented', "إيجار خارجي"),
]

BILLING_BASIS = [
    ('hourly', "بالساعة"),
    ('daily', "باليوم"),
]


class ConstructionEquipment(models.Model):
    _name = 'construction.equipment'
    _description = "Construction Equipment"
    _inherit = ['mail.thread']
    _order = 'category, code, id'

    name = fields.Char(required=True, tracking=True, string="الاسم")
    code = fields.Char(
        required=True, tracking=True, string="الرمز",
        help="رمز قصير يُنادى به في الموقع، مثل EXC-02. وهو ما يُكتب في "
             "كشف التشغيل، فلا يتكرّر.")
    plate_or_serial = fields.Char(
        tracking=True, string="رقم اللوحة أو الهيكل",
        help="رقم اللوحة للمركبات والمعدات المرخّصة، ورقم الهيكل لما لا "
             "يُرخَّص. هو ما يُطابَق به على فاتورة الإيجار.")
    category = fields.Selection(CATEGORIES, required=True, tracking=True,
                                string="النوع", index='btree_not_null')
    ownership = fields.Selection(
        OWNERSHIP, required=True, default='owned', tracking=True,
        string="الملكية",
        help="المملوكة تُحمَّل بسعر داخلي تضعه الشركة لتغطية تكلفتها، "
             "والمستأجرة بسعر المورّد. وهما رقمان مختلفان لأسباب مختلفة.")
    supplier_id = fields.Many2one(
        'res.partner', tracking=True, string="المورّد",
        help="مالك المعدة المستأجرة. وهو من تُطابَق فاتورته بما حُمّل على "
             "المشاريع.")
    billing_basis = fields.Selection(
        BILLING_BASIS, required=True, default='daily', tracking=True,
        string="أساس الحساب",
        help="بالساعة أو باليوم. وهو ما تعنيه الكمية في كشف التشغيل.")
    internal_rate = fields.Monetary(
        tracking=True, string="السعر الداخلي",
        help="ما تُحمَّل به الوحدة من هذه المعدة المملوكة على المشروع. "
             "يُوضع لتغطية الإهلاك والوقود والصيانة والمشغّل.")
    rental_rate = fields.Monetary(
        tracking=True, string="سعر الإيجار",
        help="سعر الوحدة في عقد الإيجار. حقيقةٌ عن الاتفاق، لا تقدير.")
    currency_id = fields.Many2one(related='company_id.currency_id')
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company,
                                 string="الشركة")
    operator_id = fields.Many2one(
        'hr.employee', tracking=True, string="المشغّل",
        help="المشغّل المعتاد، للمعرفة لا للتكلفة: ساعاته تُحمَّل من كشف "
             "العمالة، وسعر المعدة يُفترض أنه يشمل مشغّلها.")
    state = fields.Selection(
        [('available', "متاحة"),
         ('deployed', "في الموقع"),
         ('maintenance', "في الصيانة"),
         ('retired', "خارج الخدمة")],
        default='available', required=True, tracking=True, string="الحالة",
        help="حالة المعدة في السجل. تُحرّك باليد: الكشف يُكتب عن يوم مضى، "
             "فلو حرّكها لأصبحت الحالة صورةً عن آخر كشف اعتُمد لا عن "
             "الواقع.")
    note = fields.Text(string="ملاحظات")
    active = fields.Boolean(default=True)

    log_line_ids = fields.One2many(
        'construction.equipment.log.line', 'equipment_id', readonly=True,
        string="سطور التشغيل")

    _code_unique = models.Constraint(
        'unique(code, company_id)',
        "رمز المعدة مُسجَّل مرتين في الشركة نفسها.")

    @api.depends('name', 'code')
    def _compute_display_name(self):
        for item in self:
            item.display_name = (
                "[%s] %s" % (item.code, item.name) if item.code
                else item.name or '')

    @api.constrains('ownership', 'supplier_id')
    def _check_rented_has_an_owner(self):
        """A hired machine belongs to somebody, and the bill comes from him."""
        for item in self:
            if item.ownership == 'rented' and not item.supplier_id:
                raise ValidationError(_(
                    "%s مستأجرة ولا مورّد لها. فاتورة الإيجار تأتي من "
                    "أحد، ولا تُطابَق بغير اسمه.", item.display_name))

    @api.constrains('internal_rate', 'rental_rate')
    def _check_rates_are_not_negative(self):
        for item in self:
            for value, label in ((item.internal_rate, _("السعر الداخلي")),
                                 (item.rental_rate, _("سعر الإيجار"))):
                if float_compare(value, 0.0, precision_digits=3) < 0:
                    raise ValidationError(_("%s لا يكون سالباً.", label))

    def _unit_rate(self):
        """What one unit of this machine is charged at, by its ownership.

        No fallback between the two. An owned machine with no internal rate
        set is not charged at somebody's rental rate, and a hired one is
        not charged at an internal rate that was never agreed: either way
        the figure would be wrong and nobody would see where it came from.
        The deployment sheet refuses to confirm an unpriced machine and
        says which, which is the honest answer.
        """
        self.ensure_one()
        return (self.rental_rate if self.ownership == 'rented'
                else self.internal_rate)

    def _is_priced(self):
        self.ensure_one()
        return not float_is_zero(self._unit_rate(), precision_digits=3)

    def action_set_available(self):
        self.write({'state': 'available'})

    def action_set_deployed(self):
        self.write({'state': 'deployed'})

    def action_set_maintenance(self):
        self.write({'state': 'maintenance'})

    def action_retire(self):
        self.write({'state': 'retired'})
