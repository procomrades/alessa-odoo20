"""Stage 2: demo users with real role separation, then walk project one.

Every approval is made by somebody who is allowed to make it and who is not
the person who raised it, because that segregation is one of the things the
system enforces - driving it with a superuser would demonstrate nothing.
"""

from odoo import Command

PWD_NOTE = "password set from the environment, not printed"
ASSUMPTION = (
    "<p><b>DEMO ASSUMPTION - not approved company policy.</b> "
    "Figures and periods on this record were chosen to make the "
    "demonstration coherent.</p>")


def log(m):
    print(f"  {m}")


SKIPPED = []


def g(env, xid):
    """The group's id, or None where its module is not installed here.

    None is recorded rather than passed over in silence. The siblings do not
    carry every module the contracting company does, so a role that is given
    thirteen rights on one database is created with seven on another - and
    the first run said nothing about it, which reads as six rights quietly
    lost rather than six modules absent.
    """
    rec = env.ref(xid, raise_if_not_found=False)
    if not rec:
        SKIPPED.append(xid)
        return None
    return rec.id


def demo_users(env):
    """Six roles, each holding only the rights its job needs."""
    base = g(env, 'base.group_user')
    roles = {
        # DEMO ROLE DECISION: the estimator also holds project manager,
        # because confirming an accepted quotation writes the project and
        # its task board, and Odoo checks write access on the project for
        # that. Splitting it would mean nobody could close the step: the
        # salesperson has the CRM rights, the project manager has the
        # project rights, and confirmation needs both.
        'estimator': ("بدر الحربي - مقدِّر", 'demo.estimator', [
            'sales_team.group_sale_salesman',
            'project.group_project_manager',
            # he builds the price; he does not commit the company to it
            'pc_construction_estimating.group_estimator']),
        'pm': ("نوف الدويسان - مدير مشروع", 'demo.pm', [
            'project.group_project_manager',
            'pc_construction_cost_hierarchy.group_cost_node_manager']),
        'buyer': ("يوسف العيدان - مشتريات", 'demo.buyer', [
            'purchase.group_purchase_manager', 'stock.group_stock_user']),
        'surveyor': ("مريم الفيلكاوي - مساحة", 'demo.surveyor', [
            'project.group_project_user', 'account.group_account_invoice']),
        'accountant': ("سعود المطيري - مالية", 'demo.accountant', [
            'account.group_account_manager']),
        'director': ("هيا الجاسم - إدارة", 'demo.director', [
            'account.group_account_manager',
            'purchase.group_purchase_manager',
            'project.group_project_manager',
            'pc_construction_cost_hierarchy.group_budget_approver',
            'pc_construction_inspection.group_inspection_waiver',
            'pc_construction_lifecycle.group_change_order_approver',
            'pc_construction_lifecycle.group_project_closer',
            'pc_construction_owner_materials.group_owner_material_authoriser',
            # approving an estimate is committing to a price, which is hers
            'pc_construction_estimating.group_estimate_approver',
            'stock.group_tracking_owner',
            'stock.group_stock_manager']),
    }
    users = {}
    for key, (name, login, groups) in roles.items():
        user = env['res.users'].search([('login', '=', login)], limit=1)
        ids = [base] + [g(env, x) for x in groups]
        ids = [i for i in ids if i]
        if user:
            user.group_ids = [Command.set(ids)]
        else:
            user = env['res.users'].create({
                'name': name, 'login': login,
                'group_ids': [Command.set(ids)]})
        users[key] = user
        log(f"{key:11} {name:32} ({login}) - {len(ids)} groups")
    if SKIPPED:
        log("")
        log(f"{len(set(SKIPPED))} group(s) do not exist on this database, so "
            f"the roles above are missing them:")
        for xid in sorted(set(SKIPPED)):
            log(f"   - {xid}")
        log("Install the module that declares it if the role needs it here.")
    return users




def run(env):
    print("=" * 110)
    print("DEMO USERS - six roles, each holding only what its job needs")
    print("=" * 110)
    demo_users(env)
    env.cr.commit()
    print("\ncommitted. No passwords are set here.")


run(env)
