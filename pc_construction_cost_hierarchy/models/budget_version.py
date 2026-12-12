from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionBudgetVersion(models.Model):
    """A budget as it stood when somebody approved it.

    A project's budget is not one number that keeps changing: it is a baseline
    that was agreed, and a series of changes that were each agreed after it.
    Overwriting the baseline loses the only figure worth comparing against,
    which is what it was agreed to cost before the changes started.

    So a version is approved once and then never edited. A change is a new
    version that says what it changes, why, and which version it follows.
    """
    _name = 'construction.budget.version'
    _description = "Project Budget Version"
    _order = 'project_id, sequence desc, id desc'
    _inherit = ['mail.thread']

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       tracking=True)
    sequence = fields.Integer(default=0, copy=False,
                              help="The order of versions on a project.")
    project_id = fields.Many2one('project.project', required=True, index=True,
                                 ondelete='cascade', tracking=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(string="Effective From", required=True,
                       default=fields.Date.context_today, tracking=True)
    state = fields.Selection(
        [('draft', "Draft"), ('approved', "Approved"),
         ('superseded', "Superseded"), ('cancel', "Cancelled")],
        default='draft', required=True, tracking=True)

    # recorded by the approval, never typed
    approved_uid = fields.Many2one('res.users', string="Approved by",
                                   readonly=True, copy=False, tracking=True)
    approved_on = fields.Datetime(string="Approved on", readonly=True,
                                  copy=False, tracking=True)
    reason = fields.Text(
        string="Reason for the change",
        help="Why this version replaces the one before it.")
    previous_version_id = fields.Many2one(
        'construction.budget.version', string="Follows", readonly=True,
        copy=False, ondelete='restrict')
    line_ids = fields.One2many('construction.cost.node.budget', 'version_id',
                               string="Budget Lines", copy=True,
                               help="A revision starts as a copy of the "
                                    "version it follows, so the change is "
                                    "made against what was agreed.")
    amount_total = fields.Monetary(compute='_compute_amount_total', store=True)
    is_effective = fields.Boolean(compute='_compute_is_effective', store=True,
                                  string="In force")

    @api.depends('line_ids.amount')
    def _compute_amount_total(self):
        for version in self:
            version.amount_total = sum(version.line_ids.mapped('amount'))

    @api.depends('state')
    def _compute_is_effective(self):
        """Approved and not yet replaced. Exactly one per project, or none."""
        for version in self:
            version.is_effective = version.state == 'approved'

    _one_effective = models.Constraint(
        "EXCLUDE (project_id WITH =) WHERE (is_effective)",
        "A project can have only one budget version in force.")

    # ------------------------------------------------------------------
    # approval
    # ------------------------------------------------------------------
    def action_approve(self):
        """Approve this version, and retire the one it follows.

        The approver and the moment are recorded from who pressed this and
        when, not from fields a user can fill in: an approval nobody made is
        worse than no approval at all.
        """
        if not self.env.user.has_group(
                'pc_construction_cost_hierarchy.group_budget_approver'):
            raise UserError(_(
                "Approving a budget fixes what the project is agreed to cost, "
                "so it needs the budget approver right. Editing the project "
                "is not the same permission."))
        for version in self:
            if version.state != 'draft':
                raise UserError(_("Only a draft version can be approved."))
            if not version.line_ids:
                raise UserError(_(
                    "%s has no budget lines, so there is nothing to approve.",
                    version.name))
            current = version._effective_version()
            if current and not (version.reason or '').strip():
                raise UserError(_(
                    "%(name)s replaces %(current)s, so it has to say why.",
                    name=version.name, current=current.name))
            if not version.name or version.name in UNNUMBERED:
                version.name = self.env['ir.sequence'].next_by_code(
                    'construction.budget.version') or _("New")
            if current:
                current.state = 'superseded'
                version.previous_version_id = current.id
                version.sequence = current.sequence + 1
            version.write({
                'state': 'approved',
                'approved_uid': self.env.uid,
                'approved_on': fields.Datetime.now(),
            })
        return True

    def _effective_version(self):
        self.ensure_one()
        return self.search([('project_id', '=', self.project_id.id),
                            ('state', '=', 'approved'),
                            ('id', '!=', self._origin.id)], limit=1)

    def action_new_revision(self):
        """Copy this version into a draft to be changed and approved."""
        self.ensure_one()
        draft = self.copy({
            'name': _("New"),
            'state': 'draft',
            'date': fields.Date.context_today(self),
            'approved_uid': False,
            'approved_on': False,
            'previous_version_id': False,
            'reason': False,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': draft.id,
            'view_mode': 'form',
        }

    def action_cancel(self):
        for version in self:
            if version.state == 'approved':
                raise UserError(_(
                    "%s is in force. Approve a new version instead of "
                    "cancelling this one.", version.name))
            version.state = 'cancel'

    # ------------------------------------------------------------------
    # an approved version is a record of what was agreed
    # ------------------------------------------------------------------
    EDITABLE_WHEN_APPROVED = {'state', 'previous_version_id', 'sequence',
                              'message_ids', 'message_follower_ids',
                              'message_main_attachment_id', 'is_effective',
                              'amount_total', 'write_date', 'write_uid'}

    def write(self, vals):
        """Guard the state transitions as well as the fields.

        'state' has to stay writable so a version can be superseded, which
        left a way back to draft. Only the transitions the workflow makes are
        allowed.
        """
        new_state = vals.get('state')
        if new_state:
            allowed = {
                'draft': {'approved', 'cancel'},
                'approved': {'superseded'},
                'superseded': set(),
                'cancel': {'draft'},
            }
            for version in self:
                if new_state != version.state and \
                        new_state not in allowed.get(version.state, set()):
                    raise UserError(_(
                        "%(name)s cannot go from %(old)s to %(new)s. An "
                        "approved budget is not un-approved: approve a new "
                        "version instead.",
                        name=version.name, old=version.state, new=new_state))
        """Refuse to change an approved version, from anywhere.

        Not a readonly attribute on a form: readonly stops the form and
        nothing else. An import, a server action or a line of code would walk
        straight past it, and the baseline would change with no trace.
        """
        touched = set(vals) - self.EDITABLE_WHEN_APPROVED
        if touched:
            frozen = self.filtered(lambda v: v.state in ('approved', 'superseded'))
            if frozen:
                raise UserError(_(
                    "%(names)s %(verb)s already approved. A budget that was "
                    "agreed is not edited: approve a new version instead.",
                    names=", ".join(frozen.mapped('name')),
                    verb=_("was") if len(frozen) == 1 else _("were")))
        return super().write(vals)

    def unlink(self):
        frozen = self.filtered(lambda v: v.state in ('approved', 'superseded'))
        if frozen:
            raise UserError(_(
                "%s was approved and cannot be deleted. It is the record of "
                "what was agreed.", ", ".join(frozen.mapped('name'))))
        return super().unlink()

    @api.constrains('approved_uid', 'approved_on', 'state')
    def _check_approval_is_recorded_not_typed(self):
        for version in self:
            if version.state == 'draft' and (version.approved_uid or version.approved_on):
                raise ValidationError(_(
                    "%s is a draft but carries an approval. Approval is "
                    "recorded by approving, not entered.", version.name))
