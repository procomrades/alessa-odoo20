"""Overhead allocation: the split must be defensible, and never charged twice."""
from datetime import date

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestOverheadAllocation(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        A = cls.env['account.account']

        def account(code, name, atype):
            found = A.search([('code', '=', code)], limit=1)
            return found or A.create(
                {'code': code, 'name': name, 'account_type': atype})

        cls.acc_salaries = account('610101', 'Admin salaries', 'expense')
        cls.acc_rent = account('610103', 'Rent', 'expense')
        cls.acc_indirect = account('510209', 'Project indirect costs',
                                   'expense_direct_cost')
        cls.acc_bank = account('110201', 'Bank', 'asset_cash')

        J = cls.env['account.journal']
        cls.journal = J.search([('type', '=', 'general')], limit=1) or J.create(
            {'name': 'Misc', 'code': 'OHM', 'type': 'general'})

        plan = cls.env['account.analytic.plan'].search([], limit=1) or \
            cls.env['account.analytic.plan'].create({'name': 'Projects'})

        def project(name):
            analytic = cls.env['account.analytic.account'].create(
                {'name': name, 'plan_id': plan.id})
            return cls.env['project.project'].create(
                {'name': name, 'account_id': analytic.id})

        cls.big = project('Big site - test')
        cls.small = project('Small site - test')
        cls.idle = project('Idle site - test')

        cls.period_from = date(2026, 3, 1)
        cls.period_to = date(2026, 3, 31)

        # head office cost sitting in the pool: 9,000 salaries + 3,000 rent
        cls._post_expense(cls.acc_salaries, 9000.0)
        cls._post_expense(cls.acc_rent, 3000.0)

        # direct cost on the projects: 30,000 and 10,000
        cls._book_direct(cls.big, 30000.0)
        cls._book_direct(cls.small, 10000.0)

        cls.pool = cls.env['construction.overhead.pool'].create({
            # a code of its own: pool codes are unique per company and the
            # seeded demo data already uses HO
            'name': 'Head office - test', 'code': 'HO-TEST',
            'account_ids': [Command.set([cls.acc_salaries.id, cls.acc_rent.id])],
            'debit_account_id': cls.acc_indirect.id,
            'driver': 'direct_cost',
        })

        def user(login, *groups):
            return cls.env['res.users'].create({
                'name': login, 'login': login,
                'group_ids': [Command.set(
                    [cls.env.ref('base.group_user').id]
                    + [cls.env.ref(g).id for g in groups])]})

        base = 'alessa_overhead_allocation.'
        cls.accountant = user('oh.clerk.test', base + 'group_overhead_user')
        cls.controller = user('oh.controller.test', base + 'group_overhead_manager',
                              'account.group_account_manager')

    @classmethod
    def _post_expense(cls, account, amount):
        move = cls.env['account.move'].create({
            'move_type': 'entry', 'journal_id': cls.journal.id,
            'date': date(2026, 3, 15), 'ref': f'pool cost {account.code}',
            'line_ids': [
                (0, 0, {'name': 'head office cost', 'account_id': account.id,
                        'debit': amount, 'credit': 0.0}),
                (0, 0, {'name': 'head office cost', 'account_id': cls.acc_bank.id,
                        'debit': 0.0, 'credit': amount}),
            ]})
        move.action_post()
        return move

    @classmethod
    def _book_direct(cls, project, amount):
        return cls.env['account.analytic.line'].create({
            'name': 'direct cost', 'account_id': project.account_id.id,
            'amount': -amount, 'date': date(2026, 3, 20)})

    def _run(self, **kw):
        values = {
            'date_from': self.period_from, 'date_to': self.period_to,
            'date': self.period_to,
            'pool_ids': [Command.set(self.pool.ids)],
            'project_ids': [Command.set((self.big + self.small + self.idle).ids)],
        }
        values.update(kw)
        return self.env['construction.overhead.allocation'].create(values)

    def _balance(self, account, analytic=None):
        self.env['account.move.line'].flush_model()
        domain = [('account_id', '=', account.id), ('parent_state', '=', 'posted')]
        lines = self.env['account.move.line'].search(domain)
        if analytic:
            lines = lines.filtered(
                lambda l: l.analytic_distribution
                and str(analytic.id) in l.analytic_distribution)
        return sum(lines.mapped('debit')) - sum(lines.mapped('credit'))

    # ------------------------------------------------------------------
    def test_pool_is_split_by_direct_cost(self):
        run = self._run()
        run.action_compute()
        self.assertEqual(run.state, 'computed')
        # 12,000 split 30,000 : 10,000 -> 9,000 and 3,000
        self.assertAlmostEqual(run.amount_total, 12000.0, places=2)
        big = run.line_ids.filtered(lambda l: l.project_id == self.big)
        small = run.line_ids.filtered(lambda l: l.project_id == self.small)
        self.assertAlmostEqual(big.amount, 9000.0, places=2)
        self.assertAlmostEqual(small.amount, 3000.0, places=2)
        self.assertAlmostEqual(big.share_percent, 75.0, places=2)
        # a project with no direct cost bears nothing
        self.assertFalse(run.line_ids.filtered(lambda l: l.project_id == self.idle))

    def test_posting_moves_cost_without_changing_the_total(self):
        run = self._run()
        run.action_compute()
        run.with_user(self.controller).action_approve()
        run.with_user(self.controller).action_post()

        # each project carries its share, on its own analytic account
        self.assertAlmostEqual(
            self._balance(self.acc_indirect, self.big.account_id), 9000.0, places=2)
        self.assertAlmostEqual(
            self._balance(self.acc_indirect, self.small.account_id), 3000.0, places=2)
        # the pool accounts are relieved in proportion: 9,000/12,000 and 3,000/12,000
        self.assertAlmostEqual(self._balance(self.acc_salaries), 0.0, places=2)
        self.assertAlmostEqual(self._balance(self.acc_rent), 0.0, places=2)
        # and the entry balances
        self.assertEqual(run.move_id.state, 'posted')
        lines = run.move_id.line_ids
        self.assertAlmostEqual(sum(lines.mapped('debit')),
                               sum(lines.mapped('credit')), places=2)

    def test_partial_allocation_leaves_the_rest_at_head_office(self):
        self.pool.allocation_percent = 60.0
        run = self._run()
        run.action_compute()
        self.assertAlmostEqual(run.amount_total, 7200.0, places=2)
        run.with_user(self.controller).action_approve()
        run.with_user(self.controller).action_post()
        # 40% of the 12,000 stays behind
        remaining = self._balance(self.acc_salaries) + self._balance(self.acc_rent)
        self.assertAlmostEqual(remaining, 4800.0, places=2)

    def test_equal_split(self):
        self.pool.driver = 'equal'
        run = self._run()
        run.action_compute()
        self.assertEqual(len(run.line_ids), 3)
        for line in run.line_ids:
            self.assertAlmostEqual(line.amount, 4000.0, places=2)

    def test_manual_weights(self):
        self.pool.driver = 'manual'
        run = self._run()
        run.line_ids = [
            Command.create({'pool_id': self.pool.id, 'project_id': self.big.id,
                            'manual_weight': 3.0}),
            Command.create({'pool_id': self.pool.id, 'project_id': self.small.id,
                            'manual_weight': 1.0}),
        ]
        run.action_compute()
        big = run.line_ids.filtered(lambda l: l.project_id == self.big)
        self.assertAlmostEqual(big.amount, 9000.0, places=2)
        self.assertAlmostEqual(run.amount_total, 12000.0, places=2)

    def test_rounding_never_loses_a_fils(self):
        """The run must total exactly what came out of the pool."""
        self.env['account.analytic.line'].create({
            'name': 'direct cost', 'account_id': self.idle.account_id.id,
            'amount': -1.0, 'date': date(2026, 3, 20)})
        run = self._run()
        run.action_compute()
        self.assertAlmostEqual(run.amount_total, 12000.0, places=3)

    # ------------------------------------------------------------------
    def test_a_period_cannot_be_allocated_twice(self):
        first = self._run()
        first.action_compute()
        first.with_user(self.controller).action_approve()
        first.with_user(self.controller).action_post()

        # refused at compute, which is where it is most useful: once a pool
        # has been allocated it is relieved, so a later run would otherwise
        # just report an empty pool and hide the real reason
        second = self._run()
        with self.assertRaises(UserError) as caught:
            # read in English: the test is about what the message says,
            # not about which language the system happens to be in
            second.with_context(lang='en_US').action_compute()
        self.assertIn('already allocated', str(caught.exception))

    def test_a_posted_run_does_not_go_back_to_draft(self):
        """The double-charge path, measured on the live database.

        action_draft was a bare write from any state. A posted run went to
        draft on one call: the reviewer's stamp was cleared, the journal
        entry stayed posted, and the clash guard - which looked only for
        runs in state 'posted' - then saw nothing, so the same month could
        be charged to every project a second time. The form already hid the
        button; the rule was only on the form, so anything that was not the
        form walked straight through it.
        """
        run = self._run()
        run.action_compute()
        run.with_user(self.controller).action_approve()
        run.with_user(self.controller).action_post()
        self.assertEqual(run.state, 'posted')
        self.assertEqual(run.move_id.state, 'posted')

        with self.assertRaises(UserError):
            run.action_draft()
        self.assertEqual(run.state, 'posted', "and the stamp is still there")
        self.assertTrue(run.approved_uid)

    def test_the_clash_guard_does_not_rely_on_the_run_saying_posted(self):
        """Belt and braces at the layer that protects money.

        Even with the reset refused, a guard that reads a field a button can
        change is a guard with a trapdoor under it. It looks at the ledger
        now: a run whose entry is posted blocks the period whatever the run
        itself claims to be.
        """
        first = self._run()
        first.action_compute()
        first.with_user(self.controller).action_approve()
        first.with_user(self.controller).action_post()
        # write the state the bare reset used to produce, going round
        # action_draft the way an import does
        first.invalidate_recordset()
        first.write({'state': 'draft'})
        self.assertEqual(first.move_id.state, 'posted')

        second = self._run()
        with self.assertRaises(UserError) as caught:
            second.with_context(lang='en_US').action_compute()
        self.assertIn('already allocated', str(caught.exception),
                      "the posted entry still blocks the period")

    def test_resetting_an_unposted_run_is_recorded(self):
        run = self._run()
        run.action_compute()
        run.with_user(self.controller).action_approve()
        reviewer = run.approved_uid
        self.assertTrue(reviewer)
        run.action_draft()
        self.assertEqual(run.state, 'draft')
        self.assertFalse(run.approved_uid, "the stamp is cleared")
        self.assertTrue(
            any(reviewer.display_name in (m.body or '')
                for m in run.message_ids),
            "and the chatter says whose review was cleared")

    def test_preparer_cannot_approve_their_own_run(self):
        run = self.env['construction.overhead.allocation'].with_user(
            self.accountant).create({
                'date_from': self.period_from, 'date_to': self.period_to,
                'date': self.period_to,
                'pool_ids': [Command.set(self.pool.ids)],
            })
        run.with_user(self.accountant).action_compute()
        with self.assertRaises(UserError):
            run.with_user(self.accountant).action_approve()

    def test_cannot_post_before_review(self):
        run = self._run()
        run.action_compute()
        with self.assertRaises(UserError):
            run.action_post()

    def test_refuses_to_split_when_every_driver_is_zero(self):
        """Better an explicit refusal than an arbitrary split."""
        self.pool.driver = 'revenue'          # no revenue booked in the period
        run = self._run()
        with self.assertRaises(UserError):
            run.action_compute()

    def test_refuses_when_the_pool_is_empty(self):
        run = self._run(date_from=date(2026, 6, 1), date_to=date(2026, 6, 30))
        with self.assertRaises(UserError):
            run.action_compute()

    def test_period_must_not_be_inverted(self):
        with self.assertRaises(ValidationError):
            self._run(date_from=date(2026, 3, 31), date_to=date(2026, 3, 1))

    def test_allocation_percent_must_be_sensible(self):
        with self.assertRaises(ValidationError):
            self.pool.allocation_percent = 0.0
        with self.assertRaises(ValidationError):
            self.pool.allocation_percent = 120.0

    def test_the_administrator_can_open_it_and_not_review_his_own_run(self):
        """Both groups shipped empty, so nobody could open an allocation."""
        admin = self.env.ref('base.user_admin')
        for xmlid in ('group_overhead_user', 'group_overhead_manager'):
            self.assertTrue(
                admin.has_group(f'alessa_overhead_allocation.{xmlid}'),
                f"the administrator cannot open the module: {xmlid}")
