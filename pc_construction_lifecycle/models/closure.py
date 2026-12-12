from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare

# A record that has not drawn its sequence yet carries a placeholder. The
# check for it must not depend on anybody's language: the placeholder is
# written by one user and read by another, and comparing it with a
# translated string is how a contract kept the name "New" for ever
# instead of becoming CON/2026/0042.
UNNUMBERED = ('/', 'New', "جديد")


class ConstructionProjectClosure(models.Model):
    """Closing the project's books, which is not the same as finishing it.

    Technical completion, handover and financial closure are three states,
    and this is the last of them. It refuses to close over anything still
    open - a purchase order with goods to come, retention never released,
    a certificate not posted - because a closed project that still owes
    money is a report that lies.
    """
    _name = 'construction.project.closure'
    _description = "Project Closure"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(required=True, copy=False, default=lambda s: _("New"),
                       tracking=True)
    contract_id = fields.Many2one('construction.contract', required=True,
                                  index=True, ondelete='cascade',
                                  tracking=True)
    project_id = fields.Many2one(related='contract_id.project_id', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    date = fields.Date(required=True, default=fields.Date.context_today,
                       tracking=True)
    state = fields.Selection(
        [('draft', "Draft"), ('closed', "Closed"), ('reopened', "Reopened")],
        default='draft', required=True, tracking=True)
    closed_uid = fields.Many2one('res.users', string="Closed by",
                                 readonly=True, copy=False)
    closed_on = fields.Datetime(readonly=True, copy=False)
    reopen_reason = fields.Text(tracking=True)
    reopened_uid = fields.Many2one('res.users', string="Reopened by",
                                   readonly=True, copy=False)

    # the final account, computed rather than typed
    original_value = fields.Monetary(compute='_compute_final_account',
                                     string="Original contract")
    variations_value = fields.Monetary(compute='_compute_final_account',
                                       string="Approved variations")
    final_value = fields.Monetary(compute='_compute_final_account',
                                  string="Final contract value")
    certified_to_date = fields.Monetary(compute='_compute_final_account')
    retention_outstanding = fields.Monetary(compute='_compute_final_account')
    actual_cost = fields.Monetary(compute='_compute_final_account')
    margin = fields.Monetary(compute='_compute_final_account')
    margin_percent = fields.Float(compute='_compute_final_account',
                                  string="Margin %")
    blocker_summary = fields.Text(compute='_compute_blockers',
                                  string="What is still open")

    @api.depends('contract_id', 'contract_id.contract_value',
                 'contract_id.certified_to_date')
    def _compute_final_account(self):
        for rec in self:
            c = rec.contract_id
            variations = sum(self.env['construction.change.order'].sudo().search([
                ('contract_id', '=', c.id), ('state', '=', 'approved')
            ]).mapped('amount'))
            rec.original_value = c.original_value or (
                c.contract_value - variations)
            rec.variations_value = variations
            rec.final_value = c.contract_value
            rec.certified_to_date = c.certified_to_date
            rec.retention_outstanding = c.retention_outstanding
            rec.actual_cost = c.actual_cost
            rec.margin = c.certified_to_date - c.actual_cost
            rec.margin_percent = (
                rec.margin / c.certified_to_date * 100.0
                if c.certified_to_date else 0.0)

    # ------------------------------------------------------------------
    def _closure_blockers(self):
        """Everything that must be settled first, named in plain words."""
        self.ensure_one()
        c = self.contract_id
        blockers = []
        # This is the system checking, not the user reading. Being told that
        # a subcontractor certificate is unposted does not require the right
        # to open it, and demanding that right would mean whoever closes a
        # project must be able to see every document on it.
        env = self.env(su=True)

        final = env['construction.handover'].search([
            ('contract_id', '=', c.id), ('handover_type', '=', 'final'),
            ('state', '=', 'accepted')], limit=1)
        if not final:
            blockers.append(_("the works were never finally handed over"))

        if float_compare(c.retention_outstanding, 0.0, precision_digits=3) > 0:
            blockers.append(_(
                "retention of %(amount)s is still held",
                amount=c.currency_id.format(c.retention_outstanding)))

        unposted = c.sudo().certificate_ids.filtered(
            lambda cert: cert.state not in ('posted', 'cancel'))
        if unposted:
            blockers.append(_(
                "%(count)s payment certificate(s) are not posted",
                count=len(unposted)))

        pending = env['construction.change.order'].search_count([
            ('contract_id', '=', c.id), ('state', 'in', ('draft', 'submitted'))])
        if pending:
            blockers.append(_(
                "%(count)s change order(s) await a decision", count=pending))

        open_po = env['purchase.order'].search([
            ('state', '=', 'purchase'),
            ('invoice_status', '!=', 'invoiced'),
            ('order_line.analytic_distribution', '!=', False),
        ]).filtered(lambda po: any(
            str(c.analytic_account_id.id) in (line.analytic_distribution or {})
            for line in po.order_line))
        if open_po:
            blockers.append(_(
                "%(names)s still has goods or bills to come",
                names=", ".join(open_po.mapped('name'))))

        subs = env['construction.subcontract.certificate'].search_count([
            ('subcontract_id.project_id', '=', c.project_id.id),
            ('state', 'not in', ('posted', 'cancel'))])
        if subs:
            blockers.append(_(
                "%(count)s subcontractor certificate(s) are not posted",
                count=subs))

        snags = env['construction.snag'].search_count([
            ('handover_id.contract_id', '=', c.id),
            ('state', 'not in', ('closed', 'waived'))])
        if snags:
            blockers.append(_("%(count)s snag(s) are still open", count=snags))

        return blockers

    @api.depends('contract_id')
    def _compute_blockers(self):
        for rec in self:
            blockers = rec._closure_blockers() if rec.contract_id else []
            rec.blocker_summary = "\n".join(
                f"• {b}" for b in blockers) or _("Nothing outstanding.")

    def action_close(self):
        for rec in self:
            if rec.state == 'closed':
                raise UserError(_("%s is already closed.", rec.name))
            if not self.env.user.has_group(
                    'pc_construction_lifecycle.group_project_closer'):
                raise UserError(_(
                    "Closing a project's books needs the project closure "
                    "right."))
            blockers = rec._closure_blockers()
            if blockers:
                raise UserError(_(
                    "%(name)s cannot be closed:\n\n%(blockers)s\n\n"
                    "A closed project that still owes or is owed money is a "
                    "report that lies.",
                    name=rec.contract_id.name,
                    blockers="\n".join(f"• {b}" for b in blockers)))
            if not rec.name or rec.name in UNNUMBERED:
                rec.name = self.env['ir.sequence'].next_by_code(
                    'construction.project.closure') or _("New")
            rec.write({'state': 'closed', 'closed_uid': self.env.uid,
                       'closed_on': fields.Datetime.now()})
            rec.contract_id.state = 'closed'
            rec.contract_id.sudo().message_post(body=_(
                "<p>Project closed by %(user)s.</p>"
                "<p>Original %(orig)s + variations %(var)s = %(final)s. "
                "Certified %(cert)s, cost %(cost)s, margin %(margin)s "
                "(%(pct).1f%%).</p>",
                user=self.env.user.display_name, orig=rec.original_value,
                var=rec.variations_value, final=rec.final_value,
                cert=rec.certified_to_date, cost=rec.actual_cost,
                margin=rec.margin, pct=rec.margin_percent))
        return True

    def action_reopen(self):
        """Reopening is allowed, with a reason, and it leaves a trail."""
        for rec in self:
            if rec.state != 'closed':
                raise UserError(_("%s is not closed.", rec.name))
            if not self.env.user.has_group(
                    'pc_construction_lifecycle.group_project_closer'):
                raise UserError(_(
                    "Reopening a closed project needs the project closure "
                    "right."))
            if not (rec.reopen_reason or '').strip():
                raise UserError(_(
                    "Reopening a closed project says why, on the record."))
            rec.write({'state': 'reopened', 'reopened_uid': self.env.uid})
            rec.contract_id.state = 'open'
            rec.contract_id.sudo().message_post(body=_(
                "<p>Project reopened by %(user)s: %(reason)s</p>",
                user=self.env.user.display_name, reason=rec.reopen_reason))
        return True
