from odoo import _, api, fields, models


class ProjectProject(models.Model):
    """One screen for the project, and three indicators that do not overlap.

    Measured on this database: reading the remaining commitment as ordered
    minus invoiced double counts, because that figure already contains the
    goods received and not invoiced. 7,000 + 2,000 + 3,000 came to 12,000
    against an order of 10,000.

    So the commitment remaining is ordered minus **received**, the received
    and not invoiced stands separately, and the recognised cost stands
    separately again. Those three sum to the order value exactly.

    Odoo's own accrual rule is the reference for the middle one: a purchase
    line is routed by the sign of received minus invoiced, with no clamping,
    and only when the product is storable. A service line's bill is its
    cost, so it never appears as goods awaited.
    """
    _inherit = 'project.project'

    # Written by the contract, not computed from the project. As a stored
    # compute it depended on the project's name, so a contract created
    # afterwards never reached it: three of five jobs were invisible in the
    # Jobs list because the field the list filters on was never filled.
    contract_id = fields.Many2one('construction.contract', copy=False,
                                  readonly=True)
    commitment_remaining = fields.Monetary(
        compute='_compute_commitment', currency_field='currency_id',
        string="Ordered, not received",
        help="Ordered less received. What the vendors still owe us.")
    received_not_invoiced = fields.Monetary(
        compute='_compute_commitment', currency_field='currency_id',
        string="Received, not invoiced",
        help="Signed, as Odoo accrues it: positive is goods awaiting a bill, "
             "negative is billed ahead of receipt - an adjustment owed, not "
             "a zero.")
    purchase_invoiced = fields.Monetary(
        compute='_compute_commitment', currency_field='currency_id',
        string="Invoiced by vendors")
    recognised_revenue = fields.Monetary(
        compute='_compute_commitment', currency_field='currency_id',
        string="Recognised revenue",
        help="The positive side of the same analytic account. Kept separate "
             "because a project's cost and its revenue both live there.")
    recognised_cost = fields.Monetary(
        compute='_compute_commitment', currency_field='currency_id',
        string="Recognised cost",
        help="What the books carry as this project's cost, from its analytic "
             "lines. Not the same as what has been invoiced.")
    # project.project already computes currency_id; redefining it made the
    # field both computed and related, which Odoo warns about

    def _purchase_lines(self):
        """Confirmed purchase lines carrying this project's analytic account."""
        self.ensure_one()
        if not self.account_id:
            return self.env['purchase.order.line']
        key = str(self.account_id.id)
        lines = self.env['purchase.order.line'].search([
            ('state', '=', 'purchase'),
            ('display_type', '=', False),
            ('analytic_distribution', '!=', False),
        ])
        return lines.filtered(lambda l: key in (l.analytic_distribution or {}))

    @api.depends('account_id')
    def _compute_commitment(self):
        for project in self:
            remaining = awaited = invoiced = 0.0
            key = str(project.account_id.id) if project.account_id else None
            for line in project._purchase_lines():
                share = (line.analytic_distribution or {}).get(key, 0.0) / 100.0
                rate = line.price_unit_discounted * share
                remaining += (line.product_qty - line.qty_received) * rate
                invoiced += line.qty_invoiced * rate
                # only the lines Odoo would accrue: a service line's bill is
                # its cost, so it is never goods awaiting a bill
                if line.product_id.is_storable:
                    awaited += (line.qty_received - line.qty_invoiced) * rate
            project.commitment_remaining = remaining
            project.received_not_invoiced = awaited
            project.purchase_invoiced = invoiced
            lines = self.env['account.analytic.line'].search(
                [('account_id', '=', project.account_id.id)]
            ) if project.account_id else self.env['account.analytic.line']
            # cost only. An analytic account carries the project's revenue
            # too, as positive amounts, and summing both gave a recognised
            # cost of -160,865 on a project that had spent 5,850: the
            # customer invoices were being counted as negative cost.
            project.recognised_cost = -sum(
                a for a in lines.mapped('amount') if a < 0.0)
            project.recognised_revenue = sum(
                a for a in lines.mapped('amount') if a > 0.0)

    def action_open_project_control(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Project Control - %s", self.name),
            'res_model': 'project.project',
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(self.env.ref(
                'pc_construction_lifecycle.project_view_form_control').id,
                'form')],
        }
