"""Stage 6: drawings against the stages they release.

A villa's drawings are not a list beside the programme: each one lets a
particular piece of work start. So they are raised per delivery stage, and
the state they are in decides whether that stage's work can close.

Project one is finished, so its drawings are all approved. Project two is
mid-flight, so some are still out for approval - which is what makes the
gate visible.
"""

from datetime import timedelta
from odoo import Command, fields

ASSUMPTION = "<p><b>DEMO ASSUMPTION - not approved company policy.</b></p>"

# (code, title, discipline, type, stage index, mandatory)
SHEETS = [
    ('STR-101', "مخطط الأساسات والقواعد", 'Structural',
     'ifc', 0, True),
    ('ARC-101', "مخطط الموقع العام والارتدادات", 'Architectural',
     'ifc', 0, True),
    ('STR-201', "تسليح الأعمدة والجسور", 'Structural', 'shop', 1, True),
    ('STR-202', "تسليح الأسقف", 'Structural', 'shop', 1, True),
    ('ARC-201', "مخططات المباني والقواطع", 'Architectural', 'shop', 1, False),
    ('ELE-301', "مسارات الكهرباء ولوحات التوزيع", 'Electrical',
     'shop', 2, True),
    ('MEC-301', "مخطط التكييف والدكت", 'Mechanical', 'shop', 2, True),
    ('PLB-301', "الصرف الصحي والتغذية", 'Plumbing', 'shop', 2, True),
    ('ARC-401', "تفاصيل العزل وطربال السطح", 'Architectural', 'shop', 3, True),
    ('ARC-501', "مخططات التشطيبات والأرضيات", 'Architectural',
     'shop', 4, True),
    ('ARC-502', "تفاصيل الجبس والديكورات", 'Architectural', 'shop', 4, False),
    ('ARC-901', "مخطط ما بعد التنفيذ (As-Built)", 'Architectural',
     'asbuilt', 5, True),
]


def log(m):
    print(f"  {m}")


def discipline(env, name):
    rec = env['construction.drawing.discipline'].search(
        [('name', '=', name)], limit=1)
    return rec or env['construction.drawing.discipline'].create({
        'name': name, 'code': name[:3].upper()})


def run(env):
    print("=" * 110)
    print("STAGE 6 - drawings against the stages they release")
    print("=" * 110)
    Drawing = env['construction.drawing']
    Revision = env['construction.drawing.revision']
    pm = env['res.users'].search([('login', '=', 'demo.pm')], limit=1)
    consultant = env['res.partner'].search(
        [('name', 'like', 'نورة كريم')], limit=1)

    for contract_name, finished in (('DEMO/CON/001', True),
                                    ('DEMO/CON/002', False)):
        contract = env['construction.contract'].search(
            [('name', '=', contract_name)], limit=1)
        if not contract:
            continue
        project = contract.project_id
        order = env['sale.order'].search(
            [('construction_contract_id', '=', contract.id)], limit=1)
        stages = order.cycle_id.stage_ids
        if not stages:
            log(f"{project.name}: no delivery cycle, skipped")
            continue
        existing = Drawing.search([('project_id', '=', project.id)])
        if existing:
            log(f"{project.name}: {len(existing)} drawings already, skipped")
            continue

        start = contract.date_start or fields.Date.context_today(env.user)
        made = approved = pending = 0
        for index, (code, title, disc, kind, stage_i, mandatory) in enumerate(
                SHEETS):
            stage = stages[min(stage_i, len(stages) - 1)]
            drawing = Drawing.with_user(pm or env.user).create({
                'code': code,
                'name': title,
                'project_id': project.id,
                'discipline_id': discipline(env, disc).id,
                'drawing_type': kind,
                'cycle_stage_id': stage.id,
                'is_mandatory': mandatory,
                'planned_submission_date': start + timedelta(
                    days=20 + index * 12),
                'notes': "بيانات عرض.",
            })
            made += 1
            # a finished villa has everything back; a running one does not
            if finished or stage_i <= 1:
                state = 'approved_comments' if code == 'ARC-201' else 'approved'
            elif stage_i == 2:
                state = 'submitted'
            else:
                state = 'draft'
            if state != 'draft':
                Revision.with_user(pm or env.user).create({
                    'drawing_id': drawing.id,
                    'name': 'R0',
                    'submitted_date': start + timedelta(days=22 + index * 12),
                    'state': state,
                    'reviewer_id': consultant.id if consultant else False,
                    'returned_date': start + timedelta(days=30 + index * 12)
                    if state in ('approved', 'approved_comments') else False,
                })
            drawing.invalidate_recordset()
            if drawing.is_released:
                approved += 1
            elif drawing.is_mandatory:
                pending += 1
        log(f"{project.name[:34]:36} {made} drawings, {approved} released, "
            f"{pending} mandatory still awaited")
        env.cr.commit()

    print("\n--- what the gate now holds ---")
    # computed on read, so it is filtered here rather than searched
    candidates = env['project.task'].search([('cycle_stage_id', '!=', False)])
    held_tasks = candidates.filtered('blocking_drawing_count')
    for task in held_tasks[:6]:
        log(f"{task.name[:40]:42} waits on "
            f"{task.blocking_drawing_count} drawing(s): "
            f"{', '.join(task.blocking_drawing_ids.mapped('code'))}")
    log(f"{len(held_tasks)} tasks are held by a drawing that is not approved")
    print("\nstage 6 committed.")


run(env)
