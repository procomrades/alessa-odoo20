"""Bring open task cards up to their stage's checklist.

The checks are copied onto a card when the job is confirmed, so deepening
a cycle's checklist reaches the next job and not the one running. A card
is brought up to date by adding what is missing and removing only what is
both gone from the stage and never ticked: a ticked check is evidence of
something somebody looked at, and is kept whatever the template now says.
"""
Task = env['project.task']
added = removed = kept = 0
for task in Task.search([('cycle_stage_id', '!=', False)]):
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
print(f"  added {added}, removed {removed} untouched, kept {kept} already ticked")
counts = {}
for task in Task.search([('cycle_stage_id', '!=', False)]):
    counts.setdefault(len(task.check_ids), 0)
    counts[len(task.check_ids)] += 1
print("  checks per card:", dict(sorted(counts.items())))
env.cr.commit()
