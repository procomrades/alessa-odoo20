"""Kuwait wage protection and bank transfer files.

Ported from pc_hr_procomrades/pc_hr_wps (Odoo 19), which carried a
universal bank CSV, a universal Excel and the UAE SIF. Two things had to
change for Kuwait rather than being carried over:

* that wizard rounds net pay to TWO decimals. The dinar is a thousand
  fils, so two decimals silently drop up to 9 fils a head - on a crew of
  three hundred that is real money, and a bank file that does not foot to
  the payroll is rejected or, worse, paid wrong. Every figure here is
  written at three.
* there was no Kuwait format at all. KFH, NBK and Boubyan each take a
  different layout, and the file is refused whole for one malformed
  line, days later, without saying which line.

The payslip states are Odoo 20's: draft, validated, paid, cancel. The
source filtered a 'done' state that no longer exists, which would have
silently exported nothing.
"""
import csv
import io

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class HrKwWpsExport(models.TransientModel):
    _name = 'hr.kw.wps.export'
    _description = "Kuwait WPS / Bank Salary File"

    payslip_run_id = fields.Many2one(
        'hr.payslip.run', string="دفعة الرواتب", required=True)
    company_id = fields.Many2one(
        'res.company', related='payslip_run_id.company_id')
    currency_id = fields.Many2one(related='company_id.currency_id')
    bank_format = fields.Selection([
        ('kfh', "بيت التمويل الكويتي (KFH)"),
        ('nbk', "بنك الكويت الوطني (NBK)"),
        ('boubyan', "بنك بوبيان (Boubyan)"),
        ('generic', "ملف عام لأي بنك"),
    ], string="صيغة البنك", required=True, default='kfh')
    only_validated = fields.Boolean(
        string="المعتمدة والمدفوعة فقط", default=True,
        help="تُستثنى المسوّدات. ملف الأجور يُرسل عن رواتب أُقرّت.")
    line_count = fields.Integer(string="عدد الموظفين", readonly=True)
    total_net = fields.Monetary(string="إجمالي الصافي", readonly=True)
    warning = fields.Html(string="تحذير", readonly=True)

    @api.onchange('payslip_run_id', 'only_validated')
    def _onchange_run(self):
        """Count and total before the file is asked for.

        A wage file is checked against a figure the payroll clerk already
        has in his head. Showing the count and the total here is what lets
        him notice that four men are missing before the bank does.
        """
        for wizard in self:
            slips = wizard._slips(raise_if_empty=False)
            wizard.line_count = len(slips)
            wizard.total_net = sum(slips.mapped('net_wage'))
            wizard.warning = wizard._warnings(slips)

    def _slips(self, raise_if_empty=True):
        self.ensure_one()
        slips = self.payslip_run_id.slip_ids
        if self.only_validated:
            slips = slips.filtered(lambda s: s.state in ('validated', 'paid'))
        if not slips and raise_if_empty:
            raise UserError(_(
                "لا رواتب في هذه الدفعة تُصدَّر. والمسوّدات مستثناة "
                "بالاختيار أعلاه."))
        return slips.sorted(lambda s: s.employee_id.name or '')

    def _warnings(self, slips):
        """Who would go into the file wrong, said before it is built."""
        self.ensure_one()
        problems = []
        no_iban = slips.employee_id.filtered(lambda e: not e._kw_wps_iban())
        if no_iban:
            problems.append(_(
                "%(count)s موظفاً بلا آيبان: %(names)s. البنك يرفض السطر "
                "بلا حساب.", count=len(no_iban),
                names="، ".join(no_iban.mapped('name')[:6])))
        no_civil = slips.employee_id.filtered(
            lambda e: not (e.sudo().civil_id or '').strip())
        if no_civil:
            problems.append(_(
                "%(count)s موظفاً بلا رقم مدني: %(names)s.",
                count=len(no_civil),
                names="، ".join(no_civil.mapped('name')[:6])))
        no_bank = slips.employee_id.filtered(lambda e: not e.sudo().kw_bank_code)
        if no_bank:
            problems.append(_(
                "%(count)s موظفاً بلا بنك محدد: %(names)s.",
                count=len(no_bank),
                names="، ".join(no_bank.mapped('name')[:6])))
        if not problems:
            return False
        return "<ul>%s</ul>" % "".join("<li>%s</li>" % p for p in problems)

    # ------------------------------------------------------------------
    def _amount(self, value):
        """Three decimals, always, and as a string so nothing re-rounds it."""
        currency = self.currency_id or self.company_id.currency_id
        return "%.3f" % currency.round(value or 0.0)

    def _rows(self, slips):
        """One row per payslip, with every Kuwait field a bank asks for."""
        self.ensure_one()
        rows = []
        for slip in slips:
            employee = slip.employee_id.sudo()
            allowances = slip.gross_wage - slip.basic_wage
            deductions = slip.gross_wage - slip.net_wage
            rows.append({
                'code': employee.registration_number or str(employee.id),
                'name': employee.name or '',
                'civil_id': (employee.civil_id or '').strip(),
                'bank': employee.kw_bank_code or '',
                'iban': employee._kw_wps_iban(),
                'basic': self._amount(slip.basic_wage),
                'allowances': self._amount(allowances),
                'deductions': self._amount(deductions),
                'net': self._amount(slip.net_wage),
                'net_value': slip.net_wage or 0.0,
            })
        return rows

    def _header_fields(self):
        return ['Employee Code', 'Employee Name', 'Civil ID', 'Bank Code',
                'IBAN', 'Basic', 'Allowances', 'Deductions', 'Net Pay',
                'Currency']

    def _build_kfh(self, rows):
        """KFH takes the employer reference on every line."""
        return self._build_csv(
            rows, extra_header=['Employer ID'],
            extra=lambda r: [self.company_id.kw_wps_employer_id or ''])

    def _build_nbk(self, rows):
        """NBK takes the debit account on every line."""
        return self._build_csv(
            rows, extra_header=['Debit Account'],
            extra=lambda r: [self.company_id.kw_wps_employer_account or ''])

    def _build_boubyan(self, rows):
        """Boubyan takes the employer reference and the period."""
        run = self.payslip_run_id
        return self._build_csv(
            rows, extra_header=['Employer ID', 'Salary Month'],
            extra=lambda r: [self.company_id.kw_wps_employer_id or '',
                             (run.date_end or fields.Date.today()).strftime(
                                 '%Y-%m')])

    def _build_generic(self, rows):
        return self._build_csv(rows)

    def _build_csv(self, rows, extra_header=None, extra=None):
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        currency = (self.currency_id or self.company_id.currency_id).name
        writer.writerow(self._header_fields() + (extra_header or []))
        for row in rows:
            writer.writerow([
                row['code'], row['name'], row['civil_id'], row['bank'],
                row['iban'], row['basic'], row['allowances'],
                row['deductions'], row['net'], currency,
            ] + (extra(row) if extra else []))
        # the control line a bank reconciles the file against
        writer.writerow([])
        writer.writerow(['TOTAL', len(rows), '', '', '', '', '', '',
                         self._amount(sum(r['net_value'] for r in rows)),
                         currency] + ([''] * len(extra_header or [])))
        return buffer.getvalue().encode('utf-8-sig')

    def action_generate(self):
        self.ensure_one()
        slips = self._slips()
        rows = self._rows(slips)
        builder = {
            'kfh': self._build_kfh, 'nbk': self._build_nbk,
            'boubyan': self._build_boubyan, 'generic': self._build_generic,
        }[self.bank_format]
        content = builder(rows)
        run = self.payslip_run_id
        filename = 'WPS_%s_%s_%s.csv' % (
            self.bank_format.upper(),
            (self.company_id.name or 'company').replace(' ', '_'),
            run.date_end or fields.Date.today())
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'raw': content,
            'res_model': run._name,
            'res_id': run.id,
            'mimetype': 'text/csv',
        })
        warning = self._warnings(slips)
        run.message_post(
            body=_("أُنشئ ملف الأجور %(file)s: %(count)s موظفاً، إجمالي "
                   "%(total)s.%(warning)s",
                   file=filename, count=len(rows),
                   total=self._amount(sum(r['net_value'] for r in rows)),
                   warning=warning or ''),
            attachment_ids=attachment.ids)
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }


class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    def action_kw_wps_export(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("ملف حماية الأجور"),
            'res_model': 'hr.kw.wps.export',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_payslip_run_id': self.id},
        }
