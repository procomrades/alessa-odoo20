from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDrawingCycle(TransactionCase):
    """Work that was never released to be built cannot be closed.

    The gate itself had no test. It is the rule that stops a crew recording
    a pour before the reinforcement drawing comes back approved, and it was
    being kept working by nothing but care.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cycle = cls.env['construction.cycle'].create({
            'name': "دورة الرسومات",
            'stage_ids': [Command.create({'sequence': 10,
                                          'name': "الهيكل الخرساني"})],
        })
        cls.stage = cls.cycle.stage_ids[0]
        cls.project = cls.env['project.project'].create({
            'name': "فيلا الرسومات"})
        # the gates are skipped for the system on purpose - the plan writes
        # tasks itself - and a test environment IS the system, so every
        # close below is made as a person
        cls.foreman = cls.env['res.users'].create({
            'name': "مراقب الموقع", 'login': 'drawing.cycle.foreman',
            'group_ids': [Command.set([
                cls.env.ref('base.group_user').id,
                cls.env.ref('project.group_project_user').id])],
        })
        cls.discipline = cls.env['construction.drawing.discipline'].search(
            [], limit=1) or cls.env['construction.drawing.discipline'].create(
                {'name': "إنشائي", 'code': 'STR'})

    def _task(self):
        return self.env['project.task'].create({
            'name': "صبّ أعمدة الدور الأول",
            'project_id': self.project.id,
            'cycle_stage_id': self.stage.id,
        })

    def _drawing(self, code, mandatory=True, state='submitted'):
        return self.env['construction.drawing'].create({
            'project_id': self.project.id,
            'code': code,
            'name': "تفاصيل حديد الأعمدة",
            'discipline_id': self.discipline.id,
            'cycle_stage_id': self.stage.id,
            'is_mandatory': mandatory,
            'revision_ids': [Command.create({
                'name': 'R0', 'sequence': 0, 'state': state})],
        })

    # ------------------------------------------------------------------

    def test_an_unapproved_drawing_holds_the_work(self):
        task = self._task()
        self.assertEqual(task.blocking_drawing_count, 0)
        drawing = self._drawing('STR-CYCLE-01')
        task.invalidate_recordset()
        self.assertEqual(task.blocking_drawing_count, 1,
                         "the task does not see the drawing holding it")
        self.assertIn(drawing, task.blocking_drawing_ids)
        with self.assertRaises(UserError):
            task.with_user(self.foreman).write({'state': '1_done'})

    def test_approving_it_releases_the_work(self):
        task = self._task()
        drawing = self._drawing('STR-CYCLE-02')
        drawing.revision_ids[0].state = 'approved'
        drawing.invalidate_recordset()
        task.invalidate_recordset()
        self.assertTrue(drawing.is_released)
        self.assertEqual(task.blocking_drawing_count, 0)
        task.with_user(self.foreman).write({'state': '1_done'})
        self.assertEqual(task.state, '1_done')

    def test_approved_with_comments_is_approved_on_site(self):
        """The work goes ahead; the comments ride into the next revision."""
        task = self._task()
        drawing = self._drawing('STR-CYCLE-03')
        drawing.revision_ids[0].state = 'approved_comments'
        drawing.invalidate_recordset()
        task.invalidate_recordset()
        self.assertEqual(task.blocking_drawing_count, 0)
        task.with_user(self.foreman).write({'state': '1_done'})

    def test_an_information_drawing_holds_nothing(self):
        task = self._task()
        self._drawing('STR-CYCLE-04', mandatory=False)
        task.invalidate_recordset()
        self.assertEqual(task.blocking_drawing_count, 0)
        task.with_user(self.foreman).write({'state': '1_done'})

    def test_the_count_can_be_filtered_on(self):
        """The badge invites the filter, so the filter has to work.

        The count is not stored - storing it would leave it claiming the
        work is held after the drawing was approved - and a field with no
        SQL behind it cannot be put in a domain. Filtering on it raised
        instead of filtering, which is the same fault that stopped the MoCI
        pack generating, so the search is written out by hand.
        """
        task = self._task()
        self._drawing('STR-CYCLE-05')
        task.invalidate_recordset()
        Task = self.env['project.task']
        held = Task.search([('blocking_drawing_count', '>', 0)])
        self.assertIn(task, held, "the filter does not find the held task")
        free = Task.search([('blocking_drawing_count', '=', 0)])
        self.assertNotIn(task, free)

        task.blocking_drawing_ids.revision_ids[0].state = 'approved'
        task.invalidate_recordset()
        self.assertNotIn(task, Task.search(
            [('blocking_drawing_count', '>', 0)]))
        self.assertIn(task, Task.search(
            [('blocking_drawing_count', '=', 0)]))
