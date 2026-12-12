"""Put the administrator in the subcontractor-certificate groups.

The four groups shipped empty. Four demo users were created to hold one
level each, which is what makes the four-eyes chain demonstrable, but it
left the administrator unable to open the screens at all - a certificate
could not even be read by the person who installs and supports the system.

It is done here, not in the security XML: both sides of the membership are
noupdate records - these groups are declared noupdate, base.user_admin
belongs to the base module - and the loader skips a write to a noupdate
record without saying so. Two such attempts on the estimating module loaded
cleanly and had no effect at all, which is why this is Python.

Holding all four levels does not let one person walk the chain. The
separation is enforced on the record, in _check_separation: whoever prepared
a certificate may not approve it, and whoever approved one level may not
approve another. Four distinct people are still required; the administrator
simply gets to see the document.
"""
import logging

_logger = logging.getLogger(__name__)

GROUPS = (
    'pc_construction_subcontract.group_subcontract_user',
    'pc_construction_subcontract.group_subcontract_qs',
    'pc_construction_subcontract.group_subcontract_pm',
    'pc_construction_subcontract.group_subcontract_finance',
)


def grant_admin_subcontract(env):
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
        _logger.info("subcontractor certificates: granted %s to %s",
                     ", ".join(added), admin.login)


def post_init_hook(env):
    grant_admin_subcontract(env)
