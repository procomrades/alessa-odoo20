from odoo import fields, models


class ConstructionDrawingDiscipline(models.Model):
    _name = 'construction.drawing.discipline'
    _description = "Drawing Discipline"
    _order = 'sequence, name'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, help="Short code used in drawing numbers, e.g. ARC.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _unique_code = models.Constraint(
        'unique(code)', "A discipline code must be unique.")
