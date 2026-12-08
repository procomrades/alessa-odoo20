from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .estimate import COST_ELEMENTS


class ConstructionEstimateTemplate(models.Model):
    """The same villa, priced again by typing one number.

    A template holds what does not change between two jobs of the same
    kind: the items, the cost lines under them, their suppliers, and -
    the point of the whole thing - the coefficient each quantity follows.
    It holds no quantities and no totals, because those belong to a job.

    Applying it to an estimate creates the drivers it needs, so the
    estimator is handed the questions to answer (built area, number of
    floors, how many months) rather than a blank sheet.
    """
    _name = 'construction.estimate.template'
    _description = "قالب تقدير"
    _order = 'name'

    name = fields.Char(required=True, string="القالب")
    description = fields.Text(string="الوصف")
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company',
                                 default=lambda s: s.env.company)
    cycle_id = fields.Many2one('construction.cycle', string="دورة التنفيذ")
    markup_percent = fields.Float(string="نسبة الربح على التكلفة",
                                  default=25.0)
    driver_ids = fields.One2many('construction.estimate.template.driver',
                                 'template_id', string="المحرّكات المطلوبة")
    item_ids = fields.One2many('construction.estimate.template.item',
                               'template_id', string="البنود")
    item_count = fields.Integer(compute='_compute_counts')
    line_count = fields.Integer(compute='_compute_counts')

    @api.depends('item_ids', 'item_ids.cost_ids')
    def _compute_counts(self):
        for template in self:
            template.item_count = len(template.item_ids)
            template.line_count = sum(
                len(item.cost_ids) for item in template.item_ids)

    def apply_to(self, estimate):
        """Write this template onto an estimate, drivers first.

        Drivers first because a cost line points at one: building the
        lines before the values exist would leave every driven quantity
        at zero and look like a pricing error rather than a missing
        answer.
        """
        self.ensure_one()
        if estimate.item_ids:
            raise UserError(_(
                "%s يحمل بنوداً بالفعل. القالب يُحمّل على تقدير فارغ، وإلا "
                "اختلط بندان بالاسم نفسه ولم يُعرف أيهما سُعّر.",
                estimate.name))

        existing = {driver.code: driver for driver in estimate.driver_ids}
        for wanted in self.driver_ids:
            if wanted.code in existing:
                continue
            existing[wanted.code] = self.env[
                'construction.estimate.driver'].create({
                    'estimate_id': estimate.id,
                    'sequence': wanted.sequence,
                    'code': wanted.code,
                    'name': wanted.name,
                    'value': wanted.default_value,
                    'uom_id': wanted.uom_id.id,
                })

        if self.markup_percent:
            estimate.markup_percent = self.markup_percent
        if self.cycle_id and not estimate.cycle_id:
            estimate.cycle_id = self.cycle_id.id

        for item in self.item_ids:
            created = self.env['construction.estimate.item'].create({
                'estimate_id': estimate.id,
                'sequence': item.sequence,
                'code': item.code,
                'name': item.name,
                'description': item.description,
                'uom_id': item.uom_id.id,
                'quantity': item.quantity or 1.0,
                'markup_percent': item.markup_percent,
                'is_provisional': item.is_provisional,
                'cycle_stage_id': item.cycle_stage_id.id,
            })
            for line in item.cost_ids:
                driver = existing.get(line.driver_code)
                self.env['construction.estimate.cost'].create({
                    'item_id': created.id,
                    'sequence': line.sequence,
                    'element': line.element,
                    'name': line.name,
                    'partner_id': line.partner_id.id,
                    'product_id': line.product_id.id,
                    'driver_id': driver.id if driver else False,
                    'coefficient': line.coefficient,
                    'divisor': line.divisor,
                    # A quantity passed in the same call makes Odoo skip
                    # the compute that derives it, so a driven line is
                    # created without one and lets the driver fill it.
                    **({} if driver else {'quantity': line.quantity}),
                    'uom_name': line.uom_name,
                    'unit_cost': line.unit_cost,
                    'waste_percent': line.waste_percent,
                })
        estimate.message_post(body=_(
            "حُمّل القالب %(template)s: %(items)s بنداً.",
            template=self.name, items=len(self.item_ids)))
        return True


class ConstructionEstimateTemplateDriver(models.Model):
    _name = 'construction.estimate.template.driver'
    _description = "محرّك في قالب التقدير"
    _order = 'sequence, id'

    template_id = fields.Many2one('construction.estimate.template',
                                  required=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    code = fields.Char(required=True, string="الرمز")
    name = fields.Char(required=True, string="المحرّك")
    default_value = fields.Float(string="قيمة افتراضية",
                                 digits='Product Unit')
    uom_id = fields.Many2one('uom.uom', string="الوحدة")


class ConstructionEstimateTemplateItem(models.Model):
    _name = 'construction.estimate.template.item'
    _description = "بند في قالب التقدير"
    _order = 'sequence, id'

    template_id = fields.Many2one('construction.estimate.template',
                                  required=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    code = fields.Char(string="رمز البند")
    name = fields.Char(required=True, string="البند")
    description = fields.Text(string="الوصف")
    uom_id = fields.Many2one('uom.uom', string="الوحدة")
    quantity = fields.Float(default=1.0, digits='Product Unit',
                            string="الكمية المباعة")
    markup_percent = fields.Float(string="نسبة الربح %")
    is_provisional = fields.Boolean(string="يُسعَّر لاحقاً")
    cycle_stage_id = fields.Many2one('construction.cycle.stage',
                                     string="مرحلة التنفيذ")
    cost_ids = fields.One2many('construction.estimate.template.cost',
                               'item_id', string="سطور التكلفة")


class ConstructionEstimateTemplateCost(models.Model):
    _name = 'construction.estimate.template.cost'
    _description = "سطر تكلفة في قالب التقدير"
    _order = 'element, sequence, id'

    item_id = fields.Many2one('construction.estimate.template.item',
                              required=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    element = fields.Selection(COST_ELEMENTS, required=True,
                               default='material', string="عنصر التكلفة")
    name = fields.Char(required=True, string="وصف السطر")
    partner_id = fields.Many2one('res.partner', string="المورّد")
    product_id = fields.Many2one('product.product', string="المنتج")
    # The driver is kept by code, not by link: a template outlives the
    # estimates made from it, and each of those has drivers of its own.
    driver_code = fields.Char(string="رمز المحرّك")
    coefficient = fields.Float(default=1.0, digits=(16, 6),
                               string="المعامل")
    divisor = fields.Float(default=1.0, digits=(16, 6), string="المقسوم")
    quantity = fields.Float(digits=(16, 6),
                            string="كمية ثابتة",
                            help="تُستخدم حين لا يحمل السطر محرّكاً.")
    uom_name = fields.Char(string="الوحدة")
    unit_cost = fields.Monetary(string="تكلفة الوحدة")
    waste_percent = fields.Float(string="نسبة الهدر %")
    company_id = fields.Many2one(related='item_id.template_id.company_id',
                                 store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
