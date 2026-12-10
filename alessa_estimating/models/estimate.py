from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a record keeps the placeholder for ever instead
# of becoming EST/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")

# The nine cost elements a Kuwaiti contractor builds a rate from. They are
# not a taxonomy we invented: they are the columns of the workbook an
# estimator already prices in, and an estimate that cannot hold all nine
# pushes the ones it misses into "other", which is where margin goes to
# die.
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


class ConstructionEstimate(models.Model):
    """What a job costs, before anyone is told what it sells for.

    The system used to begin at the contract, with a rate typed into a
    bill of quantities. Nobody could answer, a year later, why blockwork
    was priced at 22 dinars or what margin that item carried the day the
    contract was signed - because the only number kept was the one the
    customer saw.

    An estimate keeps the build-up: every cost line under every item,
    with its supplier, its waste and the driver its quantity came from.
    The quotation is produced from it, so the selling price is a
    consequence of the cost rather than a figure beside it.
    """
    _name = 'construction.estimate'
    _description = "تقدير تكلفة"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("جديد"),
                       tracking=True)
    title = fields.Char(string="وصف المشروع", tracking=True)
    partner_id = fields.Many2one('res.partner', string="العميل", tracking=True)
    opportunity_id = fields.Many2one('crm.lead', string="الفرصة",
                                     tracking=True)
    cycle_id = fields.Many2one('construction.cycle', string="دورة التنفيذ",
                               tracking=True,
                               help="ترتيب أقسام عرض السعر يتبع مراحل هذه "
                                    "الدورة.")
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(default=fields.Date.context_today, tracking=True)
    template_id = fields.Many2one('construction.estimate.template',
                                  string="القالب")

    state = fields.Selection(
        [('draft', "مسوّدة"), ('approved', "معتمد"),
         ('quoted', "محوّل إلى عرض"), ('lost', "خسر")],
        default='draft', tracking=True, copy=False)

    markup_percent = fields.Float(
        string="نسبة الربح على التكلفة", default=25.0, tracking=True,
        help="الافتراضي لبنود هذا التقدير. وهي علاوة على التكلفة، لا هامش "
             "من البيع: ٢٥٪ على تكلفة ١٠٠ تبيع بـ١٢٥، والربح منها ٢٠٪ من "
             "قيمة البيع.")

    driver_ids = fields.One2many('construction.estimate.driver',
                                 'estimate_id', string="محرّكات الكميات",
                                 copy=True)
    item_ids = fields.One2many('construction.estimate.item', 'estimate_id',
                               string="بنود جدول الكميات", copy=True)

    cost_total = fields.Monetary(compute='_compute_totals', store=True,
                                 string="إجمالي التكلفة")
    markup_total = fields.Monetary(compute='_compute_totals', store=True,
                                   string="إجمالي الربح")
    sell_total = fields.Monetary(compute='_compute_totals', store=True,
                                 string="الإجمالي للعميل", tracking=True)
    margin_percent = fields.Float(compute='_compute_totals', store=True,
                                  string="الهامش من قيمة البيع %")
    provisional_count = fields.Integer(compute='_compute_totals', store=True,
                                       string="بنود تُسعَّر لاحقاً")

    # Every cost line of the estimate, reachable without opening its item.
    # The breakdown is the point of building a price up element by element,
    # and the screen that claimed to show it listed the items again.
    cost_line_ids = fields.One2many(
        'construction.estimate.cost', 'estimate_id', readonly=True,
        string="سطور التكلفة")

    cost_material = fields.Monetary(compute='_compute_elements', store=True,
                                    string="مواد")
    cost_labour = fields.Monetary(compute='_compute_elements', store=True,
                                  string="عمالة")
    cost_equipment = fields.Monetary(compute='_compute_elements', store=True,
                                     string="معدات")
    cost_tools = fields.Monetary(compute='_compute_elements', store=True,
                                 string="أدوات")
    cost_consumables = fields.Monetary(compute='_compute_elements', store=True,
                                       string="مستهلكات")
    cost_services = fields.Monetary(compute='_compute_elements', store=True,
                                    string="خدمات")
    cost_subcontract = fields.Monetary(compute='_compute_elements', store=True,
                                       string="مقاولات من الباطن")
    cost_general = fields.Monetary(compute='_compute_elements', store=True,
                                   string="مصاريف عمومية")
    cost_indirect = fields.Monetary(compute='_compute_elements', store=True,
                                    string="تكلفة غير مباشرة")

    @api.depends('item_ids.cost_ids.amount', 'item_ids.cost_ids.element',
                 'item_ids.is_provisional')
    def _compute_elements(self):
        """What the price is made of, element by element.

        On the same basis as the cost total it has to agree with: a
        provisional item carries no cost yet, so its lines are left out of
        both. A breakdown that does not add up to the total it sits beside
        is a breakdown nobody will read twice.
        """
        for estimate in self:
            priced = estimate.item_ids.filtered(lambda i: not i.is_provisional)
            totals = priced.cost_ids._totals_by_element()
            for element, _label in COST_ELEMENTS:
                estimate[f'cost_{element}'] = totals.get(element, 0.0)

    prepared_uid = fields.Many2one('res.users', string="أعدّه", readonly=True,
                                   copy=False,
                                   default=lambda s: s.env.user)
    approved_uid = fields.Many2one('res.users', string="اعتمده", readonly=True,
                                   copy=False)
    approved_on = fields.Datetime(readonly=True, copy=False,
                                  string="تاريخ الاعتماد")
    order_id = fields.Many2one('sale.order', string="عرض السعر", readonly=True,
                               copy=False)
    lost_blockers = fields.Html(
        compute='_compute_lost_blockers', string="ما يمنع تسجيله خاسراً",
        help="ما يرفضه زر «خسر»، مقروءاً من المصدر نفسه الذي يرفع منه "
             "الرفض.")

    @api.depends('item_ids.cost_subtotal', 'item_ids.sell_subtotal',
                 'item_ids.is_provisional')
    def _compute_totals(self):
        for estimate in self:
            priced = estimate.item_ids.filtered(lambda i: not i.is_provisional)
            estimate.cost_total = sum(priced.mapped('cost_subtotal'))
            estimate.sell_total = sum(priced.mapped('sell_subtotal'))
            estimate.markup_total = estimate.sell_total - estimate.cost_total
            # Two different numbers people call "the margin". The one that
            # matters when a job is compared with its cost is this one:
            # the share of the selling price that is not cost.
            estimate.margin_percent = (
                estimate.markup_total / estimate.sell_total * 100.0
                if estimate.sell_total else 0.0)
            estimate.provisional_count = len(
                estimate.item_ids.filtered(lambda i: i.is_provisional))

    # ------------------------------------------------------------------
    # states
    # ------------------------------------------------------------------
    def action_approve(self):
        for estimate in self:
            if estimate.state != 'draft':
                raise UserError(_("%s ليس مسوّدة.", estimate.name))
            if not estimate.item_ids:
                raise UserError(_("%s بلا بنود.", estimate.name))
            if float_is_zero(estimate.sell_total, precision_digits=3):
                raise UserError(_(
                    "%s لا يبيع بشيء. سعّر بنداً واحداً على الأقل، أو أشّر "
                    "البنود كبنود تُسعَّر لاحقاً إن كان هذا هو المقصود.",
                    estimate.name))
            # The same separation the certificates carry: preparing a
            # price and committing the company to it are two jobs.
            if estimate.prepared_uid == self.env.user and not self.env.su:
                raise UserError(_(
                    "%(user)s أعدّ %(name)s فلا يعتمده. الاعتماد يأتي من شخص "
                    "آخر.", user=self.env.user.display_name,
                    name=estimate.name))
            # the placeholder is matched by value, not by translation: a
            # record created under one language and approved under another
            # would otherwise never draw its number
            if not estimate.name or estimate.name in UNNUMBERED:
                estimate.name = self.env['ir.sequence'].next_by_code(
                    'construction.estimate') or _("جديد")
            estimate.write({
                'state': 'approved',
                'approved_uid': self.env.user.id,
                'approved_on': fields.Datetime.now(),
            })

    def action_reset(self):
        for estimate in self:
            if estimate.state == 'quoted':
                raise UserError(_(
                    "%s صار عرض سعر %s. التقدير الذي خرج منه عرض لا يُعاد "
                    "إلى مسوّدة: انسخه وقدّر من جديد.",
                    estimate.name, estimate.order_id.name))
            estimate.write({'state': 'draft', 'approved_uid': False,
                            'approved_on': False})

    def _lost_blockers(self):
        """ما يرفض تسجيل التقدير خاسراً.

        القياس على قاعدة البيانات الحيّة: EST/2026/0081، حالته «محوّل إلى
        عرض»، وعرضه S02756 مؤكَّد بيعاً، وستة عشر بنداً في جدول كميات العقد
        مُسعّرة من بنوده. سُجّل خاسراً بنداء واحد، فصار السجل يقول إن مناقصة
        خسرناها يُبنى عقدها ويُفوتر.

        الوحدة التي تربط التقدير بجدول العقد تضيف قاعدتها عبر هذا المَعلَق،
        فلا يتعلّم هذا الملف شيئاً عن العقود.
        """
        self.ensure_one()
        order = self.order_id
        if order and order.state in ('sale', 'done'):
            return [_(
                "عرضه %(order)s مؤكَّد بيعاً: العمل رُبح لا خُسر.",
                order=order.name)]
        return []

    @api.depends('state', 'order_id.state')
    def _compute_lost_blockers(self):
        for estimate in self:
            blockers = (estimate._lost_blockers()
                        if estimate.state != 'lost' else [])
            estimate.lost_blockers = (
                "<ul>%s</ul>" % "".join("<li>%s</li>" % b for b in blockers)
                if blockers else False)

    def action_lost(self):
        for estimate in self:
            blockers = estimate._lost_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s لا يُسجَّل خاسراً:\n\n%(blockers)s",
                    name=estimate.name,
                    blockers="\n".join("• %s" % b for b in blockers)))
            estimate.message_post(body=_(
                "سُجّل خاسراً وهو في حالة %(state)s.",
                state=dict(estimate._fields['state'].selection).get(
                    estimate.state, estimate.state)))
        self.write({'state': 'lost'})

    # ------------------------------------------------------------------
    # the quotation
    # ------------------------------------------------------------------
    def action_make_quotation(self):
        """The estimate becomes the offer, in the cycle's own order."""
        self.ensure_one()
        if self.state != 'approved':
            raise UserError(_("%s غير معتمد.", self.name))
        if self.order_id:
            raise UserError(_(
                "%(name)s أخرج عرض السعر %(order)s بالفعل. عرض ثانٍ من تقدير "
                "واحد يفاوض العميل على سعرين.",
                name=self.name, order=self.order_id.name))
        if not self.partner_id:
            raise UserError(_("%s بلا عميل.", self.name))
        # Odoo would refuse this with its own access message about sales
        # documents, which reads as a system fault rather than a rule.
        # Offering a price to a customer is a salesperson's act.
        if not self.env.user.has_group('sales_team.group_sale_salesman') \
                and not self.env.su:
            raise UserError(_(
                "إخراج عرض سعر من التقدير عرضٌ على العميل، فيحتاج صلاحية "
                "مندوب المبيعات. اعتماد التقدير شيء، وتقديمه للعميل شيء آخر."))

        order = self.env['sale.order'].create({
            'partner_id': self.partner_id.id,
            'opportunity_id': self.opportunity_id.id or False,
            'origin': self.name,
        })
        if 'cycle_id' in order._fields and self.cycle_id:
            order.cycle_id = self.cycle_id.id

        lines = []
        stage = None
        for item in self.item_ids.sorted(
                key=lambda i: (i.cycle_stage_id.sequence or 0, i.sequence)):
            if item.cycle_stage_id and item.cycle_stage_id != stage:
                stage = item.cycle_stage_id
                lines.append((0, 0, {
                    'display_type': 'line_section',
                    'name': stage.name,
                }))
            values = {
                'name': item.display_description,
                'product_uom_qty': item.quantity,
                'price_unit': item.unit_rate,
                # recorded here and nowhere later: this is the last moment
                # at which the offered line and the estimate item are
                # certainly the same thing
                'estimate_item_id': item.id,
            }
            if 'boq_code' in self.env['sale.order.line']._fields:
                values['boq_code'] = item.code
            if item.product_id:
                values['product_id'] = item.product_id.id
            if item.uom_id and 'product_uom_id' in \
                    self.env['sale.order.line']._fields:
                values['product_uom_id'] = item.uom_id.id
            lines.append((0, 0, values))
        order.write({'order_line': lines})

        self.write({'state': 'quoted', 'order_id': order.id})
        self.message_post(body=_(
            "خرج عرض السعر %(order)s من هذا التقدير: %(total)s.",
            order=order.name,
            total=f"{self.sell_total:,.3f} {self.currency_id.name}"))
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': order.id,
            'view_mode': 'form',
        }

    # ------------------------------------------------------------------
    # the template
    # ------------------------------------------------------------------
    def action_load_template(self):
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_("%s ليس مسوّدة.", self.name))
        if not self.template_id:
            raise UserError(_("اختر قالباً أولاً."))
        self.template_id.apply_to(self)
        return True

    def action_view_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': self.order_id.id,
            'view_mode': 'form',
        }


class ConstructionEstimateDriver(models.Model):
    """A number the whole estimate is built on.

    The workbook says "960 ÷ 16 tons" in a description and types 60 into
    the cell. Keeping the 960 as a named value, and the ÷16 on the line
    that uses it, is what lets the next villa be priced by changing one
    figure instead of forty.
    """
    _name = 'construction.estimate.driver'
    _description = "محرّك كميات التقدير"
    _order = 'sequence, id'

    estimate_id = fields.Many2one('construction.estimate', required=True,
                                  ondelete='cascade')
    sequence = fields.Integer(default=10)
    code = fields.Char(required=True, string="الرمز",
                       help="يُستخدم في سطور التكلفة وفي القوالب.")
    name = fields.Char(required=True, string="المحرّك")
    value = fields.Float(string="القيمة", digits='Product Unit')
    uom_id = fields.Many2one('uom.uom', string="الوحدة")

    _sql_constraints = [
        ('code_per_estimate', 'unique(estimate_id, code)',
         "رمز المحرّك مستخدم مرتين في التقدير نفسه."),
    ]


class ConstructionEstimateItem(models.Model):
    """One line of the bill of quantities, with its cost underneath."""
    _name = 'construction.estimate.item'
    _description = "بند تقدير"
    _order = 'sequence, id'

    estimate_id = fields.Many2one('construction.estimate', required=True,
                                  ondelete='cascade')
    company_id = fields.Many2one(related='estimate_id.company_id', store=True)
    currency_id = fields.Many2one(related='estimate_id.currency_id')
    sequence = fields.Integer(default=10)
    code = fields.Char(string="رمز البند")
    name = fields.Char(required=True, string="البند")
    description = fields.Text(string="الوصف")
    product_id = fields.Many2one('product.product', string="المنتج")
    uom_id = fields.Many2one('uom.uom', string="الوحدة")
    quantity = fields.Float(default=1.0, digits='Product Unit',
                            string="الكمية المباعة")
    cycle_stage_id = fields.Many2one('construction.cycle.stage',
                                     string="مرحلة التنفيذ")

    is_provisional = fields.Boolean(
        string="يُسعَّر لاحقاً",
        help="بند متفق على نطاقه ولم يُسعَّر بعد. لا يدخل في الإجمالي، "
             "ويظهر في عرض السعر كبند يُسعَّر عند اعتماد نطاقه.")

    markup_percent = fields.Float(string="نسبة الربح %")
    cost_ids = fields.One2many('construction.estimate.cost', 'item_id',
                               string="سطور التكلفة", copy=True)

    cost_subtotal = fields.Monetary(compute='_compute_amounts', store=True,
                                    string="التكلفة")
    sell_subtotal = fields.Monetary(compute='_compute_amounts', store=True,
                                    string="السعر للعميل")
    unit_rate = fields.Monetary(compute='_compute_amounts', store=True,
                                string="سعر الوحدة")
    cost_per_unit = fields.Monetary(
        compute='_compute_amounts', store=True,
        string="تكلفة الوحدة المباعة",
        help="تكلفة الوحدة الواحدة من البند المباع - لا تكلفة وحدة مادة "
             "داخله. هي ما يُحمَل إلى العقد، لا الإجمالي: الكمية تتغيّر في "
             "التفاوض، وتكلفة الوحدة لا تتغيّر.")

    @api.depends('cost_ids.amount', 'markup_percent', 'quantity',
                 'is_provisional', 'estimate_id.markup_percent')
    def _compute_amounts(self):
        for item in self:
            cost = sum(item.cost_ids.mapped('amount'))
            markup = item.markup_percent or item.estimate_id.markup_percent
            item.cost_subtotal = 0.0 if item.is_provisional else cost
            item.sell_subtotal = (
                0.0 if item.is_provisional else cost * (1.0 + markup / 100.0))
            item.unit_rate = (item.sell_subtotal / item.quantity
                              if item.quantity else 0.0)
            item.cost_per_unit = (item.cost_subtotal / item.quantity
                                  if item.quantity else 0.0)

    element_material = fields.Monetary(compute='_compute_item_elements',
                                       store=True, string="مواد")
    element_labour = fields.Monetary(compute='_compute_item_elements',
                                     store=True, string="عمالة")
    element_equipment = fields.Monetary(compute='_compute_item_elements',
                                        store=True, string="معدات")
    element_tools = fields.Monetary(compute='_compute_item_elements',
                                    store=True, string="أدوات")
    element_consumables = fields.Monetary(compute='_compute_item_elements',
                                          store=True, string="مستهلكات")
    element_services = fields.Monetary(compute='_compute_item_elements',
                                       store=True, string="خدمات")
    element_subcontract = fields.Monetary(compute='_compute_item_elements',
                                          store=True,
                                          string="مقاولات من الباطن")
    element_general = fields.Monetary(compute='_compute_item_elements',
                                      store=True, string="مصاريف عمومية")
    element_indirect = fields.Monetary(compute='_compute_item_elements',
                                       store=True,
                                       string="تكلفة غير مباشرة")

    @api.depends('cost_ids.amount', 'cost_ids.element', 'is_provisional')
    def _compute_item_elements(self):
        """This item's own build-up, where the lines are entered.

        The estimate's page answers "what is this villa made of"; this
        answers "what is this rate made of", which is the question asked
        while the rate is being argued over. On the same basis as the item's
        own cost, so a provisional item shows nothing rather than showing a
        build-up it does not yet charge for.
        """
        for item in self:
            totals = (item.cost_ids._totals_by_element()
                      if not item.is_provisional
                      else dict.fromkeys(dict(COST_ELEMENTS), 0.0))
            for element, _label in COST_ELEMENTS:
                item[f'element_{element}'] = totals.get(element, 0.0)

    @api.depends('name', 'description')
    def _compute_display_description(self):
        for item in self:
            item.display_description = (
                f"{item.name}\n{item.description}" if item.description
                else item.name)

    display_description = fields.Char(compute='_compute_display_description')

    @api.constrains('markup_percent')
    def _check_markup(self):
        for item in self:
            if item.markup_percent < 0:
                raise ValidationError(_("نسبة الربح لا تكون سالبة."))

    @api.constrains('quantity')
    def _check_quantity(self):
        for item in self:
            if float_compare(item.quantity, 0.0, precision_digits=3) < 0:
                raise ValidationError(_("الكمية المباعة لا تكون سالبة."))


class ConstructionEstimateCost(models.Model):
    """One cost inside an item: what it is, who supplies it, what it costs."""

    def _totals_by_element(self):
        """What this set of lines comes to, element by element.

        One helper for both breakdowns - the estimate's and the item's -
        because two copies of this sum are two figures that can disagree,
        and a breakdown is only worth reading while it reconciles.
        """
        totals = dict.fromkeys(dict(COST_ELEMENTS), 0.0)
        for line in self:
            totals[line.element] = totals.get(line.element, 0.0) + line.amount
        return totals

    _name = 'construction.estimate.cost'
    _description = "سطر تكلفة"
    _order = 'element, sequence, id'

    item_id = fields.Many2one('construction.estimate.item', required=True,
                              ondelete='cascade')
    estimate_id = fields.Many2one(related='item_id.estimate_id', store=True)
    company_id = fields.Many2one(related='item_id.company_id', store=True)
    currency_id = fields.Many2one(related='item_id.currency_id')
    sequence = fields.Integer(default=10)

    element = fields.Selection(COST_ELEMENTS, required=True, default='material',
                               string="عنصر التكلفة")
    product_id = fields.Many2one('product.product', string="المنتج")
    name = fields.Char(required=True, string="وصف السطر")
    partner_id = fields.Many2one('res.partner', string="المورّد")

    driver_id = fields.Many2one('construction.estimate.driver',
                                string="المحرّك",
                                domain="[('estimate_id', '=', estimate_id)]")
    coefficient = fields.Float(default=1.0, string="المعامل",
                               digits=(16, 6))
    divisor = fields.Float(default=1.0, string="المقسوم", digits=(16, 6))

    # Six decimals, not the company's product precision: a derived
    # quantity is an intermediate figure, and rounding it before it is
    # multiplied moves the job. Measured on Ocean Home's own sheet -
    # rounding 26.666667 m³ of block to 26.67 put 0.382 KWD on a villa,
    # and a total that disagrees with the estimator's paper by anything
    # at all is a total he will not trust.
    quantity = fields.Float(compute='_compute_quantity', store=True,
                            readonly=False, digits=(16, 6),
                            string="الكمية")
    # Computed on its own, not alongside the quantity: a quantity typed
    # into the create call makes Odoo skip the quantity's compute
    # entirely, and a flag that rides along with it would stay false on
    # exactly the lines it exists to mark.
    is_manual_qty = fields.Boolean(compute='_compute_is_manual_qty',
                                   store=True, string="كمية مُدخلة يدوياً")
    uom_name = fields.Char(string="الوحدة")
    unit_cost = fields.Monetary(string="تكلفة الوحدة")
    waste_percent = fields.Float(string="نسبة الهدر %")
    amount = fields.Monetary(compute='_compute_amount', store=True,
                             string="الإجمالي")

    @api.depends('driver_id')
    def _compute_is_manual_qty(self):
        """A count of doors is not a function of floor area.

        Typing a quantity is allowed, and the record says which lines
        were typed, so a reader can tell a figure that follows the built
        area from one somebody decided.
        """
        for line in self:
            line.is_manual_qty = not line.driver_id

    @api.depends('driver_id', 'driver_id.value', 'coefficient', 'divisor')
    def _compute_quantity(self):
        for line in self:
            if not line.driver_id:
                if not line.quantity:
                    line.quantity = 0.0
                continue
            divisor = line.divisor or 1.0
            line.quantity = line.driver_id.value * (line.coefficient or 1.0) \
                / divisor

    @api.depends('quantity', 'unit_cost', 'waste_percent')
    def _compute_amount(self):
        for line in self:
            line.amount = (line.quantity * line.unit_cost
                           * (1.0 + (line.waste_percent or 0.0) / 100.0))

    @api.constrains('divisor')
    def _check_divisor(self):
        for line in self:
            if line.driver_id and float_is_zero(line.divisor,
                                                precision_digits=6):
                raise ValidationError(_(
                    "%s يقسم على صفر. المقسوم يكون واحداً حين لا يُقسم شيء.",
                    line.name))

    @api.constrains('waste_percent')
    def _check_waste(self):
        for line in self:
            if line.waste_percent < 0 or line.waste_percent > 100:
                raise ValidationError(_(
                    "نسبة الهدر تكون بين صفر ومئة (الوارد %s).",
                    line.waste_percent))
