"""Create one demo user per subcontractor-certificate role. Idempotent.

The four groups ship empty. The administrator is granted all four by the
module's own hook, so the screens can be opened and supported - but holding
them is not permission to sign twice: segregation of duties is enforced in
code, on the record, so the user who prepares a certificate may not certify
it and whoever signs one level may not sign another. A single user therefore
cannot stand in for the whole chain. Each user here holds exactly one level,
which is what makes the four-eyes workflow demonstrable on screen.

Run:  odoo shell -d <db> < 16_subcontract_users.py
"""
from odoo import Command

PASSWORD = 'demo1234'

ROLES = [
    ('engineer', 'خالد منصور', 'Site Engineer',
     'pc_construction_subcontract.group_subcontract_user',
     # a site engineer works the delivery cycle's tasks, so he needs
     # Project user; it does not let him mark a payment stage reached
     ['project.group_project_user']),
    ('surveyor', 'حصة فيصل', 'Quantity Surveyor',
     'pc_construction_subcontract.group_subcontract_qs', []),
    ('pm', 'عبدالله ناصر', 'Project Manager',
     'pc_construction_subcontract.group_subcontract_pm', []),
    # finance also needs billing access, to open the vendor bill the
    # certificate posts from the smart button on its form
    ('finance', 'نورة كريم', 'Finance',
     'pc_construction_subcontract.group_subcontract_finance',
     ['account.group_account_invoice']),
]

U = env['res.users']
company = env.company
created, updated = [], []

for login, name, title, group_xmlid, extra in ROLES:
    group = env.ref(group_xmlid)
    groups = [group] + [env.ref(x) for x in extra]
    user = U.with_context(active_test=False).search([('login', '=', login)], limit=1)
    values = {
        'name': name,
        'login': login,
        'password': PASSWORD,
        'company_id': company.id,
        'company_ids': [Command.set([company.id])],
        'group_ids': [Command.set([g.id for g in groups])],
        'active': True,
    }
    if user:
        user.write(values)
        updated.append(user)
    else:
        created.append(U.create(values))

print()
print(f"{'login':<12}{'name':<18}{'role':<20}{'groups held'}")
print("-" * 88)
for login, name, title, group_xmlid, extra in ROLES:
    user = U.search([('login', '=', login)], limit=1)
    held = [g.name for g in user.group_ids
            if g.privilege_id and 'Subcontractor' in (g.privilege_id.name or '')]
    print(f"{login:<12}{name:<18}{title:<20}{', '.join(held) or '—'}")
print("-" * 88)
print(f"created: {len(created)}   updated: {len(updated)}   password: {PASSWORD}")

# a user who holds two levels would defeat the control the demo is meant to show
LEVELS = ['pc_construction_subcontract.group_subcontract_qs',
          'pc_construction_subcontract.group_subcontract_pm',
          'pc_construction_subcontract.group_subcontract_finance']
level_ids = [env.ref(x).id for x in LEVELS]
for login, *_ in [(r[0],) for r in ROLES]:
    user = U.search([('login', '=', login)], limit=1)
    held = [i for i in user.group_ids.ids if i in level_ids]
    assert len(held) <= 1, f"{login} holds {len(held)} approval levels"
print("segregation of duties: no user holds more than one approval level")

env.cr.commit()
