"""The wage protection file: three decimals, and it foots.

A bank refuses a Kuwaiti salary file whole for one malformed line, days
later, without saying which. So the things tested here are the things that
get a file refused: a missing account, a truncated amount, a total that
does not match the lines above it.
"""
import base64
import csv
import io
from datetime import date

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestKwWps(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.write({
            'kw_wps_employer_id': 'EMP-00917',
            'kw_wps_employer_bank_code': 'KFH',
            'kw_wps_employer_account': 'KW91KFHO0000000000009170001000',
        })
        cls.structure = cls.env['hr.payroll.structure'].search([], limit=1)
        if not cls.structure:
            cls.structure = cls.env['hr.payroll.structure'].create(
                {'name': 'Kuwait test structure'})

        def employee(name, civil, iban, bank, wage):
            emp = cls.env['hr.employee'].create({
                'name': name, 'civil_id': civil, 'kw_iban': iban,
                'kw_bank_code': bank})
            emp.sudo().version_id.write({
                'wage': wage, 'contract_date_start': date(2020, 1, 1)})
            return emp

        cls.one = employee('عبدالله كريم', '280010112345',
                           'KW81CBKU0000000000001234560101', 'KFH', 1200.500)
        cls.two = employee('نواف سالم', '291020198765',
                           'KW41NBOK0000000000009876540202', 'NBK', 333.333)
        cls.no_iban = employee('بلا حساب', '277030155555', False, 'BOUBYAN',
                               450.0)

        # NOT cls.run: TestCase.run is the method unittest calls to execute
        # the test, and shadowing it with a recordset kills the whole suite
        # with "'hr.payslip.run' object is not callable" - no failures
        # reported, just a count of zero.
        cls.payslip_run = cls.env['hr.payslip.run'].create({
            'name': 'رواتب الاختبار',
            'date_start': date(2026, 11, 1),
            'date_end': date(2026, 11, 30),
        })

    def _payslip(self, employee, net, basic=None, gross=None):
        """A payslip with the figures the file reads, posted as validated."""
        slip = self.env['hr.payslip'].create({
            'name': 'Slip %s' % employee.name,
            'employee_id': employee.id,
            'date_from': date(2026, 11, 1),
            'date_to': date(2026, 11, 30),
            'struct_id': self.structure.id,
            'payslip_run_id': self.payslip_run.id,
        })
        # the file reads basic, gross and net; writing them directly keeps
        # the test about the file rather than about rule configuration
        slip.write({'state': 'validated'})
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE hr_payslip SET net_wage=%s, basic_wage=%s, gross_wage=%s "
            "WHERE id=%s", (net, basic if basic is not None else net,
                            gross if gross is not None else net, slip.id))
        slip.invalidate_recordset(['net_wage', 'basic_wage', 'gross_wage'])
        return slip

    def _wizard(self, **kw):
        values = {'payslip_run_id': self.payslip_run.id, 'bank_format': 'kfh'}
        values.update(kw)
        return self.env['hr.kw.wps.export'].create(values)

    def _read_file(self, wizard):
        action = wizard.action_generate()
        attachment = self.env['ir.attachment'].search(
            [('res_model', '=', 'hr.payslip.run'),
             ('res_id', '=', self.payslip_run.id)], order='id desc', limit=1)
        self.assertIn(str(attachment.id), action['url'])
        text = attachment.raw.decode('utf-8-sig')
        return list(csv.reader(io.StringIO(text))), attachment

    # ------------------------------------------------------------------
    def test_the_file_carries_three_decimals(self):
        """1,200.500 must not arrive as 1,200.50 or 1,200.5."""
        self._payslip(self.one, 1200.500)
        rows, _att = self._read_file(self._wizard())
        body = [r for r in rows[1:] if r and r[0] and r[0] != 'TOTAL']
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0][8], '1200.500',
                         "net pay at three decimals, fils intact")

    def test_an_awkward_third_decimal_survives(self):
        self._payslip(self.two, 333.333)
        rows, _att = self._read_file(self._wizard())
        nets = [r[8] for r in rows[1:] if r and r[0] and r[0] != 'TOTAL']
        self.assertIn('333.333', nets)

    def test_the_total_line_foots_to_the_rows(self):
        self._payslip(self.one, 1200.500)
        self._payslip(self.two, 333.333)
        rows, _att = self._read_file(self._wizard())
        body = [r for r in rows[1:] if r and r[0] and r[0] != 'TOTAL']
        total_row = [r for r in rows if r and r[0] == 'TOTAL'][0]
        self.assertEqual(int(total_row[1]), len(body))
        self.assertAlmostEqual(
            float(total_row[8]), sum(float(r[8]) for r in body), 3,
            "the control line a bank reconciles against")
        self.assertEqual(total_row[8], '1533.833')

    def test_every_kuwait_field_is_in_the_row(self):
        self._payslip(self.one, 1000.000, basic=800.000, gross=1100.000)
        rows, _att = self._read_file(self._wizard())
        header = rows[0]
        for column in ('Civil ID', 'Bank Code', 'IBAN', 'Basic',
                       'Allowances', 'Deductions', 'Net Pay'):
            self.assertIn(column, header)
        row = [r for r in rows[1:] if r and r[0] and r[0] != 'TOTAL'][0]
        values = dict(zip(header, row))
        self.assertEqual(values['Civil ID'], '280010112345')
        self.assertEqual(values['Bank Code'], 'KFH')
        self.assertEqual(values['IBAN'], 'KW81CBKU0000000000001234560101')
        self.assertEqual(values['Basic'], '800.000')
        self.assertEqual(values['Allowances'], '300.000',
                         "gross less basic")
        self.assertEqual(values['Deductions'], '100.000',
                         "gross less net")

    def test_each_bank_gets_the_column_it_asks_for(self):
        self._payslip(self.one, 1000.0)
        kfh, _a = self._read_file(self._wizard(bank_format='kfh'))
        self.assertIn('Employer ID', kfh[0])
        nbk, _b = self._read_file(self._wizard(bank_format='nbk'))
        self.assertIn('Debit Account', nbk[0])
        boubyan, _c = self._read_file(self._wizard(bank_format='boubyan'))
        self.assertIn('Employer ID', boubyan[0])
        self.assertIn('Salary Month', boubyan[0])
        generic, _d = self._read_file(self._wizard(bank_format='generic'))
        self.assertNotIn('Employer ID', generic[0])

    def test_a_missing_iban_is_named_before_the_file_is_built(self):
        self._payslip(self.no_iban, 450.0)
        wizard = self._wizard()
        wizard._onchange_run()
        self.assertTrue(wizard.warning)
        self.assertIn('بلا حساب', wizard.warning)

    def test_the_count_and_total_are_shown_before_generating(self):
        self._payslip(self.one, 1200.500)
        self._payslip(self.two, 333.333)
        wizard = self._wizard()
        wizard._onchange_run()
        self.assertEqual(wizard.line_count, 2)
        self.assertAlmostEqual(wizard.total_net, 1533.833, 3)

    def test_draft_payslips_are_left_out_unless_asked_for(self):
        self._payslip(self.one, 1200.500)
        draft = self.env['hr.payslip'].create({
            'name': 'draft slip', 'employee_id': self.two.id,
            'date_from': date(2026, 11, 1), 'date_to': date(2026, 11, 30),
            'struct_id': self.structure.id, 'payslip_run_id': self.payslip_run.id})
        self.assertEqual(draft.state, 'draft')
        wizard = self._wizard()
        wizard._onchange_run()
        self.assertEqual(wizard.line_count, 1, "the draft is excluded")
        both = self._wizard(only_validated=False)
        both._onchange_run()
        self.assertEqual(both.line_count, 2)

    def test_an_empty_batch_is_refused(self):
        empty = self.env['hr.payslip.run'].create({
            'name': 'فارغة', 'date_start': date(2026, 10, 1),
            'date_end': date(2026, 10, 31)})
        wizard = self._wizard(payslip_run_id=empty.id)
        with self.assertRaises(UserError):
            wizard.action_generate()

    def test_the_file_is_attached_to_the_batch_and_logged(self):
        self._payslip(self.one, 1200.500)
        _rows, attachment = self._read_file(self._wizard())
        self.assertEqual(attachment.res_model, 'hr.payslip.run')
        self.assertEqual(attachment.res_id, self.payslip_run.id)
        self.assertTrue(attachment.name.startswith('WPS_KFH_'))
        self.assertTrue(
            any('1200.500' in (m.body or '') for m in self.payslip_run.message_ids),
            "the total is on the record, so the file can be reconciled later")
