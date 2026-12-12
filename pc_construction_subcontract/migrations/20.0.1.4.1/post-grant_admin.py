"""Grant the administrator the certificate groups on databases already built.

post_init_hook covers a fresh install. The three companies already running
installed this module when it granted nobody anything, so they need the
same write once, here.
"""
from odoo import SUPERUSER_ID, api

from odoo.addons.pc_construction_subcontract.hooks import grant_admin_subcontract


def migrate(cr, version):
    grant_admin_subcontract(api.Environment(cr, SUPERUSER_ID, {}))
