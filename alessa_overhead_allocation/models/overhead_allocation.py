from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_is_zero, float_round

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionOverheadAllocation(models.Model):
    """A period-end run that spreads cost pools across live projects."""
    _name = 'construction.overhead.allocation'
    _description = "Overhead Allocation Run"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_to desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       readonly=True, tracking=True)
    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date_from = fields.Date(required=True, tracking=True)
    date_to = fields.Date(required=True, tracking=True)
    date = fields.Date(string="Posting Date", required=True,
                       default=fields.Date.context_today, tracking=True)
    pool_ids = fields.Many2many(
        'construction.overhead.pool', relation='overhead_allocation_pool_rel',
        column1='allocation_id', column2='pool_id', string="Cost Pools",
        required=True)
    project_ids = fields.Many2many(
        'project.project', relation='overhead_allocation_project_rel',
        column1='allocation_id', column2='project_id', string="Projects",
        help="Leave empty to use every project with an analytic account.")

    line_ids = fields.One2many('construction.overhead.allocation.line',
                               'allocation_id', copy=False)
    amount_total = fields.Monetary(compute='_compute_amount_total', store=True)

    state = fields.Selection([
        ('draft', "Draft"),
        ('computed', "Computed"),
        ('approved', "Approved"),
        ('posted', "Posted"),
        ('cancel', "Cancelled"),
    ], default='draft', tracking=True, copy=False)
    prepared_uid = fields.Many2one('res.users', string="Prepared by", readonly=True,
                                   copy=False, default=lambda s: s.env.user)
    approved_uid = fields.Many2one('res.users', string="Reviewed by", readonly=True,
                                   copy=False, tracking=True)
    move_id = fields.Many2one('account.move', string="Journal Entry", readonly=True,
                              copy=False)

    @api.depends('line_ids.amount')
    def _compute_amount_total(self):
        for run in self:
            run.amount_total = sum(run.line_ids.mapped('amount'))

    @api.constrains('date_from', 'date_to')
    def _check_period(self):
        for run in self:
            if run.date_from > run.date_to:
                raise ValidationError(_("The period starts after it ends."))

    # ------------------------------------------------------------------
    def _candidate_projects(self):
        self.ensure_one()
        if self.project_ids:
            projects = self.project_ids
        else:
            projects = self.env['project.project'].search([
                ('account_id', '!=', False),
                ('company_id', 'in', (self.company_id.id, False)),
            ])
        return projects.filtered('account_id')

    def _driver_base(self, pool, projects):
        """Return {project: base value} for the pool's driver."""
        self.ensure_one()
        # sudo: whoever prepares the run reads project cost to size the
        # split, but need not have access to the analytic ledger itself
        AL = self.env['account.analytic.line'].sudo()
        base = {}
        if pool.driver == 'equal':
            return {p: 1.0 for p in projects}
        if pool.driver == 'manual':
            weights = self.env.context.get('overhead_manual_weights', {})
            return {p: weights.get((pool, p), 0.0) for p in projects}
        for project in projects:
            lines = AL.search([
                ('account_id', '=', project.account_id.id),
                ('date', '>=', self.date_from), ('date', '<=', self.date_to),
            ])
            if pool.driver == 'direct_cost':
                # analytic costs are negative; the driver is their magnitude
                base[project] = -sum(a for a in lines.mapped('amount') if a < 0)
            elif pool.driver == 'revenue':
                base[project] = sum(a for a in lines.mapped('amount') if a > 0)
            elif pool.driver == 'headcount':
                if 'employee_id' not in AL._fields:
                    raise UserError(_(
                        "The headcount driver needs timesheets installed."))
                base[project] = float(len(set(
                    lines.filtered('employee_id').mapped('employee_id').ids)))
        return base

    def action_compute(self):
        for run in self:
            if run.state not in ('draft', 'computed'):
                raise UserError(_("Only a draft run can be recomputed."))
            # check this first: once a pool has been allocated it is relieved,
            # so a second run would otherwise report an empty pool and hide the
            # real reason
            run._check_not_already_posted()
            # keep the weights someone typed, but rebuild every line: keeping
            # the manual rows and then adding fresh ones duplicated them
            manual = {(l.pool_id, l.project_id): l.manual_weight
                      for l in run.line_ids if l.manual_weight}
            run.line_ids.unlink()
            projects = run._candidate_projects()
            if not projects:
                raise UserError(_("No project has an analytic account to carry a share."))
            rounding = run.currency_id.rounding or 0.001
            new_lines = []
            for pool in run.pool_ids:
                _balances, pool_total = pool._pool_balances(run.date_from, run.date_to)
                allocatable = float_round(pool_total * pool.allocation_percent / 100.0,
                                          precision_rounding=rounding)
                if float_is_zero(allocatable, precision_digits=3):
                    continue
                base = run.with_context(
                    overhead_manual_weights=manual
                )._driver_base(pool, projects)
                total_base = sum(base.values())
                if float_is_zero(total_base, precision_digits=6):
                    raise UserError(_(
                        "Pool %(pool)s uses %(driver)s, but every project measures "
                        "zero on it in this period, so there is no defensible way "
                        "to split %(amount)s.",
                        pool=pool.name, driver=pool.driver, amount=allocatable))
                running = 0.0
                items = [(p, b) for p, b in base.items()
                         if not float_is_zero(b, precision_digits=6)]
                for index, (project, value) in enumerate(items):
                    share = value / total_base
                    if index == len(items) - 1:
                        # last line absorbs the rounding, so the run always
                        # totals exactly what was taken out of the pool
                        amount = float_round(allocatable - running,
                                             precision_rounding=rounding)
                    else:
                        amount = float_round(allocatable * share,
                                             precision_rounding=rounding)
                        running += amount
                    new_lines.append((0, 0, {
                        'pool_id': pool.id,
                        'project_id': project.id,
                        'base_value': value,
                        'share_percent': share * 100.0,
                        'amount': amount,
                        'manual_weight': manual.get((pool, project), 0.0),
                    }))
            if not new_lines:
                raise UserError(_(
                    "Nothing to allocate: the selected pools hold no cost between "
                    "%(start)s and %(end)s.", start=run.date_from, end=run.date_to))
            run.line_ids = new_lines
            if not run.name or run.name in UNNUMBERED:
                run.name = self.env['ir.sequence'].next_by_code(
                    'construction.overhead.allocation') or _("New")
            run.state = 'computed'

    def action_approve(self):
        for run in self:
            if run.state != 'computed':
                raise UserError(_("Compute the run before reviewing it."))
            if not self.env.su and self.env.user == run.prepared_uid:
                raise UserError(_(
                    "%(user)s prepared this run and cannot also review it. "
                    "Allocation moves cost between projects, so it needs a "
                    "second pair of eyes.", user=self.env.user.display_name))
            run.write({'state': 'approved', 'approved_uid': self.env.uid})

    def action_post(self):
        for run in self:
            if run.state != 'approved':
                raise UserError(_("Only an approved run can be posted."))
            run._check_not_already_posted()
            move = run._create_move()
            move.action_post()
            run.write({'state': 'posted', 'move_id': move.id})

    def _check_not_already_posted(self):
        """A period must not be allocated twice for the same pool.

        The clash is looked for by what is in the ledger, not only by what
        the run says about itself. Reading state alone made this guard
        depend on a field a button could change: a posted run reset to
        draft left its journal entry posted and became invisible here, so
        the same month could be charged again.

        Searched as the system, because it reaches into the journal entry
        and the person computing a run need not be able to read one. A
        guard that returns "no clash" because the reader lacks access is
        worse than no guard: whether a period has already been charged is a
        fact about the company, not about who is looking.
        """
        self.ensure_one()
        clash = self.sudo().search([
            ('id', '!=', self.id),
            ('company_id', '=', self.company_id.id),
            ('date_from', '<=', self.date_to),
            ('date_to', '>=', self.date_from),
            ('pool_ids', 'in', self.pool_ids.ids),
            '|',
                ('state', '=', 'posted'),
                ('move_id.state', '=', 'posted'),
        ], limit=1)
        if clash:
            overlapping = clash.pool_ids & self.pool_ids
            raise UserError(_(
                "%(pools)s was already allocated for an overlapping period by "
                "%(run)s (%(start)s to %(end)s). Allocating again would double "
                "the charge to the projects.",
                pools=", ".join(overlapping.mapped('name')), run=clash.name,
                start=clash.date_from, end=clash.date_to))

    def action_cancel(self):
        for run in self:
            if run.move_id and run.move_id.state == 'posted':
                run.move_id.button_draft()
                run.move_id.button_cancel()
            run.state = 'cancel'

    def action_draft(self):
        """Back to draft, which is refused once the cost is in the ledger.

        This was a bare write from any state at all. Measured on the live
        database: a posted run went to draft on one press, its reviewer's
        stamp was cleared, its journal entry stayed posted - and
        _check_not_already_posted, which only looks for runs in state
        'posted', then saw nothing. The same period could be allocated and
        posted a second time, charging every project twice, with nothing
        written anywhere to say the first run had been reset.

        Reversing a posted run is action_cancel, which puts the journal
        entry back before it changes the run.
        """
        for run in self:
            if run.state == 'posted':
                raise UserError(_(
                    "%(name)s is posted: %(move)s carries the allocated cost "
                    "in the ledger. Cancel the run, which reverses the entry "
                    "first - a draft run with a posted entry behind it can be "
                    "allocated again and charge every project twice.",
                    name=run.name, move=run.move_id.display_name))
            cleared = run.approved_uid
            run.write({'state': 'draft', 'approved_uid': False})
            run.message_post(body=(
                _("Returned to draft. The review by %s is cleared and must "
                  "be given again.", cleared.display_name) if cleared
                else _("Returned to draft.")))

    # ------------------------------------------------------------------
    def _create_move(self):
        """Move the cost; do not invent it.

        Projects are debited with their share, and each pool's own expense
        accounts are credited in proportion to what they contributed, so the
        profit and loss is unchanged in total and no contra account is needed.
        """
        self.ensure_one()
        journal = self.env['account.journal'].search(
            [('type', '=', 'general'), ('company_id', '=', self.company_id.id)],
            limit=1)
        if not journal:
            raise UserError(_("No miscellaneous journal found for %s.",
                              self.company_id.display_name))
        rounding = self.currency_id.rounding or 0.001
        lines = []

        for line in self.line_ids:
            if float_is_zero(line.amount, precision_digits=3):
                continue
            lines.append((0, 0, {
                'name': _("%(pool)s to %(project)s", pool=line.pool_id.name,
                          project=line.project_id.display_name),
                'account_id': line.pool_id.debit_account_id.id,
                'debit': line.amount,
                'credit': 0.0,
                'analytic_distribution': {str(line.project_id.account_id.id): 100.0},
            }))

        for pool in self.pool_ids:
            allocated = sum(self.line_ids.filtered(
                lambda l: l.pool_id == pool).mapped('amount'))
            if float_is_zero(allocated, precision_digits=3):
                continue
            balances, total = pool._pool_balances(self.date_from, self.date_to)
            contributors = [(acc, bal) for acc, bal in balances.items()
                            if not float_is_zero(bal, precision_digits=3)]
            running = 0.0
            for index, (account, balance) in enumerate(contributors):
                if index == len(contributors) - 1:
                    amount = float_round(allocated - running,
                                         precision_rounding=rounding)
                else:
                    amount = float_round(allocated * (balance / total),
                                         precision_rounding=rounding)
                    running += amount
                if float_is_zero(amount, precision_digits=3):
                    continue
                lines.append((0, 0, {
                    'name': _("%s allocated to projects", pool.name),
                    'account_id': account.id,
                    'debit': 0.0,
                    'credit': amount,
                }))

        return self.env['account.move'].create({
            'move_type': 'entry',
            'journal_id': journal.id,
            'date': self.date,
            'ref': _("%(name)s - overhead allocation %(start)s to %(end)s",
                     name=self.name, start=self.date_from, end=self.date_to),
            'company_id': self.company_id.id,
            'line_ids': lines,
        })


class ConstructionOverheadAllocationLine(models.Model):
    _name = 'construction.overhead.allocation.line'
    _description = "Overhead Allocation Line"
    _order = 'allocation_id, pool_id, id'

    allocation_id = fields.Many2one('construction.overhead.allocation',
                                    required=True, ondelete='cascade')
    company_id = fields.Many2one(related='allocation_id.company_id', store=True)
    currency_id = fields.Many2one(related='allocation_id.currency_id')
    state = fields.Selection(related='allocation_id.state', store=True)
    pool_id = fields.Many2one('construction.overhead.pool', required=True,
                              ondelete='restrict')
    driver = fields.Selection(related='pool_id.driver', store=True)
    project_id = fields.Many2one('project.project', required=True,
                                 ondelete='restrict')
    analytic_account_id = fields.Many2one(related='project_id.account_id', store=True)
    base_value = fields.Float(string="Driver Base", digits='Product Price')
    share_percent = fields.Float(string="Share %")
    manual_weight = fields.Float(help="Used when the pool is split by manual weights.")
    amount = fields.Monetary()
