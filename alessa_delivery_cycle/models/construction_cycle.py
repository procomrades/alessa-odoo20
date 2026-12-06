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
    company_id = fields.Many2one('res.company', default=lambda s: s.env.company)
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
        help="Percentage of the contract value certified when this stage is "
             "reached.")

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
