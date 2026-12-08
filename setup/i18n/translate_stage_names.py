"""Arabic for the task stages, and a customer for the demo visits.

Two things found by opening a field service visit rather than reading the
catalogue: the status bar across the top read "New / In Progress / Done",
and the visit's customer was "Administrator".

Neither is a translation gap. A project's stages are records somebody
created, and so is the partner on a task - the catalogue has nothing to
say about either. The stage name is a translatable field, so the Arabic
goes into the ar_001 value and the English stays as it is; the customer
is plain data and is simply pointed at the company's own demo client.

    odoo shell -d <database> < setup/i18n/translate_stage_names.py
"""

STAGES = {
    "New": "جديدة",
    "In Progress": "قيد التنفيذ",
    "Done": "منجزة",
    "Completed": "مكتملة",
    "Cancelled": "ملغاة",
    "Canceled": "ملغاة",
    "To Do": "للتنفيذ",
    "Internal": "داخلي",
    "Inbox": "الوارد",
    "Today": "اليوم",
    "This Week": "هذا الأسبوع",
    "This Month": "هذا الشهر",
    "Later": "لاحقاً",
    "Backlog": "قائمة الانتظار",
    "Approved": "معتمدة",
    "Changes Requested": "مطلوب تعديلها",
}


def is_english(text):
    latin = sum(ch.isascii() and ch.isalpha() for ch in text or '')
    arabic = sum('؀' <= ch <= 'ۿ' for ch in text or '')
    return latin > arabic


def run(env):
    stages = env['project.task.type'].with_context(lang='ar_001').search([])
    done, unknown = 0, {}
    for stage in stages:
        if not is_english(stage.name):
            continue
        english = stage.with_context(lang='en_US').name
        arabic = STAGES.get(english)
        if not arabic:
            unknown[english] = unknown.get(english, 0) + 1
            continue
        stage.with_context(lang='ar_001').name = arabic
        done += 1
    print(f"{env.cr.dbname}: {done} stage name(s) now read Arabic")
    if unknown:
        print("  no Arabic yet (add them to STAGES):")
        for english, count in sorted(unknown.items()):
            print(f"    {english}  ({count})")

    # The demo visits were raised by a script with no customer, so the
    # task fell back to the user who created it: a screen showing
    # "Administrator" as the client is a screen nobody believes.
    # Field service is installed on the aluminium and kitchens companies
    # and not on contracting, so the field is not always there to search.
    if 'is_fsm' not in env['project.project']._fields:
        project = env['project.project'].browse()
    else:
        project = env['project.project'].search(
            [('is_fsm', '=', True)], limit=1)
    if not project:
        print("  no field service project here")
    else:
        visits = env['project.task'].search([('project_id', '=', project.id)])
        wrong = visits.filtered(
            lambda t: not t.partner_id or t.partner_id.user_ids)
        customer = env['res.partner'].search(
            [('customer_rank', '>', 0), ('user_ids', '=', False)], limit=1)
        if wrong and customer:
            wrong.partner_id = customer.id
            print(f"  {len(wrong)} visit(s) now belong to {customer.name}")
        elif wrong:
            print(f"  {len(wrong)} visit(s) have no real customer and this "
                  f"company has none to give them")

    env.cr.commit()


run(env)  # noqa: F821  - env is the shell's
