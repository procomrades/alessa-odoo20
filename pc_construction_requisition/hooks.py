"""Put the administrator in the material requisitions groups.

The four groups shipped empty and nothing else grants material.request
at all, so the module installed and no user in the system - the administrator
included - could open a single requisition. A gated module that nobody is in
is a module that is not installed.

It is done here, not in the security XML: both sides of the membership are
noupdate records - these groups are declared noupdate, base.user_admin
belongs to the base module - and the loader skips a write to a noupdate
record without a word. Two such attempts on the estimating module loaded
cleanly and changed nothing, which is why this is Python.

It takes no control away. Separation of duties is enforced on the record, by
_check_separation, which compares who raised a requisition with who is
approving it, and refuses the same person twice.
"""
import logging

_logger = logging.getLogger(__name__)

GROUPS = (
    'pc_construction_requisition.group_material_request_user',
    'pc_construction_requisition.group_material_request_engineer',
    'pc_construction_requisition.group_material_request_manager',
    'pc_construction_requisition.group_material_request_procurement',
)


def grant_admin_access(env):
    admin = env.ref('base.user_admin', raise_if_not_found=False)
    if not admin:
        return
    added = []
    for xmlid in GROUPS:
        group = env.ref(xmlid, raise_if_not_found=False)
        if group and admin not in group.user_ids:
            group.sudo().user_ids = [(4, admin.id)]
            added.append(group.display_name)
    if added:
        _logger.info("material requisitions: granted %s to %s",
                     ", ".join(added), admin.login)


def post_init_hook(env):
    grant_admin_access(env)
