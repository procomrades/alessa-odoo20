from datetime import timedelta

from odoo import _, fields, models


class SaleOrder(models.Model):
    """Confirming fills the Construction app as well as the project board.

    The Construction app keeps its own Projects, Sub Projects, WBS phases
    and Work Orders, and its dashboard counts them. Nothing wrote any of
    them: a villa confirmed from a quotation produced a project, a task
    board and a contract, while that dashboard still showed one project
    somebody had typed in months before. Two systems describing the same
    villa, and only one of them being kept.

    Everything here is derived from what the quotation already carries, so
    nothing is entered twice, and each record is looked up before it is
    made, so confirming again does not grow a second set.
    """
    _inherit = 'sale.order'

    def _write_delivery_plan(self):
        contract = super()._write_delivery_plan()
        # written by the system: these are the Construction app's own
        # records, and the salesperson confirming the order holds none of
        # its rights. Demanding them would mean nobody could confirm.
        self.sudo()._write_construction_records()
        return contract

    def _construction_dates(self):
        """The works' start and finish, taken from the contract together.

        Not the end alone: a contract that started a year ago and finished
        six months ago, read against a start of today, gives a window that
        runs backwards, and every phase inside it is refused. The pair
        comes from one place or neither does.
        """
        self.ensure_one()
        today = fields.Date.context_today(self)
        # read fresh, and tolerate none: the contract is written by the
        # system in another environment, so the cached value on this record
        # can still be empty when the bridge runs
        contract = self.env['construction.contract'].sudo().search(
            [('sale_order_id', '=', self.id)], limit=1)
        start = (contract.date_start if contract and contract.date_start
                 else today)
        end = contract.date_end if contract and contract.date_end else False
        if not end and self.commitment_date:
            end = fields.Date.to_date(self.commitment_date)
        if not end or end <= start:
            end = fields.Date.add(start, months=12)
        return start, end

    @staticmethod
    def _construction_phase_windows(start, end, count):
        """Split the contract period into one window per phase, in order.

        The module checks that a phase ends inside its project's dates and
        after its own start, so a phase with no end, or every phase sharing
        the project's, is refused - and rightly: a programme where six
        phases all run the whole job is not a programme.
        """
        if not count:
            return []
        span = max((end - start).days, count)
        step = span // count
        windows = []
        cursor = start
        for index in range(count):
            finish = end if index == count - 1 else cursor + timedelta(
                days=step)
            if finish <= cursor:
                finish = cursor + timedelta(days=1)
            windows.append((cursor, finish))
            cursor = finish
        return windows

    def _construction_warehouse(self, project):
        """A store of its own for the job, because a site is a place.

        Material issued to one villa is not material issued to another, and
        a single company warehouse cannot tell them apart: every receipt,
        issue and transfer on both jobs lands in the same stock. The site
        form makes the warehouse required and the bridge was leaving it
        empty, which is the same problem showing on screen.

        Found again rather than remade, so confirming twice does not leave
        a second warehouse holding half the job's material.
        """
        self.ensure_one()
        Warehouse = self.env['stock.warehouse']
        # archived ones count: the unique constraint on the name does not
        # care whether a warehouse is active, so a second create with the
        # same project name fails at the database rather than in Odoo
        existing = Warehouse.with_context(active_test=False).search(
            [('name', '=', project.name),
             ('company_id', '=', self.company_id.id)], limit=1)
        if existing:
            if not existing.active:
                existing.active = True
            return existing
        return Warehouse.create({
            'name': project.name,
            'code': self._construction_warehouse_code(),
            'company_id': self.company_id.id,
            'partner_id': self.partner_id.id,
        })

    def _construction_warehouse_code(self):
        """A short code Odoo will accept, and that nothing else holds.

        The field is a short name and warehouses must not share one, so a
        project name cannot be used: two villas on the same street would
        collide, and the failure would surface as a database error in the
        middle of confirming an order.
        """
        self.ensure_one()
        Warehouse = self.env['stock.warehouse']
        taken = set(Warehouse.with_context(active_test=False).search(
            []).mapped('code'))
        digits = ''.join(ch for ch in (self.name or '') if ch.isdigit())
        stem = ('J' + digits[-4:]) if digits else 'JOB'
        candidate = stem[:5]
        suffix = 0
        while candidate in taken:
            suffix += 1
            candidate = f"{stem[:5 - len(str(suffix))]}{suffix}"
        return candidate

    def _write_construction_records(self):
        """Project, sub project, WBS phases and work orders, once each."""
        self.ensure_one()
        project = self.project_id or self.order_line.mapped('project_id')[:1]
        if not project:
            return False
        ConProject = self.env['tk.construction.project']
        Site = self.env['tk.construction.site']
        Wbs = self.env['project.wbs']
        JobOrder = self.env['job.order']

        warehouse = self._construction_warehouse(project)
        start_date, end_date = self._construction_dates()
        con_project = ConProject.search(
            [('project_id', '=', project.id)], limit=1)
        if not con_project:
            con_project = ConProject.create({
                'name': project.name,
                'project_id': project.id,
                'code': self.name,
                'start_date': start_date,
                'end_date': end_date,
                'warehouse_id': warehouse.id,
                'stage': 'in_progress'
                if 'in_progress' in dict(
                    ConProject._fields['stage'].selection) else 'draft',
                'responsible_id': self.user_id.id or self.env.uid,
                'user_id': self.user_id.id or self.env.uid,
            })
            # The module makes a project of its own on every create - named
            # "<name>'s Project" - and overwrites whatever project_id was
            # passed with it. So the villa ended up with two projects: the
            # one the quotation planned, carrying the work, and an empty
            # one the Construction app pointed at instead. Point it back
            # and take the stray away.
            stray = con_project.project_id
            if stray and stray != project:
                con_project.project_id = project.id
                tasks = self.env['project.task'].search(
                    [('project_id', '=', stray.id)])
                if not tasks.filtered('sale_line_id'):
                    tasks.unlink()
                    stray.unlink()
        else:
            # a project written before this module gave it a store or a due
            # date has neither, and the phases below measure themselves
            # against that date: left empty, every one of them is refused
            fill = {}
            if not con_project.warehouse_id:
                fill['warehouse_id'] = warehouse.id
            if not con_project.end_date:
                fill['end_date'] = end_date
            if not con_project.start_date or (
                    con_project.end_date
                    and con_project.start_date >= con_project.end_date):
                fill['start_date'] = start_date
            if con_project.end_date and con_project.end_date <= start_date:
                fill['end_date'] = end_date
            if fill:
                con_project.write(fill)

        site = Site.search(
            [('con_project_id', '=', con_project.id)], limit=1)
        if not site:
            site = Site.create({
                'name': _("%s - site", project.name),
                'con_project_id': con_project.id,
                'start_date': con_project.start_date,
                'end_date': end_date,
                'warehouse_id': warehouse.id,
                'status': 'in_progress',
            })
        else:
            if not site.warehouse_id:
                site.warehouse_id = warehouse.id
            if not site.end_date:
                site.end_date = end_date
        if not con_project.construction_site_id:
            con_project.construction_site_id = site.id

        # a delivery stage IS a work breakdown phase, so it becomes one
        # rather than a second list beside it
        work_type = self.env['job.type'].search([], limit=1)
        tasks_by_stage = {}
        for task in self.env['project.task'].search(
                [('project_id', '=', project.id),
                 ('cycle_stage_id', '!=', False)]):
            tasks_by_stage.setdefault(task.cycle_stage_id, []).append(task)

        # the phases run one after another across the contract period,
        # which is what a programme is. Giving them all the project's start
        # and end would also fail the module's own check, and would say
        # nothing about the sequence the villa is actually built in.
        windows = self._construction_phase_windows(
            con_project.start_date, con_project.end_date,
            len(self.cycle_id.stage_ids))
        for index, stage in enumerate(self.cycle_id.stage_ids):
            starts, ends = windows[index]
            phase = Wbs.search([('sub_project_id', '=', con_project.id),
                                ('name', '=', stage.name)], limit=1)
            if phase:
                if not phase.end_date:
                    phase.write({'start_date': starts, 'end_date': ends})
            else:
                Wbs.create({
                    'name': stage.name,
                    'sub_project_id': con_project.id,
                    'activity_id': work_type.id if work_type else False,
                    'start_date': starts,
                    'end_date': ends,
                })
            order = JobOrder.search([('project_id', '=', con_project.id),
                                     ('title', '=', stage.name)], limit=1)
            if not order:
                order = JobOrder.create({
                    'title': stage.name,
                    # the module spawns a task for every work order from
                    # this field. Left empty it produced a card called
                    # "Untitled to-do" in each column - six of them, saying
                    # nothing the column heading did not already say.
                    'task_name': _("Work order - %s", stage.name),
                    'task_desc': stage.checklist or '',
                    'project_id': con_project.id,
                    'site_id': site.id,
                    'start_date': starts,
                    'end_date': ends,
                    'warehouse_id': warehouse.id,
                    'work_type_id': work_type.id if work_type else False,
                    'responsible_id': self.user_id.id or self.env.uid,
                })
            # the board's cards belong to the work order for their phase,
            # so the Construction app's Executions and the project board are
            # the same work seen twice, not two sets of it
            tasks = tasks_by_stage.get(stage)
            if tasks:
                values = {
                    'job_order_id': order.id,
                    'con_project_id': con_project.id,
                }
                # the work order's own task becomes the phase, and the
                # items built in that phase become its children: the board
                # then shows the work under its order instead of a card
                # that repeats the column heading
                if order.task_id and order.task_id not in tasks:
                    values['parent_id'] = order.task_id.id
                    order.task_id.write({
                        'project_id': project.id,
                        'cycle_stage_id': stage.id,
                        'stage_id': tasks[0].stage_id.id,
                    })
                self.env['project.task'].browse(
                    [t.id for t in tasks]).write(values)

        project.construction_project_id = con_project.id
        self.message_post(body=_(
            "<p>Construction records written: project %(project)s, sub "
            "project %(site)s, %(phases)s WBS phase(s) and work order(s).</p>",
            project=con_project.name, site=site.name,
            phases=len(self.cycle_id.stage_ids)))
        return con_project
