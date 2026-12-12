"""مستندات التقديم - the papers a Kuwaiti tender is refused without.

A tender is refused whole, at the window, for one certificate that expired
last month. The envelope comes back unopened: the document fee is gone,
the weeks of pricing are gone, and nobody is told which paper it was. So
each one is a row with a date on it, and the submission reads the rows.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# The six a Kuwaiti tender asks for as a matter of course. Mandatory by
# default and individually relaxable, because a private plot tender does
# not always ask for the national-manpower certificate and a tender with no
# bond does not need one - but the default is what the Central Agency wants,
# so forgetting to tick something leaves it required rather than optional.
DOCUMENT_TYPES = [
    ('company_license', "الرخصة التجارية"),
    ('chamber_cert', "شهادة غرفة التجارة"),
    ('manpower_cert', "شهادة نسبة العمالة الوطنية"),
    ('zakat_tax_cert', "براءة ذمة - الزكاة والضريبة"),
    ('tender_bond', "الكفالة الابتدائية"),
    ('priced_boq', "جدول الكميات المسعر"),
]


class ConstructionTenderChecklist(models.Model):
    _name = 'construction.tender.checklist'
    _description = "Tender Submission Document"
    _order = 'tender_id, sequence, id'

    tender_id = fields.Many2one('construction.tender', required=True,
                                ondelete='cascade', index=True,
                                string="المناقصة")
    company_id = fields.Many2one(related='tender_id.company_id', store=True)
    sequence = fields.Integer(default=10)
    document_type = fields.Selection(DOCUMENT_TYPES, required=True,
                                     string="المستند")
    is_mandatory = fields.Boolean(
        default=True, string="إلزامي",
        help="يُرفع عن مستند لا تطلبه هذه المناقصة بعينها. والافتراضي "
             "إلزامي، فنسيان الإشارة يُبقيه مطلوباً لا يُسقطه.")
    is_ready = fields.Boolean(
        string="جاهز", help="المستند بيدنا وصالح للتقديم.")
    expiry_date = fields.Date(
        string="تاريخ الانتهاء",
        help="تاريخ انتهاء الشهادة. يُترك فارغاً لما لا ينتهي.")
    is_expired = fields.Boolean(
        compute='_compute_is_expired', store=True, string="منتهي",
        help="الشهادة المنتهية كالمفقودة عند الفتح، فتُقرأ كذلك.")
    reference = fields.Char(string="الرقم المرجعي")
    note = fields.Char(string="ملاحظة")

    _type_once_per_tender = models.Constraint(
        'unique(tender_id, document_type)',
        "المستند مُسجَّل مرتين في المناقصة نفسها.")

    @api.model
    def _mandatory_types(self):
        """The set seeded onto a tender when its documents are bought."""
        return DOCUMENT_TYPES

    @api.depends('expiry_date')
    def _compute_is_expired(self):
        """Stored so the tender's gate can be searched and grouped on it.

        Stored and date-based means it is correct on the day it is written
        and stale the next midnight, which would be a real defect if the
        submission read it alone. It does not: _outstanding_documents is
        recomputed whenever the tender is read, and the daily cron walks
        every open tender. The store is for searching, not for deciding.
        """
        today = fields.Date.context_today(self)
        for document in self:
            document.is_expired = bool(
                document.expiry_date and document.expiry_date < today)

    @api.depends('document_type', 'tender_id')
    def _compute_display_name(self):
        labels = dict(DOCUMENT_TYPES)
        for document in self:
            document.display_name = labels.get(
                document.document_type, document.document_type or '')

    @api.constrains('is_ready', 'expiry_date')
    def _check_a_ready_document_is_not_already_expired(self):
        today = fields.Date.context_today(self)
        for document in self:
            if (document.is_ready and document.expiry_date
                    and document.expiry_date < today):
                raise ValidationError(_(
                    "%(name)s انتهت في %(date)s، فلا تُعلَّم جاهزة. "
                    "المنتهية كالمفقودة عند فتح المظاريف.",
                    name=document.display_name, date=document.expiry_date))

    def action_mark_ready(self):
        self.write({'is_ready': True})
        return True
