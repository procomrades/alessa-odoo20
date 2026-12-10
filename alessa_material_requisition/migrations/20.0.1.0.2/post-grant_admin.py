"""Grant the administrator these groups on databases already built.

post_init_hook covers a fresh install. The three companies already running
installed this module when it granted nobody anything, so they need the
same write once, here.
"""
from odoo import SUPERUSER_ID, api

from odoo.addons.alessa_material_requisition.hooks import grant_admin_access


def migrate(cr, version):
    grant_admin_access(api.Environment(cr, SUPERUSER_ID, {}))
