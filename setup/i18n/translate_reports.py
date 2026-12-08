"""Arabic on the printed paper: the company's language, and report names.

Rendering a report proved two things the catalogue could not. The text was
already translated, but every document came out in English and
left-to-right, because /report/pdf/... runs through http_routing and that
sets the request language to the frontend default. Our templates now take
the language from the company that issues the paper - which only works if
the company says what language it reads.

So: the three companies' own partner records are set to Arabic, and so
are their Kuwaiti customers and vendors, because a document is printed in
the reader's language and these readers read Arabic. A partner who reads
English keeps English, and their paper will print in English, which is
the point of taking it from the partner rather than fixing it in the
template.

The Construction app's three "Work Completion Certificate" reports are
named on the record, as its menus were.

    odoo shell -d <database> < setup/i18n/translate_reports.py
"""

REPORT_NAMES = {
    "Work Completion Certificate": "شهادة إنجاز أعمال",
    "Payment Certificate": "شهادة دفع مرحلية",
    "Drawing Register": "سجل المخططات",
    "Drawing Transmittal": "محضر تسليم مخططات",
    "Service Report": "تقرير خدمة ميدانية",
    "Audit Pack Cover": "غلاف حزمة التدقيق",
}


def is_english(text):
    latin = sum(ch.isascii() and ch.isalpha() for ch in text or '')
    arabic = sum('؀' <= ch <= 'ۿ' for ch in text or '')
    return latin > arabic


def run(env):
    kuwait = env.ref('base.kw')

    companies = env['res.company'].search([])
    partners = companies.mapped('partner_id')
    partners |= env['res.partner'].search([
        ('country_id', '=', kuwait.id), ('lang', '!=', 'ar_001'),
    ])

    # Country is the wrong signal on its own: the demo's subcontractors
    # were created without one, so a subcontractor called مؤسسة الديرة
    # للمقاولات العامة was still set to English, and - the rule working
    # exactly as written - his certificate printed in English. A partner
    # whose own name is Arabic reads Arabic.
    partners |= env['res.partner'].search([('lang', '!=', 'ar_001')]).filtered(
        lambda p: sum('؀' <= ch <= 'ۿ' for ch in p.name or '')
        > sum(ch.isascii() and ch.isalpha() for ch in p.name or ''))
    changed = partners.filtered(lambda p: p.lang != 'ar_001')
    changed.write({'lang': 'ar_001'})
    print(f"{env.cr.dbname}: {len(changed)} partner(s) now read Arabic, "
          f"{', '.join(companies.mapped('name'))} among them")

    # The letterhead's address is not read from the partner each time it
    # is printed: `company_details` is an HTML snippet written once, when
    # the company was created, and it still said "Kuwait City / Kuwait"
    # long after the partner itself read مدينة الكويت. No catalogue can
    # reach it, because it is content, not a label. It is rebuilt here
    # from the partner as it now stands.
    letterheads = 0
    for company in companies:
        partner = company.partner_id.with_context(lang='ar_001')
        lines = [partner.street, partner.street2, partner.city,
                 partner.state_id.name, partner.country_id.name]
        address = '<br>\n'.join(line for line in lines if line)
        details = '<div>%s</div>' % address if address else False
        if details and company.company_details != details:
            company.company_details = details
            letterheads += 1
    print(f"  {letterheads} letterhead address(es) rebuilt from the partner")

    named = 0
    for report in env['ir.actions.report'].search([]):
        current = report.with_context(lang='ar_001').name or ''
        if not is_english(current):
            continue
        arabic = REPORT_NAMES.get(report.with_context(lang='en_US').name)
        if arabic:
            report.with_context(lang='ar_001').name = arabic
            named += 1
    print(f"  {named} report name(s) now read Arabic")
    env.cr.commit()


run(env)  # noqa: F821  - env is the shell's
