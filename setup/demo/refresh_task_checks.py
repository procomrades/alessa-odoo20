"""Bring open task cards up to their stage's checklist.

The checks are copied onto a card when the job is confirmed, so deepening
a cycle's checklist reaches the next job and not the one running. A card
is brought up to date by adding what is missing and removing only what is
both gone from the stage and never ticked: a ticked check is evidence of
something somebody looked at, and is kept whatever the template now says.
"""
FINISHED = ('1_done', '1_canceled')

Task = env['project.task']
added = removed = kept = skipped = 0
for task in Task.search([('cycle_stage_id', '!=', False)]):
    # Work that is already closed was built and checked under the checklist
    # of its day. Adding today's lines to it puts blank checks on finished
    # work - the card then reads as incomplete on a job that is handed over,
    # and the close gate would fire the next time anybody saves it. The
    # history keeps the list it was actually built against.
    if task.state in FINISHED:
        skipped += 1
        continue
    wanted = [l.strip() for l in (task.cycle_stage_id.checklist or '').splitlines()
              if l.strip()]
    if not wanted:
        continue
    have = {c.name: c for c in task.check_ids}
    for index, name in enumerate(wanted, start=1):
        if name in have:
            continue
        env['construction.task.check'].create({
            'task_id': task.id, 'name': name, 'sequence': index * 10})
        added += 1
    for name, check in have.items():
        if name in wanted:
            continue
        if check.is_done:
            kept += 1
            continue
        check.unlink()
        removed += 1
print(f"  added {added}, removed {removed} untouched, kept {kept} already ticked, left {skipped} finished card(s) alone")
counts = {}
for task in Task.search([('cycle_stage_id', '!=', False)]):
    counts.setdefault(len(task.check_ids), 0)
    counts[len(task.check_ids)] += 1
print("  checks per card:", dict(sorted(counts.items())))
env.cr.commit()
