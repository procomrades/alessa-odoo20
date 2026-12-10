from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_compare, float_is_zero


class ConstructionCycle(models.Model):
    """A delivery cycle: the stages a job of this kind always goes through.

    Keeping the plan on a template rather than in each project's head is the
    point: every villa is planned the same way, and changing how villas are
    built is one edit here rather than a conversation per project.
    """
    _name = 'construction.cycle'
    _description = "Contracting Delivery Cycle"
    _order = 'name'

    name = fields.Char(required=True, translate=True)
    active = fields.Boolean(default=True)
    billing_mode = fields.Selection(
        [('certificate', "Payment certificate"), ('invoice', "Milestone invoice")],
        default='certificate', required=True,
        help="How reaching a payment stage bills the customer. A contractor "
             "certifies value against a contract; a fit-out invoices the "
             "order line the stage pays for.")
    payment_hold = fields.Boolean(
        string="Hold on unpaid stages", default=True,
        help="A stage cannot be finished while an earlier stage's bill is "
             "unpaid, so the site cannot work ahead of the money.")
    auto_reach = fields.Boolean(
        string="Reach when tasks close", default=True,
        help="A stage reaches itself once every task in it is closed.")
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
    sale_order_template_id = fields.Many2one(
        'sale.order.template', string="Quotation Template",
        help="The bill of quantities a job of this kind is priced from. A "
             "quotation raised from an opportunity carrying this cycle "
             "opens with it already loaded, so the estimator prices the "
             "items instead of typing them.")
    is_default = fields.Boolean(
        string="Default cycle", copy=False,
        help="The cycle a new opportunity and a new quotation start with. "
             "A contractor builds the same kind of job most of the time, so "
             "picking it by hand on every one is a step that only ever gets "
             "forgotten.")
    _one_default = models.Constraint(
        "EXCLUDE (company_id WITH =) WHERE (is_default AND active)",
        "A company can have only one default delivery cycle.")

    @api.model
    def _default_for_company(self, company=None):
        """The cycle a new job starts with, or none if nobody set one."""
        company = company or self.env.company
        return self.search([
            ('is_default', '=', True),
            ('company_id', 'in', (company.id, False)),
        ], limit=1)

    def action_make_default(self):
        """Make this the default, and stand the previous one down."""
        self.ensure_one()
        self.is_default = True
        return True

    @api.model_create_multi
    def create(self, vals_list):
        """A cycle created as the default stands the old one down too.

        The write override alone left the commonest gesture of all still
        broken - add a cycle, tick default, save - because that is a create,
        and it reached the database with two defaults in flight.
        """
        for vals in vals_list:
            if vals.get('is_default'):
                company = self.env['res.company'].browse(
                    vals.get('company_id')) or self.env.company
                self._stand_down_default(company)
        return super().create(vals_list)

    def _stand_down_default(self, company):
        """Clear the company's current default, if it is not this record."""
        current = self._default_for_company(company)
        if current and current not in self:
            super(ConstructionCycle, current).write({'is_default': False})
            # the exclusion constraint is checked immediately, so the one
            # standing down must reach the database first
            current.flush_recordset(['is_default'])

    def write(self, vals):
        """Ticking the toggle makes this the default, properly.

        The form shows is_default as a boolean_toggle, and clicking it on a
        second cycle used to reach the database with two defaults in flight.
        Measured: ExclusionViolation, conflicting key value violates
        exclusion constraint - a Postgres error in the user's face where the
        answer was simply to stand the previous default down.

        The standing-down lives here rather than in the button, so the
        toggle, the button, an import and a server action all behave the
        same. The constraint stays: it is what guarantees one default, and
        it is now something no ordinary gesture can trip.
        """
        if vals.get('is_default'):
            for cycle in self:
                cycle._stand_down_default(cycle.company_id)
        return super().write(vals)

    stage_ids = fields.One2many('construction.cycle.stage', 'cycle_id',
                                string="Stages", copy=True)
    stage_count = fields.Integer(compute='_compute_counts')
    payment_percent_total = fields.Float(compute='_compute_counts',
                                         string="Payment stages total %")

    @api.depends('stage_ids.payment_percent', 'stage_ids.is_payment_stage')
    def _compute_counts(self):
        for cycle in self:
            cycle.stage_count = len(cycle.stage_ids)
            cycle.payment_percent_total = sum(
                cycle.stage_ids.filtered('is_payment_stage').mapped('payment_percent'))

    @api.constrains('stage_ids')
    def _check_payment_percentages(self):
        """The payment stages must account for the whole contract.

        A cycle whose stages add up to less than the contract silently leaves
        money uncertified; more than the contract over-bills. Either is found
        far too late, so it is refused here.
        """
        for cycle in self:
            if not cycle.stage_ids.filtered('is_payment_stage'):
                continue
            total = cycle.payment_percent_total
            if float_compare(total, 100.0, precision_digits=2) != 0:
                raise ValidationError(_(
                    "The payment stages of %(name)s add up to %(total).2f%%. "
                    "They must add up to 100%%, or the contract is either "
                    "left part-certified or over-billed.",
                    name=cycle.name, total=total))


class ConstructionCycleStage(models.Model):
    _name = 'construction.cycle.stage'
    _description = "Delivery Cycle Stage"
    _order = 'sequence, id'

    cycle_id = fields.Many2one('construction.cycle', required=True,
                               ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True, translate=True)
    checklist = fields.Text(
        translate=True,
        help="The works of this stage, one per line. They are copied onto the "
             "stage's task so the site reads them where the work is logged.")
    is_payment_stage = fields.Boolean(
        string="Payment Stage",
        help="Reaching this stage raises a payment certificate.")
    payment_percent = fields.Float(
        string="Payment %",
        help="The share of the contract this stage pays for. It is what the "
             "payment schedule is built from on the quotation; from then on "
             "the line's own amount is what is billed, because that is the "
             "figure the customer agreed.")

    check_count = fields.Integer(
        string="Checks", compute='_compute_check_count',
        help="How many checks this stage puts on each of its task cards.")

    @api.depends('checklist')
    def _compute_check_count(self):
        """So a stage with no checklist is visible as one, in the list.

        The checklist is multi-line text, and a list cell shows one
        truncated line of it: a stage carrying four checks and a stage
        carrying none read almost the same, which is how two companies ran
        with their checklists unseen rather than missing.
        """
        for stage in self:
            stage.check_count = len([
                line for line in (stage.checklist or '').splitlines()
                if line.strip()])

    @api.constrains('is_payment_stage', 'payment_percent')
    def _check_payment_percent(self):
        for stage in self:
            if not stage.is_payment_stage:
                continue
            if float_is_zero(stage.payment_percent, precision_digits=2):
                raise ValidationError(_(
                    "%s is a payment stage, so it needs a percentage: "
                    "reaching it would otherwise certify nothing.", stage.name))
            if float_compare(stage.payment_percent, 100.0, precision_digits=2) > 0:
                raise ValidationError(_(
                    "%s certifies more than the whole contract.", stage.name))
