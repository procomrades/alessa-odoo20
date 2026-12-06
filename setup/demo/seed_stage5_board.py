"""Stage 5: work the boards, so the demo shows the controls doing their job.

Project one is finished, so its items are built in full, its checks ticked
and its tasks closed - by a real user, because the gate is skipped for the
superuser and driving it as one would demonstrate nothing.

Project two is mid-flight: some items built, some part built, some checks
still open, and one task left deliberately unfinishable so the gate can be
seen refusing.
"""

from odoo import fields


def log(m):
    print(f"  {m}")


def run(env):
    print("=" * 110)
    print("STAGE 5 - the boards")
    print("=" * 110)
    pm = env['res.users'].search([('login', '=', 'demo.pm')], limit=1)
    surveyor = env['res.users'].search([('login', '=', 'demo.surveyor')],
                                       limit=1)

    # ------------------------------------------------- project one: finished
    c1 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/001')], limit=1)
    p1 = c1.project_id
    tasks = env['project.task'].search([('project_id', '=', p1.id)])
    log(f"{p1.name}: {len(tasks)} tasks, "
        f"{sum(tasks.mapped('check_total'))} checks planted")
    for task in tasks:
        if task.qty_agreed:
            task.with_user(surveyor).qty_executed = task.qty_agreed
        for check in task.check_ids:
            check.with_user(surveyor).write({
                'is_done': True,
                'note': "مطابق للمواصفة والمخططات المعتمدة."})
    # closed by a real user, through the gate
    for task in tasks:
        task.with_user(pm).state = '1_done'
    tasks.invalidate_recordset()
    c1.invalidate_recordset()
    log(f"  all built and ticked; {c1.task_done}/{c1.task_total} tasks "
        f"finished, board at {c1.board_progress:.1f}% by value")
    log(f"  checks still open: {c1.open_check_count}")
    env.cr.commit()

    # --------------------------------------------- project two: mid-flight
    c2 = env['construction.contract'].search(
        [('name', '=', 'DEMO/CON/002')], limit=1)
    p2 = c2.project_id
    tasks2 = env['project.task'].search([('project_id', '=', p2.id)])
    if not tasks2:
        log(f"{p2.name}: no board - its contract was made directly, not "
            f"from a quotation, so nothing planned it")
    else:
        done = part = 0
        for index, task in enumerate(tasks2):
            if not task.qty_agreed:
                continue
            if index % 3 == 0:
                task.with_user(surveyor).qty_executed = task.qty_agreed
                task.check_ids.with_user(surveyor).write({'is_done': True})
                task.with_user(pm).state = '1_done'
                done += 1
            elif index % 3 == 1:
                task.with_user(surveyor).qty_executed = round(
                    task.qty_agreed * 0.4, 3)
                # first check ticked, the rest left open on purpose
                task.check_ids[:1].with_user(surveyor).write({'is_done': True})
                part += 1
        tasks2.invalidate_recordset()
        c2.invalidate_recordset()
        log(f"{p2.name}: {len(tasks2)} tasks, {done} finished, {part} part "
            f"built, board at {c2.board_progress:.1f}%")
        log(f"  {c2.open_check_count} checks not ticked - try closing one of "
            f"those tasks and the gate refuses, naming them")
    env.cr.commit()

    print("\nstage 5 committed.")


run(env)
