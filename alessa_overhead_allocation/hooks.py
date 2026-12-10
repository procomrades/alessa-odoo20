"""Put the administrator in the overhead allocation groups.

Both groups shipped empty, and the allocation model is gated entirely by
them: neither the administrator nor a project manager could open an
allocation run.

It is done here, not in the security XML: both sides of the membership are
noupdate records - these groups are declared noupdate, base.user_admin
belongs to the base module - and the loader skips a write to a noupdate
record without a word. Two such attempts on the estimating module loaded
cleanly and changed nothing, which is why this is Python.

It takes no control away. Separation of duties is enforced on the record, by
the review step, which refuses a run to whoever prepared it.
"""
import logging

_logger = logging.getLogger(__name__)

GROUPS = (
    'alessa_overhead_allocation.group_overhead_user',
    'alessa_overhead_allocation.group_overhead_manager',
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
        _logger.info("overhead allocation: granted %s to %s",
                     ", ".join(added), admin.login)


def post_init_hook(env):
    grant_admin_access(env)
