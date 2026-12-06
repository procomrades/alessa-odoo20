from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class ConstructionPaymentCertificate(models.Model):
    """Measure the certificate from the board the site already updates.

    Before this, the quantity built was recorded twice: once on the task,
    by the people doing the work, and again on the certificate, by the
    surveyor typing it in. Two records of the same measurement disagree
    eventually, and the one that bills the customer is the one nobody on
    site ever saw.
    """
    _inherit = 'construction.payment.certificate'

    def action_measure_from_board(self):
        """Pull each item's executed quantity off its task.

        Only items whose task carries a figure are touched: an item nobody
        has measured on the board is left alone rather than certified at
        zero, which would read as a deliberate measurement of nothing.
        """
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_(
                "%s is no longer a draft, so its measure is fixed.",
                self.name))
        contract = self.contract_id
        if not contract.project_id:
            raise UserError(_(
                "%s has no project, so there is no board to measure from.",
                contract.name))
        tasks = self.env['project.task'].search([
            ('project_id', '=', contract.project_id.id),
            ('sale_line_id', '!=', False),
        ])
        by_code = {}
        for task in tasks:
            code = task.sale_line_id.boq_code
            if code and task.qty_agreed:
                by_code[code] = task
        if not by_code:
            raise UserError(_(
                "No task on %(project)s carries an item reference and an "
                "agreed quantity, so there is nothing to measure. A board "
                "planned from an accepted quotation does.",
                project=contract.project_id.name))

        existing = {line.boq_line_id.id: line for line in self.line_ids}
        values, touched, skipped = [], [], []
        for boq in contract.boq_line_ids:
            task = by_code.get(boq.code)
            if not task:
                skipped.append(boq.name)
                continue
            qty = task.qty_executed
            if float_compare(qty, 0.0, precision_digits=3) <= 0:
                skipped.append(boq.name)
                continue
            line = existing.get(boq.id)
            if line:
                values.append(fields.Command.update(
                    line.id, {'cumulative_qty': qty}))
            else:
                values.append(fields.Command.create({
                    'boq_line_id': boq.id, 'cumulative_qty': qty,
                    'sequence': boq.sequence}))
            touched.append(f"{boq.code or boq.name}: {qty:,.3f}")
        if not values:
            raise UserError(_(
                "Nothing on the board is measured yet. Record what is built "
                "on the tasks, and the certificate follows."))
        self.line_ids = values
        self.message_post(body=_(
            "<p>Measured from the board: %(count)s item(s).</p>"
            "<p>%(detail)s</p>%(skipped)s",
            count=len(touched), detail="<br/>".join(touched),
            skipped=_(
                "<p>Left alone, because the board has no figure for them "
                "yet: %s</p>", ", ".join(skipped)) if skipped else ""))
        return True


class ConstructionPaymentCertificateLine(models.Model):
    """A posted measure is what the board should agree with afterwards."""
    _inherit = 'construction.payment.certificate.line'

    task_id = fields.Many2one(
        'project.task', compute='_compute_task', string="On the board",
        help="The task this item is built under. Opening it shows who "
             "measured the quantity and what was checked.")

    def _compute_task(self):
        for line in self:
            code = line.boq_line_id.code
            project = line.certificate_id.contract_id.project_id
            task = self.env['project.task'].browse()
            if code and project:
                task = self.env['project.task'].search([
                    ('project_id', '=', project.id),
                    ('sale_line_id.boq_code', '=', code),
                ], limit=1)
            line.task_id = task.id or False
