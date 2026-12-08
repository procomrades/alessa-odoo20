import io
from collections import defaultdict
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import BinaryBytes

try:
    import xlsxwriter
except ImportError:                                     # pragma: no cover
    xlsxwriter = None

# account_type -> (statement, caption en, caption ar, sign for presentation)
CLASSIFICATION = {
    'asset_cash':            ('bs', "Cash and bank", "النقد وما في حكمه", 1),
    'asset_receivable':      ('bs', "Trade receivables", "ذمم مدينة تجارية", 1),
    'asset_current':         ('bs', "Other current assets", "أصول متداولة أخرى", 1),
    'asset_prepayments':     ('bs', "Prepayments", "مصروفات مدفوعة مقدماً", 1),
    'asset_fixed':           ('bs', "Property, plant and equipment", "ممتلكات وآلات ومعدات", 1),
    'asset_non_current':     ('bs', "Other non-current assets", "أصول غير متداولة أخرى", 1),
    'liability_payable':     ('bs', "Trade payables", "ذمم دائنة تجارية", -1),
    'liability_credit_card': ('bs', "Credit cards", "بطاقات ائتمان", -1),
    'liability_current':     ('bs', "Other current liabilities", "خصوم متداولة أخرى", -1),
    'liability_non_current': ('bs', "Non-current liabilities", "خصوم غير متداولة", -1),
    'equity':                ('bs', "Equity", "حقوق الملكية", -1),
    'equity_unaffected':     ('bs', "Retained earnings", "أرباح مرحّلة", -1),
    'income':                ('pl', "Revenue", "الإيرادات", -1),
    'income_other':          ('pl', "Other income", "إيرادات أخرى", -1),
    'expense_direct_cost':   ('pl', "Direct costs", "التكاليف المباشرة", 1),
    'expense':               ('pl', "Operating expenses", "مصروفات تشغيلية", 1),
    'expense_depreciation':  ('pl', "Depreciation", "الإهلاك", 1),
    'off_balance':           ('off', "Off balance sheet", "حسابات نظامية", 1),
}

AGEING_BUCKETS = [
    (0, 30, "0-30"), (31, 60, "31-60"), (61, 90, "61-90"),
    (91, 180, "91-180"), (181, 365, "181-365"), (366, None, "365+"),
]


class MociAuditPack(models.TransientModel):
    _name = 'moci.audit.pack'
    _description = "MOCI Audit Pack"

    company_id = fields.Many2one('res.company', required=True,
                                 default=lambda s: s.env.company)
    date_from = fields.Date(required=True, default=lambda s: s._default_from())
    date_to = fields.Date(required=True, default=fields.Date.context_today)
    include_ledger = fields.Boolean(string="Include general ledger detail",
                                    default=True)
    include_audit_trail = fields.Boolean(string="Include audit trail", default=True)
    prepared_by = fields.Char(default=lambda s: s.env.user.name)
    file_data = fields.Binary(readonly=True)
    file_name = fields.Char(readonly=True)

    @api.model
    def _default_from(self):
        today = fields.Date.context_today(self)
        return today.replace(month=1, day=1)

    # ------------------------------------------------------------------
    # data helpers
    # ------------------------------------------------------------------
    def _lines(self, date_from=None, date_to=None, extra=None):
        """Posted journal items for the company, optionally bounded by date."""
        self.ensure_one()
        domain = [('parent_state', '=', 'posted'),
                  ('company_id', '=', self.company_id.id)]
        if date_from:
            domain.append(('date', '>=', date_from))
        if date_to:
            domain.append(('date', '<=', date_to))
        if extra:
            domain += extra
        return self.env['account.move.line'].sudo().search(domain, order='date, id')

    def _account_movements(self):
        """{account: {'opening', 'debit', 'credit', 'closing'}} for the period."""
        self.ensure_one()
        data = defaultdict(lambda: {'opening': 0.0, 'debit': 0.0, 'credit': 0.0})
        for line in self._lines(date_to=self.date_from - timedelta(days=1)):
            data[line.account_id]['opening'] += line.debit - line.credit
        for line in self._lines(self.date_from, self.date_to):
            data[line.account_id]['debit'] += line.debit
            data[line.account_id]['credit'] += line.credit
        for values in data.values():
            values['closing'] = (values['opening'] + values['debit']
                                 - values['credit'])
        return data

    # ------------------------------------------------------------------
    # workbook
    # ------------------------------------------------------------------
    def action_generate(self):
        self.ensure_one()
        if xlsxwriter is None:
            raise UserError(_(
                "The xlsxwriter library is not available on this server, so the "
                "audit pack cannot be produced."))
        if self.date_from > self.date_to:
            raise UserError(_("The period starts after it ends."))
        if not self._lines(self.date_from, self.date_to):
            raise UserError(_(
                "There are no posted entries between %(start)s and %(end)s, so "
                "there is nothing to hand the auditor.",
                start=self.date_from, end=self.date_to))

        stream = io.BytesIO()
        book = xlsxwriter.Workbook(stream, {'in_memory': True})
        fmt = self._formats(book)
        movements = self._account_movements()

        sheets = [
            (_("Index"), self._sheet_index, (movements,)),
            (_("Trial Balance"), self._sheet_trial_balance, (movements,)),
            (_("Financial Position"), self._sheet_statement, (movements, 'bs')),
            (_("Profit or Loss"), self._sheet_statement, (movements, 'pl')),
            (_("Cash Movement"), self._sheet_cash, (movements,)),
            (_("Fixed Assets"), self._sheet_fixed_assets, (movements,)),
            (_("AR Ageing"), self._sheet_ageing, ('asset_receivable',)),
            (_("AP Ageing"), self._sheet_ageing, ('liability_payable',)),
            (_("Journal Entries"), self._sheet_journal_entries, ()),
        ]
        if self.include_ledger:
            sheets.append((_("General Ledger"), self._sheet_ledger, (movements,)))
        if self._tax_lines():
            sheets.append((_("VAT"), self._sheet_vat, ()))
        if self.include_audit_trail:
            sheets.append((_("Audit Trail"), self._sheet_audit_trail, ()))

        names = [name for name, *_ in sheets]
        # the index lists the rest of the pack, so it needs their names
        sheets[0] = (sheets[0][0], sheets[0][1], (movements, names))
        for name, builder, args in sheets:
            builder(book.add_worksheet(name[:31]), fmt, *args)

        book.close()
        stream.seek(0)
        name = (f"MOCI-audit-pack-{self.company_id.name}-"
                f"{self.date_from}-{self.date_to}.xlsx")
        self.write({'file_data': BinaryBytes(stream.read()), 'file_name': name})
        return {
            'type': 'ir.actions.act_url',
            'url': f"/web/content/{self._name}/{self.id}/file_data/{name}?download=true",
            'target': 'self',
        }

    def _formats(self, book):
        """Cell formats, returned rather than stored: an Odoo recordset will
        not accept arbitrary Python attributes."""
        return {
            'title': book.add_format({'bold': True, 'font_size': 15}),
            'sub': book.add_format({'font_size': 10, 'italic': True,
                                    'font_color': '#555555'}),
            'head': book.add_format({
                'bold': True, 'bg_color': '#1F4E66', 'font_color': 'white',
                'border': 1, 'align': 'center', 'valign': 'vcenter',
                'text_wrap': True}),
            'group': book.add_format({'bold': True, 'bg_color': '#DCE6F1',
                                      'border': 1}),
            'cell': book.add_format({'border': 1}),
            'num': book.add_format({'border': 1, 'num_format': '#,##0.000'}),
            'num_bold': book.add_format({'border': 1, 'bold': True,
                                         'num_format': '#,##0.000',
                                         'bg_color': '#DCE6F1'}),
            'date': book.add_format({'border': 1, 'num_format': 'yyyy-mm-dd'}),
            'total': book.add_format({'bold': True, 'top': 6, 'border': 1,
                                      'num_format': '#,##0.000'}),
        }

    def _header(self, sheet, fmt, title_en, title_ar, columns):
        sheet.write(0, 0, title_en, fmt['title'])
        sheet.write(1, 0, title_ar, fmt['title'])
        sheet.write(2, 0, _("%(company)s | %(start)s to %(end)s | %(cur)s",
                            company=self.company_id.name, start=self.date_from,
                            end=self.date_to,
                            cur=self.company_id.currency_id.name), fmt['sub'])
        row = 4
        for col, (label, width) in enumerate(columns):
            sheet.write(row, col, label, fmt['head'])
            sheet.set_column(col, col, width)
        sheet.freeze_panes(row + 1, 0)
        return row + 1

    # ------------------------------------------------------------------
    # sheets
    # ------------------------------------------------------------------
    def _sheet_index(self, sheet, fmt, movements, names):
        sheet.write(0, 0, _("Audit Pack"), fmt['title'])
        sheet.write(1, 0, "حزمة تقارير التدقيق", fmt['title'])
        sheet.set_column(0, 0, 34)
        sheet.set_column(1, 1, 58)
        rows = [
            (_("Company"), self.company_id.name),
            ("الشركة", self.company_id.name),
            (_("Period"), f"{self.date_from} → {self.date_to}"),
            ("الفترة", f"{self.date_from} → {self.date_to}"),
            (_("Currency"), self.company_id.currency_id.name),
            (_("Prepared by"), self.prepared_by or ''),
            (_("Produced on"), str(fields.Date.context_today(self))),
            (_("Basis"), _("Posted journal items only")),
            ("الأساس", "القيود المرحّلة فقط"),
        ]
        row = 3
        for label, value in rows:
            sheet.write(row, 0, label, fmt['group'])
            sheet.write(row, 1, value, fmt['cell'])
            row += 1
        row += 1
        sheet.write(row, 0, _("Contents"), fmt['head'])
        sheet.write(row, 1, "المحتويات", fmt['head'])
        row += 1
        for index, name in enumerate(names, start=1):
            sheet.write(row, 0, f"{index}. {name}", fmt['cell'])
            sheet.write(row, 1, "", fmt['cell'])
            row += 1
        row += 1
        sheet.write(row, 0, _("Note"), fmt['group'])
        sheet.write(row, 1, _(
            "The Cash Movement sheet is a movement schedule read from the ledger. "
            "Classifying cash flows between operating, investing and financing "
            "remains the accountant's judgement."), fmt['cell'])

    def _sheet_trial_balance(self, sheet, fmt, movements):
        row = self._header(
            sheet, fmt, "Trial Balance", "ميزان المراجعة",
            [(_("Code"), 12), (_("Account"), 46), (_("Type"), 22),
             (_("Opening"), 16), (_("Debit"), 16), (_("Credit"), 16),
             (_("Closing"), 16)])
        totals = defaultdict(float)
        for account in sorted(movements, key=lambda a: a.code or ''):
            values = movements[account]
            sheet.write(row, 0, account.code or '', fmt['cell'])
            sheet.write(row, 1, account.name or '', fmt['cell'])
            sheet.write(row, 2, account.account_type or '', fmt['cell'])
            for col, key in ((3, 'opening'), (4, 'debit'),
                             (5, 'credit'), (6, 'closing')):
                sheet.write_number(row, col, values[key], fmt['num'])
                totals[key] += values[key]
            row += 1
        sheet.write(row, 1, _("Total"), fmt['total'])
        for col, key in ((3, 'opening'), (4, 'debit'), (5, 'credit'), (6, 'closing')):
            sheet.write_number(row, col, totals[key], fmt['total'])
        row += 1
        sheet.write(row, 1, _("Debits less credits (must be nil)"), fmt['group'])
        sheet.write_number(row, 4, totals['debit'] - totals['credit'], fmt['num_bold'])

    def _sheet_statement(self, sheet, fmt, movements, statement):
        titles = {
            'bs': ("Statement of Financial Position", "قائمة المركز المالي"),
            'pl': ("Profit or Loss", "قائمة الأرباح والخسائر"),
        }
        row = self._header(
            sheet, fmt, *titles[statement],
            columns=[(_("Caption"), 40), ("البند", 34), (_("Code"), 12),
                     (_("Account"), 42), (_("Amount"), 18)])
        grouped = defaultdict(list)
        for account, values in movements.items():
            rule = CLASSIFICATION.get(account.account_type)
            if not rule or rule[0] != statement:
                continue
            closing = (values['closing'] if statement == 'bs'
                       else values['debit'] - values['credit'])
            if abs(closing) < 0.0005:
                continue
            grouped[(rule[1], rule[2], rule[3])].append((account, closing))

        grand = 0.0
        for (caption_en, caption_ar, sign), entries in grouped.items():
            subtotal = 0.0
            sheet.write(row, 0, caption_en, fmt['group'])
            sheet.write(row, 1, caption_ar, fmt['group'])
            sheet.write(row, 2, "", fmt['group'])
            sheet.write(row, 3, "", fmt['group'])
            sheet.write(row, 4, "", fmt['group'])
            row += 1
            for account, closing in sorted(entries, key=lambda e: e[0].code or ''):
                presented = closing * sign
                sheet.write(row, 0, "", fmt['cell'])
                sheet.write(row, 1, "", fmt['cell'])
                sheet.write(row, 2, account.code or '', fmt['cell'])
                sheet.write(row, 3, account.name or '', fmt['cell'])
                sheet.write_number(row, 4, presented, fmt['num'])
                subtotal += presented
                row += 1
            sheet.write(row, 3, _("%s - subtotal", caption_en), fmt['num_bold'])
            sheet.write_number(row, 4, subtotal, fmt['num_bold'])
            row += 1
            grand += subtotal
        label = (_("Net assets (assets less liabilities and equity)")
                 if statement == 'bs' else _("Result for the period"))
        sheet.write(row + 1, 3, label, fmt['total'])
        sheet.write_number(row + 1, 4,
                           -grand if statement == 'pl' else grand, fmt['total'])

    def _sheet_cash(self, sheet, fmt, movements):
        row = self._header(
            sheet, fmt, "Cash Movement", "حركة النقدية",
            [(_("Code"), 12), (_("Account"), 40), (_("Opening"), 16),
             (_("Receipts"), 16), (_("Payments"), 16), (_("Closing"), 16)])
        cash_accounts = [a for a in movements if a.account_type == 'asset_cash']
        totals = defaultdict(float)
        for account in sorted(cash_accounts, key=lambda a: a.code or ''):
            values = movements[account]
            sheet.write(row, 0, account.code or '', fmt['cell'])
            sheet.write(row, 1, account.name or '', fmt['cell'])
            for col, key in ((2, 'opening'), (3, 'debit'),
                             (4, 'credit'), (5, 'closing')):
                sheet.write_number(row, col, values[key], fmt['num'])
                totals[key] += values[key]
            row += 1
        sheet.write(row, 1, _("Total"), fmt['total'])
        for col, key in ((2, 'opening'), (3, 'debit'), (4, 'credit'), (5, 'closing')):
            sheet.write_number(row, col, totals[key], fmt['total'])
        row += 3
        sheet.write(row, 0, _("Counterpart analysis"), fmt['head'])
        sheet.write(row, 1, "تحليل الطرف المقابل", fmt['head'])
        sheet.write(row, 2, _("Receipts"), fmt['head'])
        sheet.write(row, 3, _("Payments"), fmt['head'])
        row += 1
        cash_ids = {a.id for a in cash_accounts}
        counterpart = defaultdict(lambda: {'in': 0.0, 'out': 0.0})
        for line in self._lines(self.date_from, self.date_to,
                                [('account_id', 'in', list(cash_ids))]):
            for other in line.move_id.line_ids:
                if other.account_id.id in cash_ids:
                    continue
                bucket = counterpart[other.account_id]
                if line.debit:
                    bucket['in'] += other.credit
                else:
                    bucket['out'] += other.debit
        for account in sorted(counterpart, key=lambda a: a.code or ''):
            sheet.write(row, 0, account.code or '', fmt['cell'])
            sheet.write(row, 1, account.name or '', fmt['cell'])
            sheet.write_number(row, 2, counterpart[account]['in'], fmt['num'])
            sheet.write_number(row, 3, counterpart[account]['out'], fmt['num'])
            row += 1
        row += 1
        sheet.write(row, 1, _(
            "Movement schedule read from posted entries. Classification between "
            "operating, investing and financing is the accountant's judgement."),
            fmt['sub'])

    def _sheet_fixed_assets(self, sheet, fmt, movements):
        row = self._header(
            sheet, fmt, "Fixed Assets", "سجل الأصول الثابتة",
            [(_("Reference"), 18), (_("Asset"), 44), (_("Acquired"), 14),
             (_("Cost"), 16), (_("Accumulated Depreciation"), 20),
             (_("Net Book Value"), 18)])
        if 'account.asset' in self.env:
            # The state is filtered in Python, not in the domain: an asset's
            # state is computed from its variants and is not stored, so
            # asking the database for it raises, and the raise came out as
            # the whole workbook failing to generate rather than as one
            # sheet being wrong. A company's asset register is read once a
            # year for this, so reading it whole costs nothing.
            assets = self.env['account.asset'].sudo().search(
                [('company_id', '=', self.company_id.id)]
            ).filtered(lambda a: a.state != 'draft')
            for asset in assets:
                depreciated = getattr(asset, 'value_residual', 0.0)
                cost = getattr(asset, 'original_value', 0.0)
                sheet.write(row, 0, asset.display_name or '', fmt['cell'])
                sheet.write(row, 1, asset.name or '', fmt['cell'])
                if getattr(asset, 'acquisition_date', False):
                    sheet.write_datetime(row, 2, asset.acquisition_date, fmt['date'])
                else:
                    sheet.write(row, 2, '', fmt['cell'])
                sheet.write_number(row, 3, cost, fmt['num'])
                sheet.write_number(row, 4, cost - depreciated, fmt['num'])
                sheet.write_number(row, 5, depreciated, fmt['num'])
                row += 1
            if assets:
                return
        # No asset register installed (or nothing in it): fall back to the
        # fixed-asset and accumulated-depreciation accounts, which is what the
        # ledger can actually evidence.
        sheet.write(row, 0, _("From accounts"), fmt['group'])
        sheet.write(row, 1, _("No asset register installed; summarised from the "
                              "chart of accounts"), fmt['group'])
        for col in range(2, 6):
            sheet.write(row, col, "", fmt['group'])
        row += 1
        cost_total = depreciation_total = 0.0
        for account in sorted((a for a in movements
                               if a.account_type in ('asset_fixed', 'asset_non_current')),
                              key=lambda a: a.code or ''):
            closing = movements[account]['closing']
            if abs(closing) < 0.0005:
                continue
            sheet.write(row, 0, account.code or '', fmt['cell'])
            sheet.write(row, 1, account.name or '', fmt['cell'])
            sheet.write(row, 2, '', fmt['cell'])
            if closing >= 0:
                sheet.write_number(row, 3, closing, fmt['num'])
                sheet.write_number(row, 4, 0.0, fmt['num'])
                cost_total += closing
            else:
                sheet.write_number(row, 3, 0.0, fmt['num'])
                sheet.write_number(row, 4, -closing, fmt['num'])
                depreciation_total += -closing
            sheet.write_number(row, 5, closing, fmt['num'])
            row += 1
        sheet.write(row, 1, _("Total"), fmt['total'])
        sheet.write_number(row, 3, cost_total, fmt['total'])
        sheet.write_number(row, 4, depreciation_total, fmt['total'])
        sheet.write_number(row, 5, cost_total - depreciation_total, fmt['total'])

    def _sheet_ageing(self, sheet, fmt, account_type):
        receivable = account_type == 'asset_receivable'
        row = self._header(
            sheet, fmt,
            "Receivables Ageing" if receivable else "Payables Ageing",
            "أعمار الذمم المدينة" if receivable else "أعمار الذمم الدائنة",
            [(_("Partner"), 40), (_("Account"), 34), (_("Not due"), 15)]
            + [(label, 14) for *_, label in AGEING_BUCKETS]
            + [(_("Total"), 16)])
        lines = self._lines(date_to=self.date_to,
                            extra=[('account_id.account_type', '=', account_type),
                                   ('full_reconcile_id', '=', False)])
        buckets = defaultdict(lambda: defaultdict(float))
        for line in lines:
            residual = line.amount_residual
            if abs(residual) < 0.0005:
                continue
            due = line.date_maturity or line.date
            days = (self.date_to - due).days
            if days <= 0:
                key = 'not_due'
            else:
                key = next((label for start, end, label in AGEING_BUCKETS
                            if days >= start and (end is None or days <= end)), '365+')
            buckets[(line.partner_id, line.account_id)][key] += residual
        keys = ['not_due'] + [label for *_, label in AGEING_BUCKETS]
        totals = defaultdict(float)
        for (partner, account) in sorted(
                buckets, key=lambda k: (k[0].display_name or '', k[1].code or '')):
            values = buckets[(partner, account)]
            sheet.write(row, 0, partner.display_name or _("(no partner)"), fmt['cell'])
            sheet.write(row, 1, f"{account.code} {account.name}", fmt['cell'])
            line_total = 0.0
            for col, key in enumerate(keys, start=2):
                sheet.write_number(row, col, values.get(key, 0.0), fmt['num'])
                totals[key] += values.get(key, 0.0)
                line_total += values.get(key, 0.0)
            sheet.write_number(row, len(keys) + 2, line_total, fmt['num_bold'])
            totals['total'] += line_total
            row += 1
        sheet.write(row, 1, _("Total"), fmt['total'])
        for col, key in enumerate(keys, start=2):
            sheet.write_number(row, col, totals[key], fmt['total'])
        sheet.write_number(row, len(keys) + 2, totals['total'], fmt['total'])

    def _sheet_journal_entries(self, sheet, fmt):
        row = self._header(
            sheet, fmt, "Journal Entries", "كشف القيود",
            [(_("Entry"), 22), (_("Date"), 13), (_("Journal"), 18),
             (_("Reference"), 40), (_("Partner"), 28), (_("Debit"), 15),
             (_("Credit"), 15), (_("Status"), 12)])
        moves = self.env['account.move'].sudo().search([
            ('state', '=', 'posted'), ('company_id', '=', self.company_id.id),
            ('date', '>=', self.date_from), ('date', '<=', self.date_to),
        ], order='date, name')
        debit = credit = 0.0
        for move in moves:
            total_debit = sum(move.line_ids.mapped('debit'))
            total_credit = sum(move.line_ids.mapped('credit'))
            sheet.write(row, 0, move.name or '', fmt['cell'])
            sheet.write_datetime(row, 1, move.date, fmt['date'])
            sheet.write(row, 2, move.journal_id.name or '', fmt['cell'])
            sheet.write(row, 3, move.ref or '', fmt['cell'])
            sheet.write(row, 4, move.partner_id.display_name or '', fmt['cell'])
            sheet.write_number(row, 5, total_debit, fmt['num'])
            sheet.write_number(row, 6, total_credit, fmt['num'])
            sheet.write(row, 7, move.state, fmt['cell'])
            debit += total_debit
            credit += total_credit
            row += 1
        sheet.write(row, 4, _("Total"), fmt['total'])
        sheet.write_number(row, 5, debit, fmt['total'])
        sheet.write_number(row, 6, credit, fmt['total'])

    def _sheet_ledger(self, sheet, fmt, movements):
        row = self._header(
            sheet, fmt, "General Ledger", "دفتر الأستاذ التفصيلي",
            [(_("Code"), 12), (_("Account"), 34), (_("Date"), 13),
             (_("Entry"), 20), (_("Label"), 38), (_("Partner"), 26),
             (_("Debit"), 15), (_("Credit"), 15), (_("Running"), 16)])
        for account in sorted(movements, key=lambda a: a.code or ''):
            values = movements[account]
            if (abs(values['debit']) < 0.0005 and abs(values['credit']) < 0.0005
                    and abs(values['opening']) < 0.0005):
                continue
            sheet.write(row, 0, account.code or '', fmt['group'])
            sheet.write(row, 1, account.name or '', fmt['group'])
            for col in range(2, 8):
                sheet.write(row, col, "", fmt['group'])
            sheet.write(row, 4, _("Opening balance"), fmt['group'])
            sheet.write_number(row, 8, values['opening'], fmt['num_bold'])
            running = values['opening']
            row += 1
            for line in self._lines(self.date_from, self.date_to,
                                    [('account_id', '=', account.id)]):
                running += line.debit - line.credit
                sheet.write(row, 0, '', fmt['cell'])
                sheet.write(row, 1, '', fmt['cell'])
                sheet.write_datetime(row, 2, line.date, fmt['date'])
                sheet.write(row, 3, line.move_id.name or '', fmt['cell'])
                sheet.write(row, 4, line.name or '', fmt['cell'])
                sheet.write(row, 5, line.partner_id.display_name or '', fmt['cell'])
                sheet.write_number(row, 6, line.debit, fmt['num'])
                sheet.write_number(row, 7, line.credit, fmt['num'])
                sheet.write_number(row, 8, running, fmt['num'])
                row += 1
            sheet.write(row, 4, _("Closing balance"), fmt['total'])
            sheet.write_number(row, 8, values['closing'], fmt['total'])
            row += 2

    def _tax_lines(self):
        self.ensure_one()
        return self._lines(self.date_from, self.date_to,
                           [('tax_line_id', '!=', False)])

    def _sheet_vat(self, sheet, fmt):
        row = self._header(
            sheet, fmt, "VAT Summary", "ملخص ضريبة القيمة المضافة",
            [(_("Tax"), 36), (_("Account"), 34), (_("Base"), 18), (_("Tax"), 18)])
        summary = defaultdict(lambda: {'base': 0.0, 'tax': 0.0})
        for line in self._tax_lines():
            bucket = summary[(line.tax_line_id, line.account_id)]
            bucket['tax'] += line.balance
        for line in self._lines(self.date_from, self.date_to,
                                [('tax_ids', '!=', False)]):
            for tax in line.tax_ids:
                summary[(tax, line.account_id)]['base'] += line.balance
        for (tax, account) in sorted(summary, key=lambda k: k[0].name or ''):
            values = summary[(tax, account)]
            sheet.write(row, 0, tax.name or '', fmt['cell'])
            sheet.write(row, 1, f"{account.code} {account.name}", fmt['cell'])
            sheet.write_number(row, 2, values['base'], fmt['num'])
            sheet.write_number(row, 3, values['tax'], fmt['num'])
            row += 1

    def _sheet_audit_trail(self, sheet, fmt):
        row = self._header(
            sheet, fmt, "Audit Trail", "سجل التدقيق",
            [(_("Entry"), 22), (_("Date"), 13), (_("Journal"), 18),
             (_("Created by"), 24), (_("Created on"), 20),
             (_("Last edited by"), 24), (_("Last edited on"), 20),
             (_("Status"), 12)])
        moves = self.env['account.move'].sudo().search([
            ('company_id', '=', self.company_id.id),
            ('date', '>=', self.date_from), ('date', '<=', self.date_to),
        ], order='create_date')
        for move in moves:
            sheet.write(row, 0, move.name or '', fmt['cell'])
            sheet.write_datetime(row, 1, move.date, fmt['date'])
            sheet.write(row, 2, move.journal_id.name or '', fmt['cell'])
            sheet.write(row, 3, move.create_uid.display_name or '', fmt['cell'])
            sheet.write(row, 4, str(move.create_date or ''), fmt['cell'])
            sheet.write(row, 5, move.write_uid.display_name or '', fmt['cell'])
            sheet.write(row, 6, str(move.write_date or ''), fmt['cell'])
            sheet.write(row, 7, move.state, fmt['cell'])
            row += 1
