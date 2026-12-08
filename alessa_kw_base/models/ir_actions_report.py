from odoo import models


class IrActionsReport(models.Model):
    """A printed document is in the reader's language, not the route's.

    Measured, not assumed: a payment certificate for a Kuwaiti client,
    printed by a Kuwaiti engineer from a Kuwaiti company, came out in
    English. Everything was translated - the template, the labels, the
    selections - and the document was still English, because a report is
    fetched over `/report/pdf/...`, that route is declared `website=True`,
    and http_routing sets the request language to the frontend default
    before the report is ever rendered. The language of the HTTP request
    had decided what language the company's paper is in.

    So the document decides instead, in the order that matches who the
    paper is for:

    1. the partner it is addressed to, when the document names one - a
       client who reads English gets English, which is the whole reason
       for taking it from the partner rather than forcing Arabic here;
    2. otherwise the company issuing it;
    3. otherwise the person printing.

    Nothing here is hard-coded to Arabic: these companies print Arabic
    because their partner records say they read Arabic.
    """
    _inherit = 'ir.actions.report'

    def _document_lang(self, report_ref, docids):
        report = self._get_report(report_ref)
        if not report or not report.model or report.model not in self.env:
            return False
        records = self.env[report.model].browse(docids or [])
        for record in records[:1]:
            for path in ('partner_id', 'subcontract_id.partner_id',
                         'contract_id.partner_id', 'project_id.partner_id'):
                target = record
                for name in path.split('.'):
                    target = target[name] if name in target._fields else None
                    if not target:
                        break
                if target and target.lang:
                    return target.lang
            company = (record.company_id
                       if 'company_id' in record._fields else None)
            if company and company.partner_id.lang:
                return company.partner_id.lang
        return self.env.company.partner_id.lang or self.env.user.lang

    def _render_qweb_html(self, report_ref, docids, data=None):
        lang = self._document_lang(report_ref, docids)
        if lang and lang != self.env.context.get('lang'):
            self = self.with_context(lang=lang)
        return super(IrActionsReport, self)._render_qweb_html(
            report_ref, docids, data=data)
