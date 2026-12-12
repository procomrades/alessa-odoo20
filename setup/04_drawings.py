"""Seed a drawing register on the demo villa project. Idempotent."""
from datetime import timedelta

project = env['project.project'].search([('name', '=', 'فيلا سكنية 400م² — الفنيطيس')], limit=1)
consultant = env['res.partner'].search([('name', '=', 'مكتب الفيحاء للاستشارات الهندسية')], limit=1)
if not consultant:
    consultant = env['res.partner'].create({'name': 'مكتب الفيحاء للاستشارات الهندسية'})

D = env['construction.drawing']
R = env['construction.drawing.revision']
today = env.cr.now().date()
ref = env.ref


def attach(name):
    return env['ir.attachment'].create({'name': name, 'raw': b'%PDF-1.4 demo drawing'})


# code, title, discipline, type, planned offset (days from today)
SHEETS = [
    ('ARC-101', 'مخطط الدور الأرضي', 'discipline_arc', 'shop', -40),
    ('ARC-102', 'مخطط الدور الأول', 'discipline_arc', 'shop', -35),
    ('ARC-201', 'الواجهات الأربع', 'discipline_arc', 'shop', -20),
    ('STR-101', 'مخطط الأساسات', 'discipline_str', 'ifc', -45),
    ('STR-201', 'تسليح الأعمدة', 'discipline_str', 'shop', -15),
    ('STR-202', 'تسليح السقف الأول', 'discipline_str', 'shop', 10),
    ('ELE-101', 'مسارات الإنارة — الأرضي', 'discipline_ele', 'shop', -8),
    ('MEC-101', 'مخطط التكييف — الأرضي', 'discipline_mec', 'shop', -3),
    ('PLB-101', 'مخطط الصرف الصحي', 'discipline_plb', 'shop', 14),
    ('ARC-901', 'مخطط ما بعد التنفيذ — الأرضي', 'discipline_arc', 'asbuilt', 60),
]

created = 0
for code, title, disc, dtype, offset in SHEETS:
    if D.search([('project_id', '=', project.id), ('code', '=', code)], limit=1):
        continue
    D.create({
        'code': code, 'name': title, 'project_id': project.id,
        'discipline_id': ref(f'pc_construction_drawings.{disc}').id,
        'drawing_type': dtype,
        'planned_submission_date': today + timedelta(days=offset),
    })
    created += 1

drawings = {d.code: d for d in D.search([('project_id', '=', project.id)])}


def revise(code, rev_desc, submitted_days_ago, outcome=None, comments=None, review_days=14):
    d = drawings[code]
    if d.revision_ids:
        return d.revision_ids.sorted('sequence')[-1]
    rev = R.create({'drawing_id': d.id, 'description': rev_desc,
                    'review_days': review_days,
                    'submitted_date': today - timedelta(days=submitted_days_ago)})
    rev.attachment_ids = attach(f'{code}.pdf')
    rev.action_submit()
    if outcome:
        rev.reviewer_id = consultant.id
        rev.returned_date = today - timedelta(days=max(submitted_days_ago - 10, 0))
        if comments:
            rev.comments = comments
        getattr(rev, outcome)()
    return rev


# a register with every outcome represented
revise('ARC-101', 'الإصدار الأول', 38, 'action_approve')
revise('ARC-102', 'الإصدار الأول', 33, 'action_approve_with_comments',
       'يرجى تعديل أبعاد بئر السلم وإعادة الإصدار.')
revise('STR-101', 'الإصدار الأول', 43, 'action_approve')
revise('STR-201', 'الإصدار الأول', 13, 'action_reject',
       'نسب التسليح غير مطابقة للمواصفات — يعاد التقديم.')
revise('ELE-101', 'الإصدار الأول', 30, review_days=7)   # submitted, consultant late
revise('MEC-101', 'الإصدار الأول', 2)                    # submitted, within review period

# the rejected sheet comes back as R1
str201 = drawings['STR-201']
if len(str201.revision_ids) == 1:
    r1 = R.create({'drawing_id': str201.id, 'description': 'تصحيح نسب التسليح'})
    r1.attachment_ids = attach('STR-201-R1.pdf')
    r1.action_submit()

# a transmittal covering what went out this week
T = env['construction.transmittal']
trn = T.search([('project_id', '=', project.id)], limit=1)
if not trn:
    revs = (drawings['MEC-101'].revision_ids | str201.revision_ids.sorted('sequence')[-1:])
    trn = T.create({
        'project_id': project.id, 'partner_id': consultant.id,
        'purpose': 'approval',
        'line_ids': [(0, 0, {'revision_id': r.id, 'copies': 2}) for r in revs],
    })
    trn.action_send()

env.cr.commit()

# -------------------------------------------------------------- report
all_d = D.search([('project_id', '=', project.id)], order='discipline_id, code')
print()
print(f"{'drawing':<10}{'title':<30}{'type':<10}{'rev':<5}{'status':<22}{'overdue':<8}")
print("-" * 86)
for d in all_d:
    print(f"{d.code:<10}{(d.name or '')[:28]:<30}{d.drawing_type:<10}"
          f"{d.current_revision or '-':<5}{d.state:<22}{'YES' if d.is_overdue else '':<8}")
print("-" * 86)
print(f"drawings {len(all_d)} | revisions {R.search_count([('project_id','=',project.id)])} "
      f"| overdue submissions {len(all_d.filtered('is_overdue'))} "
      f"| overdue reviews {R.search_count([('project_id','=',project.id)]) and len(R.search([('project_id','=',project.id)]).filtered('is_review_overdue'))}")
print(f"transmittal: {trn.name} — {trn.drawing_count} drawings — {trn.state}")
