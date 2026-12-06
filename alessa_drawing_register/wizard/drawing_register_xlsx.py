import io

from odoo import _, fields, models
from odoo.tools import BinaryBytes
from odoo.exceptions import UserError

try:
    import xlsxwriter
except ImportError:                                     # pragma: no cover
    xlsxwriter = None

TYPE_LABELS = {
    'shop': "Shop Drawing",
    'ifc': "Issued for Construction",
    'asbuilt': "As-Built",
}
STATE_LABELS = {
    'draft': "Draft",
    'submitted': "Submitted",
    'approved': "Approved",
    'approved_comments': "Approved with Comments",
    'rejected': "Rejected",
}


class DrawingRegisterXlsx(models.TransientModel):
    _name = 'construction.drawing.register.xlsx'
    _description = "Drawing Register Export"

    project_id = fields.Many2one('project.project', required=True)
    discipline_ids = fields.Many2many(
        'construction.drawing.discipline',
        # the generated name would exceed PostgreSQL's 63-character limit
        relation='drawing_xlsx_discipline_rel',
        column1='wizard_id', column2='discipline_id')
    drawing_type = fields.Selection(
        [('shop', "Shop Drawing"), ('ifc', "Issued for Construction"),
         ('asbuilt', "As-Built")], string="Type")
    only_overdue = fields.Boolean(string="Overdue submissions only")
    file_data = fields.Binary(readonly=True, attachment=False)
    file_name = fields.Char(readonly=True)

    def _drawing_domain(self):
        self.ensure_one()
        domain = [('project_id', '=', self.project_id.id)]
        if self.discipline_ids:
            domain.append(('discipline_id', 'in', self.discipline_ids.ids))
        if self.drawing_type:
            domain.append(('drawing_type', '=', self.drawing_type))
        if self.only_overdue:
            domain.append(('is_overdue', '=', True))
        return domain

    def action_export(self):
        self.ensure_one()
        if xlsxwriter is None:
            raise UserError(_(
                "The xlsxwriter library is not available on this server, so the "
                "Excel register cannot be produced. The PDF register still works."))
        drawings = self.env['construction.drawing'].search(
            self._drawing_domain(), order='discipline_id, code')
        if not drawings:
            raise UserError(_("No drawings match those criteria."))

        stream = io.BytesIO()
        book = xlsxwriter.Workbook(stream, {'in_memory': True})
        title = book.add_format({'bold': True, 'font_size': 14})
        header = book.add_format({
            'bold': True, 'bg_color': '#1F4E66', 'font_color': 'white',
            'border': 1, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
        cell = book.add_format({'border': 1, 'valign': 'top'})
        date_fmt = book.add_format({'border': 1, 'num_format': 'yyyy-mm-dd',
                                    'valign': 'top'})
        late = book.add_format({'border': 1, 'valign': 'top',
                                'bg_color': '#FDE2E1', 'font_color': '#9C1F18'})

        sheet = book.add_worksheet("Drawing Register")
        if (self.env.lang or '').startswith('ar'):
            sheet.right_to_left()
        sheet.write(0, 0, _("Drawing Register"), title)
        sheet.write(1, 0, _("Project: %s", self.project_id.display_name))
        sheet.write(2, 0, _("Produced: %s", fields.Date.context_today(self)))

        columns = [
            (_("Drawing No."), 18), (_("Title"), 42), (_("Discipline"), 16),
            (_("Type"), 22), (_("Rev."), 8), (_("Status"), 22),
            (_("Planned Submission"), 18), (_("First Submitted"), 16),
            (_("Approved"), 14), (_("Revisions"), 10), (_("Overdue"), 10),
        ]
        row = 4
        for col, (label, width) in enumerate(columns):
            sheet.write(row, col, label, header)
            sheet.set_column(col, col, width)
        sheet.freeze_panes(row + 1, 0)

        for drawing in drawings:
            row += 1
            fmt = late if drawing.is_overdue else cell
            sheet.write(row, 0, drawing.code or '', fmt)
            sheet.write(row, 1, drawing.name or '', fmt)
            sheet.write(row, 2, drawing.discipline_id.name or '', fmt)
            sheet.write(row, 3, TYPE_LABELS.get(drawing.drawing_type, ''), fmt)
            sheet.write(row, 4, drawing.current_revision or '', fmt)
            sheet.write(row, 5, STATE_LABELS.get(drawing.state, ''), fmt)
            for col, value in ((6, drawing.planned_submission_date),
                               (7, drawing.first_submitted_date),
                               (8, drawing.approved_date)):
                if value:
                    sheet.write_datetime(row, col, value,
                                         late if drawing.is_overdue else date_fmt)
                else:
                    sheet.write(row, col, '', fmt)
            sheet.write_number(row, 9, drawing.revision_count, fmt)
            sheet.write(row, 10, _("Yes") if drawing.is_overdue else '', fmt)

        # second sheet: the full revision history, so nothing is hidden
        rev_sheet = book.add_worksheet("Revisions")
        rev_cols = [
            (_("Drawing No."), 18), (_("Rev."), 8), (_("Change"), 36),
            (_("Submitted"), 14), (_("Review Due"), 14), (_("Returned"), 14),
            (_("Outcome"), 22), (_("Reviewed By"), 24), (_("Comments"), 48),
        ]
        for col, (label, width) in enumerate(rev_cols):
            rev_sheet.write(0, col, label, header)
            rev_sheet.set_column(col, col, width)
        rev_sheet.freeze_panes(1, 0)
        r = 0
        for rev in drawings.mapped('revision_ids').sorted(
                key=lambda x: (x.drawing_id.code or '', x.sequence)):
            r += 1
            fmt = late if rev.is_review_overdue else cell
            rev_sheet.write(r, 0, rev.drawing_id.code or '', fmt)
            rev_sheet.write(r, 1, rev.name or '', fmt)
            rev_sheet.write(r, 2, rev.description or '', fmt)
            for col, value in ((3, rev.submitted_date), (4, rev.review_due_date),
                               (5, rev.returned_date)):
                if value:
                    rev_sheet.write_datetime(r, col, value,
                                             late if rev.is_review_overdue else date_fmt)
                else:
                    rev_sheet.write(r, col, '', fmt)
            rev_sheet.write(r, 6, STATE_LABELS.get(rev.state, ''), fmt)
            rev_sheet.write(r, 7, rev.reviewer_id.display_name or '', fmt)
            rev_sheet.write(r, 8, rev.comments or '', fmt)

        book.close()
        stream.seek(0)
        # Odoo 20 binary fields take a BinaryValue built from raw bytes,
        # not a base64 string
        self.write({
            'file_data': BinaryBytes(stream.read()),
            'file_name': f"drawing-register-{self.project_id.display_name}.xlsx",
        })
        return {
            'type': 'ir.actions.act_url',
            'url': (f"/web/content/{self._name}/{self.id}/file_data/"
                    f"{self.file_name}?download=true"),
            'target': 'self',
        }
