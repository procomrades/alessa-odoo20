"""The tender bond: the gate it holds, and where it goes when we win.

What is tested is the join, not either half: that the bonds register's
facts reach the tender's own submit list, and that winning moves the
obligation onto the contract where the closure gate reads it.
"""
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestTenderBonds(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.client = cls.env['res.partner'].create({'name': 'وزارة الكهرباء'})
        cls.today = fields.Date.context_today(cls.env.user)
        cls.deadline = fields.Datetime.now() + timedelta(days=20)

    def _tender(self, name='TND/BOND/1', **vals):
        values = {
            'name': name, 'title': "محطة تحويل ثانوية",
            'tender_type': 'public_capt', 'client_id': self.client.id,
            'submission_deadline': self.deadline,
            'announcement_date': self.today,
        }
        values.update(vals)
        tender = self.env['construction.tender'].create(values)
        tender.action_purchase_documents()
        tender.checklist_ids.write({'is_ready': True})
        tender.our_bid_amount = 750000.0
        return tender

    def _bond(self, name='LG/TND/0001', expiry=None, **vals):
        values = {
            'name': name, 'partner_id': self.client.id,
            'issuing_bank': 'KFH', 'guarantee_type': 'tender',
            'direction': 'issued', 'amount': 37500.0,
            'cash_margin_amount': 3750.0,
            'issue_date': self.today,
            'expiry_date': expiry or (self.today + timedelta(days=200)),
        }
        values.update(vals)
        return self.env['construction.bank.guarantee'].create(values)

    def _attached(self, tender, **vals):
        """A bond attached to the tender and then put into force.

        In that order, because a guarantee that belongs to nothing is not
        activated - and attaching it is what makes it belong to the tender.
        """
        bond = self._bond(**vals)
        tender.tender_bond_id = bond
        bond.action_activate()
        return bond

    def _contract(self, tender=None):
        plan = self.env['account.analytic.plan'].search(
            [('parent_id', '=', False)], limit=1)
        analytic = self.env['account.analytic.account'].create(
            {'name': 'Tender contract', 'plan_id': plan.id})
        project = self.env['project.project'].create(
            {'name': 'محطة التحويل', 'account_id': analytic.id})
        return self.env['construction.contract'].create({
            'name': 'CON/TND/01', 'project_id': project.id,
            'analytic_account_id': analytic.id,
            'partner_id': self.client.id, 'contract_value': 750000.0,
            'tender_id': tender.id if tender else False,
        })

    def _bond_lines(self, tender):
        return [line for line in tender._submit_blockers()
                if 'كفالة' in line]

    # --- a tender bond needs no contract ---------------------------------
    def test_a_tender_bond_exists_before_any_contract(self):
        """Which is the whole point of one, and why contract_id is not
        required on a guarantee any more."""
        bond = self._bond()
        self.assertFalse(bond.contract_id)
        self.assertEqual(bond.company_id, self.env.company)
        self.assertTrue(bond.currency_id)

    def test_a_guarantee_belonging_to_nothing_is_not_put_into_force(self):
        """Filing one that belongs to nothing yet is an ordinary step - the
        bank issues the letter before it is attached to anything. Putting
        it into force is where it has to belong to a job, or it is a
        commitment to a bank that nothing will ever be charged for."""
        orphan = self.env['construction.bank.guarantee'].create({
            'name': 'LG/ORPHAN', 'partner_id': self.client.id,
            'issuing_bank': 'NBK', 'guarantee_type': 'performance',
            'direction': 'issued', 'amount': 1000.0,
            'issue_date': self.today,
            'expiry_date': self.today + timedelta(days=100)})
        self.assertTrue(orphan._activate_blockers())
        with self.assertRaises(UserError):
            orphan.action_activate()

    def test_a_tender_is_an_owner_so_the_bond_stands_alone(self):
        tender = self._tender()
        bond = self._bond()
        tender.tender_bond_id = bond
        owners = bond._guarantee_owners()
        self.assertFalse(bond.contract_id)
        self.assertIn(tender, [record for group in owners for record in group])

    def test_only_a_tender_bond_may_sit_on_a_tender(self):
        """A performance bond would pass the gate and then be refused at
        the window, which is the costliest place to find out."""
        tender = self._tender()
        wrong = self._bond('LG/WRONG', guarantee_type='performance',
                           contract_id=self._contract().id)
        with self.assertRaises(ValidationError):
            tender.tender_bond_id = wrong

    # --- the gate ---------------------------------------------------------
    def test_the_requirement_is_read_off_the_checklist(self):
        tender = self._tender()
        self.assertTrue(tender.tender_bond_required,
                        "the seeded checklist marks the bond mandatory")

    def test_a_missing_bond_refuses_the_submission(self):
        tender = self._tender()
        said = self._bond_lines(tender)
        self.assertEqual(len(said), 1)
        with self.assertRaises(UserError):
            tender.action_submit()

    def test_a_draft_bond_is_not_a_bond_at_the_bank(self):
        tender = self._tender()
        tender.tender_bond_id = self._bond()
        self.assertEqual(tender.tender_bond_state, 'draft')
        self.assertTrue(self._bond_lines(tender))
        with self.assertRaises(UserError):
            tender.action_submit()

    def test_a_bond_in_force_opens_the_gate(self):
        tender = self._tender()
        self._attached(tender)
        self.assertFalse(self._bond_lines(tender))
        tender.action_submit()
        self.assertEqual(tender.state, 'submitted')

    def test_a_bond_lapsing_before_the_bid_does_is_refused(self):
        """The one that costs money quietly: a bond that expires while the
        tender is still under evaluation is re-issued at a second
        commission to stay in the running."""
        tender = self._tender()
        self._attached(
            tender, expiry=self.deadline.date() + timedelta(days=30))
        said = self._bond_lines(tender)
        self.assertEqual(len(said), 1)
        self.assertIn('LG/TND/0001', said[0])
        with self.assertRaises(UserError):
            tender.action_submit()

    def test_extending_the_bond_opens_the_gate_again(self):
        tender = self._tender()
        bond = self._attached(
            tender, expiry=self.deadline.date() + timedelta(days=30))
        bond.extended_until = tender.validity_expiry_date + timedelta(days=10)
        bond.action_extend()
        tender.invalidate_recordset()
        self.assertFalse(self._bond_lines(tender))

    def test_a_tender_that_wants_no_bond_is_not_gated(self):
        tender = self._tender()
        tender.checklist_ids.filtered(
            lambda d: d.document_type == 'tender_bond').is_mandatory = False
        tender.invalidate_recordset()
        self.assertFalse(tender.tender_bond_required)
        self.assertFalse(self._bond_lines(tender))
        tender.action_submit()
        self.assertEqual(tender.state, 'submitted')

    def test_the_blocked_margin_is_named_before_submitting(self):
        tender = self._tender()
        bond = self._attached(tender)
        self.assertTrue(any('3,750' in line or '3750' in line
                            for line in tender._warnings()))

    # --- winning -----------------------------------------------------------
    def test_winning_hands_the_bond_to_the_contract(self):
        tender = self._tender()
        bond = self._attached(tender)
        tender.action_submit()
        contract = self._contract(tender)
        tender.action_award()
        self.assertEqual(bond.contract_id, contract)
        contract.invalidate_recordset()
        self.assertAlmostEqual(contract.total_issued_lg, 37500.0, 3,
                               "and it shows in the outstanding total")
        self.assertAlmostEqual(contract.total_cash_margin, 3750.0, 3)

    def test_winning_with_no_contract_yet_leaves_the_bond_and_says_so(self):
        """Raising a contract is a decision with a value and a payment
        schedule on it; an award button is not where that gets made."""
        tender = self._tender()
        bond = self._attached(tender)
        tender.action_submit()
        tender.action_award()
        self.assertFalse(bond.contract_id)
        self.assertEqual(tender.state, 'awarded')

    def test_linking_the_contract_afterwards_hands_the_bond_over(self):
        tender = self._tender()
        bond = self._attached(tender)
        tender.action_submit()
        tender.action_award()
        contract = self._contract()
        self.assertFalse(bond.contract_id)
        contract.tender_id = tender
        self.assertEqual(bond.contract_id, contract)

    def test_the_bond_blocks_the_contracts_closure_once_handed_over(self):
        """Which is the point of handing it over: the closure gate reads
        guarantees by contract, so one left on the tender is an obligation
        that disappears from the screen meant to chase it."""
        tender = self._tender()
        bond = self._attached(tender)
        tender.action_submit()
        contract = self._contract(tender)
        tender.action_award()
        said = contract._bond_closure_blockers()
        self.assertEqual(len(said), 1)
        self.assertIn('LG/TND/0001', said[0])

    def test_a_bond_already_on_a_contract_is_not_moved(self):
        tender = self._tender()
        other = self._contract()
        bond = self._bond(contract_id=other.id)
        tender.tender_bond_id = bond
        bond.action_activate()
        tender.action_submit()
        tender.action_award()
        self.assertEqual(bond.contract_id, other,
                         "a guarantee is not re-pointed behind somebody")
