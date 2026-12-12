"""Grant the administrator the estimating groups on databases already built.

post_init_hook covers a fresh install. The three companies already running
installed the module when it granted nobody anything, so they need the same
write once, here.
"""
from odoo import SUPERUSER_ID, api

from odoo.addons.pc_construction_estimating.hooks import grant_admin_estimating


def migrate(cr, version):
    grant_admin_estimating(api.Environment(cr, SUPERUSER_ID, {}))
