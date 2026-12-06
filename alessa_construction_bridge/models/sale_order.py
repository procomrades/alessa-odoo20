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

        con_project = ConProject.search(
            [('project_id', '=', project.id)], limit=1)
        if not con_project:
            con_project = ConProject.create({
                'name': project.name,
                'project_id': project.id,
                'code': self.name,
                'start_date': fields.Date.context_today(self),
                'stage': 'in_progress'
                if 'in_progress' in dict(
                    ConProject._fields['stage'].selection) else 'draft',
                'responsible_id': self.user_id.id or self.env.uid,
                'user_id': self.user_id.id or self.env.uid,
            })

        site = Site.search(
            [('con_project_id', '=', con_project.id)], limit=1)
        if not site:
            site = Site.create({
                'name': _("%s - site", project.name),
                'con_project_id': con_project.id,
                'start_date': con_project.start_date,
                'status': 'in_progress',
            })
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

        for stage in self.cycle_id.stage_ids:
            phase = Wbs.search([('sub_project_id', '=', con_project.id),
                                ('name', '=', stage.name)], limit=1)
            if not phase:
                Wbs.create({
                    'name': stage.name,
                    'sub_project_id': con_project.id,
                    'activity_id': work_type.id if work_type else False,
                    'start_date': con_project.start_date,
                })
            order = JobOrder.search([('project_id', '=', con_project.id),
                                     ('title', '=', stage.name)], limit=1)
            if not order:
                order = JobOrder.create({
                    'title': stage.name,
                    'project_id': con_project.id,
                    'site_id': site.id,
                    'start_date': con_project.start_date,
                    'work_type_id': work_type.id if work_type else False,
                    'responsible_id': self.user_id.id or self.env.uid,
                })
            # the board's cards belong to the work order for their phase,
            # so the Construction app's Executions and the project board are
            # the same work seen twice, not two sets of it
            tasks = tasks_by_stage.get(stage)
            if tasks:
                self.env['project.task'].browse(
                    [t.id for t in tasks]).write({
                        'job_order_id': order.id,
                        'con_project_id': con_project.id,
                    })

        project.construction_project_id = con_project.id
        self.message_post(body=_(
            "<p>Construction records written: project %(project)s, sub "
            "project %(site)s, %(phases)s WBS phase(s) and work order(s).</p>",
            project=con_project.name, site=site.name,
            phases=len(self.cycle_id.stage_ids)))
        return con_project
