from odoo import Command
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestCompanyIsolation(TransactionCase):
    """One company's contracts are not another company's business.

    Every model this tree owns carried a company and not one of them was
    isolated by it: the three companies run in separate databases today, so
    nothing leaked, and the day they are consolidated into one database -
    which is the ordinary way an Odoo group is run - every contract, every
    certificate and every estimate would have been readable across all three.

    The rule tolerates a blank company on purpose. Odoo lets a project exist
    without one, and a drawing takes its company from its project, so a
    strict rule would have made 24 of 58 drawings on this database invisible
    - a worse fault than the one being fixed, and a silent one.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.one = cls.env['res.company'].create({'name': "شركة الاختبار الأولى"})
        cls.two = cls.env['res.company'].create({'name': "شركة الاختبار الثانية"})
        cls.customer = cls.env['res.partner'].create({'name': "عميل العزل"})
        cls.insider = cls.env['res.users'].create({
            'name': "موظف الشركة الأولى", 'login': 'isolation.insider',
            'company_id': cls.one.id, 'company_ids': [Command.set([cls.one.id])],
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref('account.group_account_manager').id])],
        })

    def _contract(self, company):
        project = self.env['project.project'].create({
            'name': f"مشروع {company.name}", 'company_id': company.id})
        return self.env['construction.contract'].create({
            'name': f"عقد {company.name}",
            'project_id': project.id,
            'partner_id': self.customer.id,
            'company_id': company.id,
            'contract_value': 50000.0,
        })

    def test_a_contract_of_another_company_is_not_readable(self):
        mine = self._contract(self.one)
        theirs = self._contract(self.two)
        visible = self.env['construction.contract'].with_user(
            self.insider).search([('id', 'in', (mine | theirs).ids)])
        self.assertIn(mine, visible)
        self.assertNotIn(theirs, visible,
                         "a contract of another company was readable")

    def test_the_schedule_of_values_follows_its_contract(self):
        """A line is reached through its contract, so it hides with it."""
        theirs = self._contract(self.two)
        line = self.env['construction.contract.boq'].create({
            'contract_id': theirs.id, 'name': "بند",
            'quantity': 1.0, 'rate': 100.0})
        visible = self.env['construction.contract.boq'].with_user(
            self.insider).search([('id', '=', line.id)])
        self.assertFalse(visible,
                         "another company's bill of quantities was readable")

    def test_a_record_with_no_company_stays_visible(self):
        """The blank the rule tolerates, tested rather than assumed."""
        project = self.env['project.project'].create({
            'name': "مشروع بلا شركة", 'company_id': False})
        discipline = self.env['construction.drawing.discipline'].search(
            [], limit=1) or self.env['construction.drawing.discipline'].create(
                {'name': "عام", 'code': 'GEN'})
        drawing = self.env['construction.drawing'].create({
            'project_id': project.id, 'code': 'ISO-COMPANY-RULE-1',
            'discipline_id': discipline.id,
            'name': "رسم بلا شركة"})
        self.assertFalse(drawing.company_id)
        visible = self.env['construction.drawing'].with_user(
            self.insider).search([('id', '=', drawing.id)])
        self.assertEqual(visible, drawing,
                         "a company-less drawing was hidden from everybody")
