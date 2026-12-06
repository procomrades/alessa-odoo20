from odoo import fields, models


class FsmWorksheetTemplate(models.Model):
    """A checklist for one kind of visit."""
    _name = 'fsm.worksheet.template'
    _description = "Field Service Worksheet Template"
    _order = 'sequence, name'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    note = fields.Text(string="Instructions", translate=True)
    line_ids = fields.One2many('fsm.worksheet.template.line', 'template_id')


class FsmWorksheetTemplateLine(models.Model):
    _name = 'fsm.worksheet.template.line'
    _description = "Worksheet Template Line"
    _order = 'sequence, id'

    template_id = fields.Many2one('fsm.worksheet.template', required=True,
                                  ondelete='cascade')
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Check", required=True, translate=True)
    answer_type = fields.Selection([
        ('check', "Pass / fail"),
        ('text', "Text"),
        ('measure', "Measurement"),
    ], default='check', required=True)
    required = fields.Boolean(default=True,
                              help="A visit cannot be completed while this is blank.")
