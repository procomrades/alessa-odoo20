"""Put the administrator in the estimating groups.

The groups ship empty, and nothing else puts anybody in them, so the module
installed and every screen behind its menu refused everybody - a gated
module that nobody is in is a module that is not installed.

It is done here rather than in the security XML because it cannot be done
there: both sides of the membership are noupdate records - the groups are
ours and declared noupdate, base.user_admin belongs to the base module - and
the loader skips a write to a noupdate record without saying so. Two
attempts loaded cleanly and had no effect at all, which is the worst kind of
failure to find later.

It does not weaken the separation the module enforces. That rule is checked
on the record, by comparing who prepared an estimate with who is approving
it, so the administrator holding both rights still cannot approve his own
price.
"""
import logging

_logger = logging.getLogger(__name__)

GROUPS = ('pc_construction_estimating.group_estimator',
          'pc_construction_estimating.group_estimate_approver')


def grant_admin_estimating(env):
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
        _logger.info("estimating: granted %s to %s",
                     ", ".join(added), admin.login)


def post_init_hook(env):
    grant_admin_estimating(env)
