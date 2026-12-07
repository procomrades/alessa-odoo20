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

    # ------------------------------------------------------------------
    # what the Construction app's own project screen asks for
    # ------------------------------------------------------------------
    def _construction_stage(self, project):
        """Where this job stands, in the Construction app's own words.

        The bridge wrote 'in_progress', which is not one of this model's
        values - its selection is draft/Planning/Procurement/Construction/
        Handover - so every job it made fell back to Draft. A villa that was
        finished, measured, certified and handed over sat on its first
        column, with 0% beside it.
        """
        ConProject = self.env['tk.construction.project']
        values = dict(ConProject._fields['stage'].selection)
        contract = self.env['construction.contract'].sudo().search(
            [('project_id', '=', project.id)], limit=1)
        if contract and 'handover_ids' in contract._fields \
                and contract.handover_ids.filtered(
                    lambda h: h.state == 'accepted'):
            return 'Handover' if 'Handover' in values else 'draft'
        measured = self.env['project.task'].sudo().search_count(
            [('project_id', '=', project.id), ('qty_executed', '>', 0)])
        if measured:
            return 'Construction' if 'Construction' in values else 'draft'
        key = str(project.account_id.id) if project.account_id else None
        if key:
            bought = self.env['purchase.order.line'].sudo().search(
                [('state', '=', 'purchase'),
                 ('analytic_distribution', '!=', False)]).filtered(
                    lambda l: key in (l.analytic_distribution or {}))
            if bought:
                return 'Procurement' if 'Procurement' in values else 'draft'
        return 'Planning' if 'Planning' in values else 'draft'

    def _construction_department(self):
        """The department a job is run by, if the app has been given any."""
        Department = self.env['construction.department'].sudo()
        return Department.search([], limit=1, order='id')

    def _construction_people(self, project):
        """Who runs it and who is on it, as this app records each.

        Managers are users; engineers are employees. Two rules earn their
        place. The system accounts are skipped: a project seeded by a
        script carries OdooBot as its manager, and naming OdooBot as the
        man running a villa says nothing anybody can act on. And the
        engineers are the people the work is actually assigned to on the
        board, not the salesperson - the first list the bridge wrote put
        the estimator on site and left the site manager off.

        An employee is not invented here: a company that has not put its
        engineers in HR yet gets the managers filled and that tab left
        alone, rather than a list of people who do not work here.
        """
        system = (self.env.ref('base.user_root', raise_if_not_found=False)
                  | self.env.ref('base.user_admin', raise_if_not_found=False))
        system |= self.env['res.users'].browse(1).exists()

        def real(users):
            return users.filtered(lambda u: u not in system)

        manager = real(project.user_id)[:1] or real(self.user_id)[:1]
        on_the_board = self.env['project.task'].sudo().search(
            [('project_id', '=', project.id)]).mapped('user_ids')
        people = real(on_the_board) | manager
        employees = self.env['hr.employee'].sudo().search(
            [('user_id', 'in', people.ids)]) if people else \
            self.env['hr.employee']
        return manager, employees

    def _construction_address(self):
        """The site's address, from the customer's own."""
        partner = self.partner_shipping_id or self.partner_id
        return {
            'street': partner.street or False,
            'street2': partner.street2 or False,
            'city': partner.city or False,
            'zip': partner.zip or False,
            'state_id': partner.state_id.id or False,
            'country_id': partner.country_id.id or False,
        }

    # ------------------------------------------------------------------
    # the two tabs that were empty: quantities, and the budget they cost
    # ------------------------------------------------------------------
    def _construction_item_stages(self, project):
        """Which stage builds each item, read off the board.

        The contract's schedule does not carry the stage; the board does,
        because the board was built from the quotation's own sections. A
        card is named "<code> — <what it is>", which is the only thread
        between the two, and the same thread the certificate follows when
        it measures from the board.
        """
        stages = {}
        tasks = self.env['project.task'].sudo().search(
            [('project_id', '=', project.id), ('cycle_stage_id', '!=', False)])
        for task in tasks:
            code = (task.name or '').split('—')[0].strip()
            if code:
                stages[code] = task.cycle_stage_id
        return stages

    def _construction_work_type(self, name):
        """A work type per delivery stage, made once and shared after."""
        JobType = self.env['job.type'].sudo()
        found = JobType.search([('name', '=', name)], limit=1)
        return found or JobType.create({'name': name})

    def _construction_sub_type(self, name):
        """A work sub type per schedule item, made once and shared after."""
        SubCategory = self.env['job.sub.category'].sudo()
        found = SubCategory.search([('name', '=', name)], limit=1)
        return found or SubCategory.create({'name': name})

    def _construction_boq(self, con_project, contract, project):
        """The Construction app's quantities, from the contract's schedule.

        The tab was empty, and filling it by hand would have been a second
        schedule of works kept beside the first - the thing that drifts.
        These rows are the contract's own items: one per item, under the
        stage that builds it, carrying the quantity the customer agreed.
        Written again each time the plan is, so the two cannot disagree.
        """
        if not contract or not contract.boq_line_ids:
            return 0
        Boq = self.env['boq.budget'].sudo()
        stages = self._construction_item_stages(project)
        existing = {row.sub_activity_id.id: row
                    for row in Boq.search([('project_id', '=', con_project.id)])}
        written = 0
        for line in contract.boq_line_ids:
            stage = stages.get(line.code)
            label = f"{line.code} - {line.name}" if line.code else line.name
            sub_type = self._construction_sub_type(label[:120])
            values = {
                'project_id': con_project.id,
                'activity_id': self._construction_work_type(
                    stage.name if stage else _("Unscheduled")).id,
                'sub_activity_id': sub_type.id,
                'qty': line.quantity,
                'total_qty': line.quantity,
            }
            row = existing.get(sub_type.id)
            if row:
                row.write(values)
            else:
                Boq.create(values)
            written += 1
        return written

    def _construction_overhead_product(self):
        """The one product a contracted rate is carried on."""
        Product = self.env['product.product'].sudo()
        found = Product.search(
            [('default_code', '=', 'RATE-CONTRACTED')], limit=1)
        if found:
            return found
        values = {
            'name': _("Contracted rate for the item"),
            'default_code': 'RATE-CONTRACTED',
            'type': 'service',
        }
        if 'is_overhead' in Product._fields:
            values['is_overhead'] = True
        return Product.create(values)

    def _construction_rate(self, con_project, line, job_type, sub_type):
        """A rate analysis per item, carrying the rate it was contracted at.

        The app's budget takes its money from a rate analysis, never from a
        price typed on the line - write one and the compute puts it back to
        zero, which is why a budget of 37 items totalled nothing. A rate
        analysis is meant to be a build-up: materials, plant, labour and
        overhead adding up to a cost. The company has never produced one,
        and inventing a build-up per item would be inventing its costing,
        so each carries a single line at the rate the item was contracted
        at, named so that nobody reads it as a cost. When real rates are
        built, the budget line points at those instead and the figures
        follow, with nothing here to unpick.
        """
        Rate = self.env['rate.analysis'].sudo()
        label = _("%s - contracted rate (DEMO)", line.code or line.name[:40])
        rate = Rate.search([('project_id', '=', con_project.id),
                            ('sub_activity_id', '=', sub_type.id)], limit=1)
        values = {
            'name': label,
            'project_id': con_project.id,
            'site_id': con_project.construction_site_id.id,
            'activity_id': job_type.id,
            'sub_activity_id': sub_type.id,
            'unit_id': line.uom_id.id if line.uom_id else False,
        }
        if not rate:
            rate = Rate.create(values)
        overhead = rate.overhead_analysis_ids[:1]
        overhead_values = {
            'rate_analysis_id': rate.id,
            'product_id': self._construction_overhead_product().id,
            'name': _("Contracted rate, not a cost build-up"),
            'qty': 1,
            'price': line.rate,
        }
        if overhead:
            overhead.write(overhead_values)
        else:
            self.env['rate.analysis.overhead'].sudo().create(overhead_values)
        rate.invalidate_recordset()
        return rate

    def _construction_budget(self, con_project, contract, project):
        """A budget the app can show progress against.

        Progress on that screen is budget_id.progress, and the job had no
        budget at all, so a finished villa read 0%. The budget is built
        from the contract's own items because these jobs carry no cost
        budget of their own - the only one in the system belongs to the
        villa template - so the figure the bar moves against is the value
        contracted, and what it moves with is cost actually spent. That is
        a margin being consumed, not a cost budget being used up, and the
        budget says so in its own name rather than leaving somebody to
        assume otherwise.
        """
        if not contract or not contract.boq_line_ids:
            return False
        Budget = self.env['sub.project.budget'].sudo()
        Line = self.env['project.budget'].sudo()
        budget = con_project.budget_id or Budget.search(
            [('sub_project_id', '=', con_project.id)], limit=1)
        if not budget:
            budget = Budget.create({
                'name': _("%s - against contracted value", project.name),
                'sub_project_id': con_project.id,
                'site_id': con_project.construction_site_id.id,
                'start_date': con_project.start_date,
                'end_date': con_project.end_date,
                'responsible_id': self.env.uid,
                'status': 'approved' if 'approved' in dict(
                    Budget._fields['status'].selection) else False,
            })
        if con_project.budget_id != budget:
            con_project.budget_id = budget.id
        stages = self._construction_item_stages(project)
        existing = {(l.job_type_id.id, l.sub_category_id.id): l
                    for l in budget.budget_line_ids}
        for line in contract.boq_line_ids:
            stage = stages.get(line.code)
            label = f"{line.code} - {line.name}" if line.code else line.name
            job_type = self._construction_work_type(
                stage.name if stage else _("Unscheduled"))
            sub_type = self._construction_sub_type(label[:120])
            values = {
                'sub_project_budget_id': budget.id,
                'job_type_id': job_type.id,
                'sub_category_id': sub_type.id,
                'boq_qty': line.quantity,
                'rate_analysis_id': self._construction_rate(
                    con_project, line, job_type, sub_type).id,
                'company_id': self.company_id.id,
            }
            row = existing.get((job_type.id, sub_type.id))
            if row:
                row.write(values)
            else:
                Line.create(values)
        return budget

    def _construction_fill(self, con_project, project):
        """Everything on that screen that the job already answers.

        Written each time the plan is written, and only into what is still
        empty, so a value somebody typed in the Construction app is never
        overwritten by one derived here. The stage is the exception: it is
        where the job stands, and the job moves.
        """
        values = {'stage': self._construction_stage(project)}
        if not con_project.department_id:
            department = self._construction_department()
            if department:
                values['department_id'] = department.id
        manager, employees = self._construction_people(project)
        if manager and not con_project.manager_ids:
            values['manager_ids'] = [fields.Command.set(manager.ids)]
        if employees and not con_project.engineer_ids:
            values['engineer_ids'] = [fields.Command.set(employees.ids)]
        if not con_project.street and not con_project.city:
            address = {k: v for k, v in self._construction_address().items() if v}
            values.update(address)
        con_project.write(values)

        contract = self.env['construction.contract'].sudo().search(
            [('project_id', '=', project.id)], limit=1)
        values['boq_rows'] = self._construction_boq(
            con_project, contract, project)
        values['budget'] = bool(self._construction_budget(
            con_project, contract, project))
        return values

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

        self._construction_fill(con_project, project)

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
