"""Put the right names on the certificates the seeds signed as OdooBot.

Printing a subcontractor's certificate showed four signature lines, and
all four said OdooBot: an older seed had run the whole approval chain
through `odoo shell`, which acts as the superuser. The document is for
the subcontractor to sign against; a column of OdooBot is not a
signature, and it hides the one thing those four lines exist to show -
that four different people looked at it.

Two different repairs, because the records are not in the same state and
honesty costs more than consistency here:

* **A certificate that is not posted** is genuinely re-approved. It goes
  back to draft and the chain is run again, each step by the person whose
  step it is, so the stamps are written by the model the way they would
  be if those four had clicked. The model's own rule - every stage a
  different person - has to pass for it to work at all.

* **A posted certificate is not re-run.** Its journal entry exists and
  reversing real accounting to fix a name would be a worse lie than the
  name. The stamps are corrected in place and a note is left on the
  record saying so, in as many words.

Nothing here invents an approval that the demo did not intend: these are
the people the seeds meant to act, and did not.

    odoo shell -d <database> < setup/demo/fix_signatures.py
"""

# login -> the role it signs for
ROLES = {
    'prepared_uid': 'demo.estimator',
    'qs_uid': 'demo.surveyor',
    'pm_uid': 'demo.pm',
    'finance_uid': 'demo.accountant',
}

# the customer's certificate carries two stamps, not four
CUSTOMER_ROLES = {
    'submitted_uid': 'demo.surveyor',
    'approved_uid': 'demo.accountant',
}

NOTE = ("صُحّحت أسماء التوقيع: اعتمد سكربت البذر هذه الشهادة بهوية OdooBot، "
        "فظهرت أربع توقيعات باسم واحد. الشهادة مرحّلة وقيدها قائم، فلم "
        "يُعَد تشغيل الاعتماد - صُحّحت الأسماء فقط، وهذه الملاحظة تقول ذلك.")

CUSTOMER_NOTE = ("صُحّحت أسماء التوقيع: رفع سكربت البذر هذه الشهادة واعتمدها "
                 "بهوية OdooBot. الشهادة مرحّلة، فصُحّحت الأسماء دون إعادة "
                 "تشغيل الاعتماد.")


# The aluminium and kitchens companies were seeded with one demo person,
# the quantity surveyor, so their certificates were approved by the
# superuser for want of a second pair of eyes - which is the one thing
# the two stamps exist to prove. They get an operations manager: a role,
# named the way their surveyor is, not an invented person.
SIBLING_ROLES = {
    'submitted_uid': 'demo.qs',
    'approved_uid': 'demo.manager',
}
MANAGER = {'login': 'demo.manager', 'name': "مدير العمليات - عرض"}


def manager(env):
    user = env['res.users'].search([('login', '=', MANAGER['login'])], limit=1)
    if user:
        return user
    groups = [env.ref('base.group_user').id]
    for name in ('project.group_project_manager',
                 'account.group_account_invoice',
                 'sales_team.group_sale_salesman'):
        group = env.ref(name, raise_if_not_found=False)
        if group:
            groups.append(group.id)
    user = env['res.users'].create({
        'name': MANAGER['name'], 'login': MANAGER['login'],
        'password': MANAGER['login'], 'lang': 'ar_001',
        'company_id': env.company.id, 'company_ids': [(6, 0, env.company.ids)],
        'group_ids': [(6, 0, groups)],
    })
    print(f"  created {user.name} to be the second pair of eyes")
    return user


def users(env):
    found = {}
    for field, login in list(ROLES.items()) + list(CUSTOMER_ROLES.items()):
        user = env['res.users'].search([('login', '=', login)], limit=1)
        if user:
            found[field] = user
    if set(CUSTOMER_ROLES) - set(found):
        # A sibling company: one demo person, and the manager we add.
        qs = env['res.users'].search(
            [('login', '=', SIBLING_ROLES['submitted_uid'])], limit=1)
        if qs:
            found['submitted_uid'] = qs
            found['approved_uid'] = manager(env)
    return found


def run(env):
    root = env.ref('base.user_root')
    people = users(env)
    if set(CUSTOMER_ROLES) - set(people):
        print(f"{env.cr.dbname}: no demo people to sign with; nothing done")
        return

    redone, corrected = [], []

    Sub = (env['construction.subcontract.certificate']
           if 'construction.subcontract.certificate' in env
           else env['res.users'].browse())
    for cert in Sub.search([]) if set(ROLES) <= set(people) else []:
        # A certificate that has been approved or certified carries four
        # names. A missing one is the same fault as OdooBot's: the first
        # run of this script cleared the stamps before re-approving, and
        # `action_submit` does not write the preparer, so it left the
        # preparer's line blank on the very certificate it had fixed.
        if cert.state not in ('approved', 'posted'):
            continue
        stamped = [f for f in ROLES
                   if not cert[f] or cert[f].id == root.id]
        if not stamped:
            continue
        if cert.state == 'posted':
            cert.write({f: people[f].id for f in ROLES})
            cert.message_post(body=NOTE)
            corrected.append(cert.name)
            continue
        # Not posted: do it properly, step by step, as the four of them.
        # The preparer is written here rather than cleared, because
        # preparing is not an approval step and nothing stamps it later.
        cert.write({'state': 'draft',
                    'prepared_uid': people['prepared_uid'].id,
                    **{f: False for f in ROLES if f != 'prepared_uid'}})
        cert.with_user(people['prepared_uid']).action_submit()
        cert.with_user(people['qs_uid']).action_approve_qs()
        cert.with_user(people['pm_uid']).action_approve_pm()
        cert.with_user(people['finance_uid']).action_approve_finance()
        cert.invalidate_recordset()
        redone.append(f"{cert.name} ({cert.state})")

    Cust = env['construction.payment.certificate']
    for cert in Cust.search([]):
        stamped = [f for f in CUSTOMER_ROLES
                   if cert[f] and cert[f].id == root.id]
        if not stamped:
            continue
        cert.write({f: people[f].id for f in CUSTOMER_ROLES})
        cert.message_post(body=CUSTOMER_NOTE)
        corrected.append(cert.name)

    print(f"{env.cr.dbname}: {len(redone)} certificate(s) re-approved by the "
          f"four of them: {', '.join(redone) or '-'}")
    print(f"  {len(corrected)} posted certificate(s) corrected in place with "
          f"a note: {', '.join(corrected) or '-'}")
    env.cr.commit()


run(env)  # noqa: F821  - env is the shell's
