from odoo import fields, models


class ProjectProject(models.Model):
    _inherit = 'project.project'

    is_fsm = fields.Boolean(
        string="Field Service", help="Tasks in this project are site visits.")
    fsm_worksheet_template_id = fields.Many2one(
        'fsm.worksheet.template', string="Default Worksheet",
        help="Copied onto a visit when it is scheduled, unless the visit names "
             "its own.")
