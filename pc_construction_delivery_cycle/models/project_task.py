from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_round


FINISHED = ('1_done',)


class ConstructionTaskCheck(models.Model):
    """One thing a supervisor looks at before accepting the work.

    The checklist used to be text in the task's description, which is a
    note, not a record: nobody can tell which of five checks were made, by
    whom, or on what evidence. A check is a line somebody ticks, with their
    name and the moment on it.
    """
    _name = 'construction.task.check'
    _description = "Task Check"
    _order = 'task_id, sequence, id'

    task_id = fields.Many2one('project.task', required=True, index=True,
                              ondelete='cascade')
    project_id = fields.Many2one(related='task_id.project_id', store=True)
    company_id = fields.Many2one(related='task_id.company_id', store=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Check", required=True)
    is_done = fields.Boolean(string="Done", copy=False)
    done_uid = fields.Many2one('res.users', string="Checked by",
                               readonly=True, copy=False)
    done_on = fields.Datetime(readonly=True, copy=False)
    note = fields.Char(help="What was found, where it differs from the check.")
    attachment_ids = fields.Many2many(
        'ir.attachment', string="Evidence",
        help="The photo, test result or letter behind the tick.")

    def write(self, vals):
        """Ticking records who and when; it is not typed."""
        if 'is_done' in vals:
            vals = dict(vals)
            if vals['is_done']:
                vals.setdefault('done_uid', self.env.uid)
                vals.setdefault('done_on', fields.Datetime.now())
            else:
                vals['done_uid'] = False
                vals['done_on'] = False
        return super().write(vals)

    def action_tick(self):
        self.write({'is_done': True})
        return True


class ProjectTask(models.Model):
    """The task carries the work: its checks, and how much of it is built."""
    _inherit = 'project.task'

    cycle_stage_id = fields.Many2one(
        'construction.cycle.stage', readonly=True, copy=False,
        help="The delivery cycle stage this task carries out.")
    is_payment_stage = fields.Boolean(related='cycle_stage_id.is_payment_stage')
    payment_percent = fields.Float(related='cycle_stage_id.payment_percent')
    stage_reached = fields.Boolean(readonly=True, copy=False, tracking=True)

    check_ids = fields.One2many('construction.task.check', 'task_id',
                                string="Checks", copy=True)
    check_total = fields.Integer(compute='_compute_checks', store=True)
    check_done = fields.Integer(compute='_compute_checks', store=True)
    check_open = fields.Integer(compute='_compute_checks', store=True)

    # --- how much of this item is actually built -------------------------
    boq_uom_id = fields.Many2one('uom.uom', string="Unit", readonly=True)
    qty_agreed = fields.Float(
        string="Agreed quantity", digits='Product Unit', readonly=True,
        help="What the customer agreed to pay for on this item, from the "
             "accepted quotation. Not typed here.")
    qty_executed = fields.Float(
        string="Executed to date", digits='Product Unit', tracking=True,
        help="How much of the item is built, measured on site. This is what "
             "a certificate measures, so it is recorded once, here.")
    qty_remaining = fields.Float(compute='_compute_quantities',
                                 digits='Product Unit', store=True)
    progress_percent = fields.Float(compute='_compute_quantities', store=True,
                                    string="Built %")

    def action_stage_reached(self):
        """Mark the stage reached by hand, where the cycle is not automatic.

        It goes through the same milestone the automatic path uses, so a
        stage marked by hand bills exactly what a stage that reached itself
        would. Two routes that each worked out the amount their own way
        could bill the same stage differently.
        """
        for task in self:
            if not task.cycle_stage_id:
                raise UserError(_(
                    "%s is not a delivery cycle stage.", task.display_name))
            if task.stage_reached:
                raise UserError(_(
                    "%s is already marked reached.", task.display_name))
            if task.is_payment_stage and not self.env.user.has_group(
                    'project.group_project_manager'):
                # all-keyword: Odoo's _() refuses a mix of positional and
                # keyword arguments, and would raise here instead of explaining
                raise UserError(_(
                    "Marking %(task)s reached certifies %(pct).2f%% of the "
                    "contract, so it is a project manager's to mark.",
                    task=task.display_name, pct=task.payment_percent))
            task.stage_reached = True
            if task.milestone_id and task.milestone_id.cycle_stage_id:
                task.milestone_id.action_cycle_reach()
            elif task.is_payment_stage:
                task._bill_payment_stage()
        return True

    def _bill_payment_stage(self):
        """Bill the stage. Nothing to bill without contracting billing.

        A company that plans its work this way need not bill it this way: a
        kitchen fit-out runs the same stages and invoices from the order.
        """
        return False


    def write(self, vals):
        """Reach a stage once its last task closes.

        The schedule is only worth writing down if the site respects it, and
        a stage that has to be marked by hand is a stage somebody forgets.
        """
        # cancelling is not claiming the work was inspected, so only a
        # genuine finish is gated
        if not self.env.su and self._is_finishing(vals):
            self.filtered(
                lambda t: t.state not in FINISHED)._assert_checks_complete()
        result = super().write(vals)
        if 'state' in vals:
            self._cycle_reach_finished_stages()
        return result

    def _cycle_reach_finished_stages(self):
        milestones = self.milestone_id.filtered(
            lambda m: m.cycle_stage_id and not m.is_reached
            and m.cycle_stage_id.cycle_id.auto_reach)
        for milestone in milestones:
            open_tasks = milestone.task_ids.filtered(
                lambda t: t.state not in ('1_done', '1_canceled'))
            if open_tasks:
                continue
            milestone.action_cycle_reach()

    @api.depends('check_ids.is_done')
    def _compute_checks(self):
        for task in self:
            done = len(task.check_ids.filtered('is_done'))
            task.check_total = len(task.check_ids)
            task.check_done = done
            task.check_open = len(task.check_ids) - done

    @api.depends('qty_agreed', 'qty_executed')
    def _compute_quantities(self):
        for task in self:
            task.qty_remaining = task.qty_agreed - task.qty_executed
            task.progress_percent = float_round(
                task.qty_executed / task.qty_agreed * 100.0, precision_digits=2
            ) if task.qty_agreed else 0.0

    @api.constrains('qty_executed', 'qty_agreed')
    def _check_executed_within_agreed(self):
        """More built than was agreed is a variation, not a measurement.

        The same rule the certificate enforces on the item: letting the
        board carry a figure the certificate will refuse only moves the
        argument to the end of the month.
        """
        for task in self:
            if not task.qty_agreed:
                continue
            if float_compare(task.qty_executed, task.qty_agreed,
                             precision_digits=3) > 0:
                raise UserError(_(
                    "%(task)s: %(done)s built against %(agreed)s agreed. "
                    "Extra work goes through a variation, which raises the "
                    "item, not through measuring past it.",
                    task=task.display_name, done=task.qty_executed,
                    agreed=task.qty_agreed))

    # ------------------------------------------------------------------
    # the gate
    # ------------------------------------------------------------------
    def _assert_checks_complete(self):
        """A task is not finished while something on its checklist is not.

        The outstanding ones are named: "finish the checklist", said to
        somebody standing on a roof holding a phone, is not an instruction.
        """
        for task in self:
            open_lines = task.check_ids.filtered(lambda c: not c.is_done)
            if not open_lines:
                continue
            raise UserError(_(
                "%(task)s cannot be finished yet: %(open)s of %(total)s "
                "checks are not ticked.\n\n%(detail)s",
                task=task.display_name, open=len(open_lines),
                total=len(task.check_ids),
                detail="\n".join("• %s" % line.name for line in open_lines)))

    @api.model
    def _is_finishing(self, vals):
        """Is this write closing the task?

        Read from the state and from the column together. A form save sends
        both in ONE write, so reading the column alone let a task close with
        its checks unticked - the record then said a supervisor had accepted
        work nobody looked at.
        """
        if vals.get('state') in FINISHED:
            return True
        stage_id = vals.get('stage_id')
        if stage_id:
            stage = self.env['project.task.type'].browse(stage_id)
            return bool(stage.fold)
        return False

    def action_view_checks(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Checks on %s", self.name),
            'res_model': 'construction.task.check',
            'view_mode': 'list,form',
            'domain': [('task_id', '=', self.id)],
            'context': {'default_task_id': self.id},
        }
