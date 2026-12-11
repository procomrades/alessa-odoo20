"""Write each module's Arabic catalogue from the terms we have agreed.

The system spoke English over Arabic data: a Kuwaiti contractor opened the
Construction app and read "1 · Tendering", "What is waiting", "Submit",
"Retention Amount" above his own site's words. Not one of our modules
carried a translation file, so every label we had ever written stayed in
the language it was written in.

This builds `<module>/i18n/ar_001.po` from the exported template and one
shared dictionary, so a term that appears in six modules is translated
once and reads the same in all six. A string with no entry yet is left
out of the catalogue rather than guessed at, which keeps the English
showing and keeps the gap visible: the coverage line below is the list of
what is still to do.

    python3 setup/i18n/build_ar.py            # write the catalogues
    python3 setup/i18n/build_ar.py --missing   # list what has no Arabic yet

Re-export the templates first if the code has changed:

    odoo i18n export -c <conf> -d <db> <module> ...
"""

import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

from ar_descriptions import DESCRIPTIONS  # noqa: E402
from ar_terms import TERMS  # noqa: E402

HEADER = '''# Arabic (ar_001) for %(module)s.
# Built by setup/i18n/build_ar.py from ar_terms.py and ar_descriptions.py -
# edit those, not this file.
msgid ""
msgstr ""
"Project-Id-Version: Odoo Server 20.0\\n"
"Report-Msgid-Bugs-To: \\n"
"Last-Translator: \\n"
"Language-Team: \\n"
"Language: ar_001\\n"
"MIME-Version: 1.0\\n"
"Content-Type: text/plain; charset=UTF-8\\n"
"Content-Transfer-Encoding: 8bit\\n"
"Plural-Forms: nplurals=6; plural=n==0 ? 0 : n==1 ? 1 : n==2 ? 2 : n%%100>=3 "
"&& n%%100<=10 ? 3 : n%%100>=11 ? 4 : 5;\\n"

'''


def parse(path):
    """The msgids of one template, in file order, comments kept with them."""
    entries, comments, parts, mode = [], [], [], None
    for raw in open(path, encoding='utf-8'):
        line = raw.rstrip('\n')
        if line.startswith('#'):
            if mode is None:
                comments.append(line)
            continue
        if line.startswith('msgid '):
            mode, parts = 'id', [line[6:].strip()]
        elif line.startswith('msgstr'):
            if mode == 'id':
                text = ''.join(json.loads(p) for p in parts if p.startswith('"'))
                if text:
                    entries.append((comments, text))
            comments, mode = [], None
        elif line.startswith('"') and mode == 'id':
            parts.append(line.strip())
        elif not line.strip():
            if mode is None:
                comments = []
            mode = None
    return entries


# %s, %d, %(name)s - the Latin a placeholder's name must be written in
PLACEHOLDER = re.compile(r'%(?:\([^)]*\))?[-#0-9. +]*[a-zA-Z]')
# <span class="o_stat_text">...</span> - markup is not language either, and
# a class name carries more Latin letters than a short Arabic label carries
# Arabic ones
MARKUP = re.compile(r'<[^>]+>')


def is_arabic(text):
    """A source string already written in Arabic needs no translation.

    Some of what we wrote is Arabic in the source: the villa templates'
    items, the stage names, a report heading. Odoo still exports them as
    msgids, and they would sit in the untranslated list forever looking
    like work left undone.

    Trade items keep a term of art in brackets - "صب خرسانة النظافة
    (Blinding Concrete)", "(Raft Foundation)" - and that is how a Kuwaiti
    site writes it, so a few Latin letters do not make a string English.
    What counts is which script carries the sentence.

    Format placeholders are struck out before counting. A placeholder's name
    is written in Latin because Python requires it, and it says nothing
    about the language of the sentence around it: "حُمِّل %(count)s بنداً من
    %(estimate)s بمخصّص %(total)s." is Arabic throughout, yet its three
    placeholders carry 21 Latin letters against the sentence's 19 Arabic
    ones, so it was counted as English and sat in the untranslated list.
    HTML tags are struck out for the same reason: an Arabic label inside a
    <span class="o_stat_text"> is outvoted by its own class name.
    """
    text = MARKUP.sub('', PLACEHOLDER.sub('', text))
    arabic = sum('؀' <= ch <= 'ۿ' for ch in text)
    latin = sum(('a' <= ch <= 'z') or ('A' <= ch <= 'Z') for ch in text)
    if not arabic and not latin:
        # Nothing but placeholders and punctuation: "%(name)s:\n\n%(blockers)s"
        # is the same string in every language, so it is not work left undone.
        return True
    return arabic > latin


DESCRIPTION = re.compile(r'ir\.module\.module,description:base\.module_(\w+)')


def arabic_for(msgid, comments=()):
    """The Arabic for one msgid, or None if we have not written it yet.

    A module's long description is matched by module name rather than by
    its English text. Those descriptions are the notes we keep on why a
    module exists; they are rewritten often, and keying their Arabic to
    the English would silently drop the translation every time a sentence
    in the English changed. The Arabic in ar_descriptions.py is about the
    module, not about that particular English wording.
    """
    for comment in comments:
        found = DESCRIPTION.search(comment)
        if found and DESCRIPTIONS.get(found.group(1)):
            return DESCRIPTIONS[found.group(1)]
    return TERMS.get(msgid) or (msgid if is_arabic(msgid) else None)


def quote(text):
    """A po string, broken on newlines the way Odoo's own exports are."""
    if '\n' not in text:
        return json.dumps(text, ensure_ascii=False)
    pieces = text.split('\n')
    out = ['""']
    for index, piece in enumerate(pieces):
        tail = '' if index == len(pieces) - 1 else '\\n'
        out.append(json.dumps(piece, ensure_ascii=False)[:-1] + tail + '"')
    return '\n'.join(out)


def main():
    only_missing = '--missing' in sys.argv
    missing, written, covered, total = set(), 0, 0, 0
    for template in sorted(glob.glob(os.path.join(ROOT, '*', 'i18n', '*.pot'))):
        module = template.split(os.sep)[-3]
        entries = parse(template)
        done = [(c, m) for c, m in entries if arabic_for(m, c)]
        total += len(entries)
        covered += len(done)
        missing.update(m for c, m in entries if not arabic_for(m, c))
        if only_missing:
            continue
        target = os.path.join(os.path.dirname(template), 'ar_001.po')
        if not done:
            if os.path.exists(target):
                os.remove(target)
            continue
        with open(target, 'w', encoding='utf-8') as handle:
            handle.write(HEADER % {'module': module})
            for comments, msgid in done:
                for comment in comments:
                    handle.write(comment + '\n')
                handle.write('msgid %s\n' % quote(msgid))
                handle.write('msgstr %s\n\n'
                             % quote(arabic_for(msgid, comments)))
        written += 1
        print(f"  {module}: {len(done)}/{len(entries)}")

    if only_missing:
        for text in sorted(missing):
            print(text.replace('\n', '\\n'))
    print(f"\n{covered}/{total} strings translated, {len(missing)} still "
          f"English, {written} catalogue(s) written")


if __name__ == '__main__':
    main()
