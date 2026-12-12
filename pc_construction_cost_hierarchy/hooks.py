"""Put the administrator in the cost hierarchy groups.

The use group shipped empty, so the administrator could not read a cost
node at all - the project managers hold the manager group, and nobody held
the one that merely lets the hierarchy be read.

It is done here, not in the security XML: both sides of the membership are
noupdate records - these groups are declared noupdate, base.user_admin
belongs to the base module - and the loader skips a write to a noupdate
record without a word. Two such attempts on the estimating module loaded
cleanly and changed nothing, which is why this is Python.

It takes no control away. Separation of duties is enforced on the record, by
the budget approval step, which is a separate group and is not granted
here.
"""
import logging

_logger = logging.getLogger(__name__)

GROUPS = (
    'pc_construction_cost_hierarchy.group_cost_node_user',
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
        _logger.info("cost hierarchy: granted %s to %s",
                     ", ".join(added), admin.login)


def post_init_hook(env):
    grant_admin_access(env)
