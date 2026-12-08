"""Arabic on the customer portal.

The client's own pages - /my - came out in English while the client was
logged in, the company was Arabic and the whole back office was Arabic.
Nothing was missing: something was choosing. http_routing takes the
front end's language from the URL, then a cookie, then the context, and
finally from the default language for new partners, which was not set -
so it fell back to whichever language happened to be first. That default
is set in translate_data.py, and with it /my/home comes out Arabic and
right to left without any /ar/ in the address.

What was left after that is this file's work: three portal cards whose
text is a data record rather than a label, and the word Logout, which
lives in the markup of two core views. Core addons are not edited, so
the Arabic is written on the view record, which is where Odoo keeps a
view's translation anyway.

There is no website here. Odoo's website module is not installed on any
of the three companies, so there is nothing else to translate - and a
page that does not exist is not a gap.

    odoo shell -d <database> < setup/i18n/translate_portal.py
"""

import re

ENTRIES = {
    "Follow and comments tasks of your projects":
        "تابع مهام مشاريعك وعلّق عليها",
    "Connection & Security": "الاتصال والأمان",
    "Discuss": "المحادثة",
    "Access your conversations": "ادخل إلى محادثاتك",
}

# Words sitting in the markup of a core view.
MARKUP = {
    "Logout": "تسجيل الخروج",
    "Log out": "تسجيل الخروج",
    "My Account": "حسابي",
    "Preferences": "التفضيلات",
    "Documents": "المستندات",
    "Home": "الرئيسية",
}


def is_english(text):
    latin = sum(ch.isascii() and ch.isalpha() for ch in text or '')
    arabic = sum('؀' <= ch <= 'ۿ' for ch in text or '')
    return latin > arabic and latin > 2


def translate_markup(arch):
    """Replace whole words in the text, never inside a tag.

    A tag carries class names and t-attributes that happen to be English
    words; replacing "Home" inside `t-att-href` would not translate the
    page, it would break the link.
    """
    parts = re.split(r'(<[^>]+>)', arch or '', flags=re.S)
    for index, part in enumerate(parts):
        if part.startswith('<'):
            continue
        for english in sorted(MARKUP, key=len, reverse=True):
            part = re.sub(r'(?<![A-Za-z])%s(?![A-Za-z])' % re.escape(english),
                          MARKUP[english], part)
        parts[index] = part
    return ''.join(parts)


def run(env):
    cards = 0
    if 'portal.entry' in env:
        for entry in env['portal.entry'].with_context(lang='ar_001').search([]):
            for field in ('name', 'description'):
                value = entry[field]
                if not value or not is_english(value):
                    continue
                arabic = ENTRIES.get(
                    entry.with_context(lang='en_US')[field] or '')
                if arabic:
                    entry.with_context(lang='ar_001')[field] = arabic
                    cards += 1

    views = 0
    for name in ('portal.user_dropdown', 'web.login_successful',
                 'portal.frontend_layout', 'portal.portal_breadcrumbs'):
        view = env.ref(name, raise_if_not_found=False)
        if not view:
            continue
        arch = view.with_context(lang='ar_001').arch_db or ''
        new = translate_markup(arch)
        if new != arch:
            view.with_context(lang='ar_001').arch_db = new
            views += 1

    print(f"{env.cr.dbname}: {cards} portal card field(s) and {views} "
          f"view(s) now read Arabic")
    # Ask the module, not the registry: a model named `website` can be in
    # the registry while the module that owns the pages is not installed,
    # and the first version of this reported a website on all three
    # companies that have none.
    installed = env['ir.module.module'].search_count(
        [('name', '=', 'website'), ('state', '=', 'installed')])
    if installed:
        print("  note: the website module is installed here - its pages "
              "are not covered by this script")
    env.cr.commit()


run(env)  # noqa: F821  - env is the shell's
