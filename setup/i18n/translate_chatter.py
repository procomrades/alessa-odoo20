"""Arabic in the chatter: the log entries the system wrote in English.

A chatter entry is not interface text. It is a sentence the system wrote
once, in whatever language the writer was reading at the time, and then
stored. Every seed in this project runs through `odoo shell`, which runs
as OdooBot, and OdooBot read English - so a demo full of Arabic records
carried an English log: "Drawing Register Entry created", "In Progress →
Done (State)", "This new task has been created in the ... project."

Four things happen here, in this order, because each one makes the next
one possible.

**OdooBot is set to Arabic.** That is the actual fix: nothing new is
written in English again. The rest is clearing up what was written
before.

**Models and fields that have no Arabic name get one**, on the record
(`ir.model`, `ir.model.fields`), because a notice or a tracked change is
built from them. These are the third-party Construction app's models and
a handful of core fields Odoo's own Arabic catalogue leaves out: a
translation for somebody else's records is not ours to ship in a module,
so it is written here, as data, and the English stays untouched.

**The stored entries are rewritten**, and only where the shape is known:
a creation notice, a tracked field change, a sentence one of the apps
writes. Numbers, names, references and dates are never touched - a
tracked change still says the same old and new value, and a field label
is translated by looking the field up on the record's own model rather
than by guessing at the words.

**What is not recognised is left in English and counted**, so the gap
stays visible instead of looking finished.

This edits a log, which is worth saying out loud: on these three
demonstration databases it is the difference between a screen a Kuwaiti
contractor can read and one he cannot, and no figure changes. It would
not be run against a live company's history.

    odoo shell -d <database> < setup/i18n/translate_chatter.py
"""

import re

# Only business records. The technical models carry thousands of
# "Access created" notices nobody will ever open, and Discuss carries
# Odoo's own onboarding chat.
SKIP_MODELS = (
    'ir.', 'res.groups', 'res.users.settings', 'mail.', 'bus.',
    'gamification.', 'spreadsheet', 'base_import', 'iap.', 'ai.',
    'discuss.',
)

# Models with no Arabic name of their own: the Construction app's, and
# one core model. Keyed by model, because two of them share an English
# name and mean different things.
MODEL_NAMES = {
    'rate.analysis': "تحليل الأسعار",
    'rate.analysis.line': "سطر تحليل الأسعار",
    'job.order': "أمر العمل",
    'job.costing': "تكلفة أمر العمل",
    'job.type': "نوع العمل",
    'job.sub.category': "نوع العمل الفرعي",
    'tk.construction.project': "مشروع المقاولات",
    'tk.construction.site': "موقع المقاولات",
    'sub.project.budget': "ميزانية المشروع الفرعي",
    'boq.budget': "ميزانية جدول الكميات",
    'project.budget': "ميزانية المشروع",
    'account.depreciation.model': "نماذج إهلاك الأصول",
    'material.requisition': "طلب مواد",
    'material.requisition.line': "سطر طلب المواد",
}

# Field labels Odoo's Arabic catalogue leaves in English, and the
# Construction app's own. model/field -> Arabic.
FIELD_LABELS = {
    ('project.task', 'partner_id'): "العميل",
    ('project.task', 'parent_id'): "المهمة الأم",
    ('project.task', 'user_ids'): "المسند إليهم",
    ('project.task', 'qty_executed'): "المنفَّذ حتى تاريخه",
    ('project.task', 'state'): "الحالة",
    ('project.project', 'user_id'): "مدير المشروع",
    ('construction.contract', 'estimated_cost'): "التكلفة المقدّرة",
    ('construction.drawing', 'state'): "الحالة",
    ('sale.order', 'acceptance_date'): "تاريخ القبول",
    ('sale.order', 'internal_approver_id'): "اعتمدها داخلياً",
    ('purchase.order', 'is_acknowledged'): "مُستلَم",
    ('stock.picking', 'date_done'): "تاريخ التحويل",
    ('stock.picking', 'state'): "الحالة",
    ('res.partner', 'complete_name'): "الاسم الكامل",
    ('res.partner', 'commercial_company_name'): "اسم الشركة",
    ('res.partner', 'name'): "الاسم",
    # The Construction app's own, which it ships in English only.
    ('tk.construction.project', 'stage'): "المرحلة",
    ('tk.construction.project', 'code'): "الرمز",
    ('tk.construction.project', 'department_id'): "القسم",
    ('tk.construction.project', 'engineer_ids'): "المهندسون",
    ('tk.construction.project', 'warehouse_id'): "المستودع",
    ('tk.construction.project', 'schedule_start_date'): "تاريخ البدء المخطط",
    ('tk.construction.project', 'schedule_end_date'): "تاريخ الانتهاء المخطط",
    ('material.requisition', 'stage_id'): "المرحلة",
}

# Values inside a tracked change that are not names or numbers.
VALUES = {
    "Approved with Comments": "معتمدة مع ملاحظات",
    "Approved internally": "معتمدة داخلياً",
    "In Progress": "قيد التنفيذ",
    "Not Started": "لم تبدأ",
    "Reconciled": "مُسوّى",
    "Cancelled": "ملغاة",
    "Canceled": "ملغاة",
    "Submitted": "مرفوعة",
    "Approved": "معتمدة",
    "Rejected": "مرفوضة",
    "Posted": "مرحّلة",
    "Draft": "مسوّدة",
    "Done": "منتهي",
    "Paid": "مدفوعة",
    "Open": "مفتوح",
    "Closed": "مغلق",
    "None": "بلا",
    "Yes": "نعم",
    "No": "لا",
    # The Construction app's project stages and the requisition's.
    "Waiting Department Approval": "بانتظار اعتماد القسم",
    "Material Arrived": "وصلت المواد",
    "Procurement": "المشتريات",
    "Construction": "التنفيذ",
    "Handover": "التسليم",
    "Planning": "التخطيط",
}

# Damage from an earlier pass of this very script, which replaced a value
# inside a longer one: "Approved with Comments" became "معتمدة with
# Comments". Replacement is longest-first now; these repair what the
# earlier order broke.
REPAIRS = {
    "معتمدة with Comments": "معتمدة مع ملاحظات",
    "مسوّدة Invoice": "فاتورة مسوّدة",
}

ACCEPTANCE = {
    "Signed online": "موقَّع إلكترونياً",
    "Accepted in writing": "مقبول كتابةً",
    "Accepted verbally, recorded": "مقبول شفهياً ومثبّت",
}

# The sentences the apps write, with everything variable kept as it is.
SENTENCES = (
    (re.compile(r'^This new task has been created in the "(?P<name>.+)" '
                r'project\.$'),
     'أُنشئت هذه المهمة في مشروع "%(name)s".'),
    (re.compile(r'^This new task is not part of any project\.$'),
     'هذه المهمة ليست ضمن أي مشروع.'),
    (re.compile(r'^Delivery plan written from (?P<cycle>.+): '
                r'(?P<count>\d+) stages\.$'),
     'كُتبت خطة التنفيذ من %(cycle)s: %(count)s مراحل.'),
    (re.compile(r'^Project (?P<name>.+) opened for this job: a cycle plans '
                r'onto a project, and this order had none\.$'),
     'فُتح المشروع %(name)s لهذه الوظيفة: الدورة تخطّط على مشروع، وهذا الأمر '
     'لم يكن له مشروع.'),
    (re.compile(r'^Customer acceptance recorded: (?P<mode>[^,]+), '
                r'reference (?P<ref>.+)\.$'),
     None),                                      # mode needs translating
    (re.compile(r'^Request for quotation raised: (?P<ref>.+)$'),
     'رُفع طلب عرض سعر: %(ref)s'),
    (re.compile(r'^This vendor bill has been created from: (?P<ref>.+)$'),
     'أُنشئت فاتورة المورّد من: %(ref)s'),
    (re.compile(r'^This journal entry has been created from: (?P<ref>.+)$'),
     'أُنشئ هذا القيد من: %(ref)s'),
    (re.compile(r'^This transfer has been created from: (?P<ref>.+)$'),
     'أُنشئ هذا التحويل من: %(ref)s'),
    (re.compile(r'^Dear (?P<who>.+), You have been assigned to the '
                r'(?P<what>.+)\.$'),
     '%(who)s، أُسندت إليك: %(what)s.'),
    (re.compile(r'^Congratulations! May I recommend you to setup an '
                r'onboarding plan \?$'),
     'مبروك! أنصح بإعداد خطة تهيئة للموظف الجديد.'),
    (re.compile(r'^The received quantity has been updated\. (?P<rest>.+)$',
                re.S),
     'حُدّثت الكمية المستلمة. %(rest)s'),
    # Three of our own, stored with their HTML escaped, so they show the
    # tags as text. The detail after the first sentence is item codes and
    # figures, and is carried through untouched.
    (re.compile(r'^&lt;p&gt;Measured from the board: (?P<count>\d+) '
                r'item\(s\)\.&lt;/p&gt;(?P<rest>.*)$', re.S),
     'مقيسة من اللوح: %(count)s بنداً.%(rest)s'),
    (re.compile(r'^&lt;p&gt;Payment schedule set on the bill of quantities\. '
                r'Nothing was added or removed: each item now says which '
                r'stage it is paid on\.&lt;/p&gt;(?P<rest>.*)$', re.S),
     'ضُبط جدول الدفعات على جدول الكميات. ولم يُضف شيء ولم يُحذف: كل بند يقول '
     'الآن على أي مرحلة يُدفع.%(rest)s'),
    (re.compile(r'^&lt;p&gt;Project closed by (?P<who>.+?)\.&lt;/p&gt;'
                r'(?P<rest>.*)$', re.S),
     'أغلق %(who)s المشروع.%(rest)s'),
    # The rest of our own, and the apps', with every figure, code, name
    # and reason carried through as it stands.
    (re.compile(r'^&lt;p&gt;(?P<count>\d+) drawing\(s\) raised as drafts, '
                r'from what a job on (?P<cycle>.+?) is required to produce\. '
                r'Each one holds its stage\'s work until it comes back '
                r'approved\.&lt;/p&gt;$', re.S),
     'رُفع %(count)s مخطط كمسوّدات، من المطلوب إنتاجه في وظيفة على '
     '%(cycle)s. وكل واحد يحجز أعمال مرحلته حتى يعود معتمداً.'),
    (re.compile(r'^&lt;p&gt;Construction records written: project '
                r'(?P<project>.+?), sub project (?P<site>.+?), '
                r'(?P<phases>\d+) WBS phase\(s\) and work order\(s\)\.'
                r'&lt;/p&gt;$', re.S),
     'كُتبت سجلات تطبيق المقاولات: المشروع %(project)s، المشروع الفرعي '
     '%(site)s، و%(phases)s مرحلة وأمر عمل.'),
    (re.compile(r'^&lt;p&gt;(?P<loc>.+?) created for (?P<owner>.+?)\. '
                r'Receive the free-issued material into it with the Owner '
                r'set, and it stays out of the company\'s valuation\.'
                r'&lt;/p&gt;$', re.S),
     'أُنشئ %(loc)s لـ%(owner)s. استلم المواد المسلّمة مجاناً فيه مع تحديد '
     'المالك، فتبقى خارج تقييم الشركة.'),
    (re.compile(r'^(?P<head>.*?)&lt;p&gt;Original (?P<orig>\S+) \+ variations '
                r'(?P<var>\S+) = (?P<final>\S+)\. Certified (?P<cert>\S+), '
                r'cost (?P<cost>\S+), margin (?P<margin>\S+) '
                r'\((?P<pct>[^)]+)\)\.&lt;/p&gt;$', re.S),
     '%(head)sالأصلي %(orig)s + أوامر التغيير %(var)s = %(final)s. المشهود '
     '%(cert)s، التكلفة %(cost)s، الهامش %(margin)s (%(pct)s).'),
    (re.compile(r'^&lt;p&gt;(?P<kind>Final|Provisional) handover accepted on '
                r'(?P<date>\S+): (?P<ref>.+?)\.&lt;/p&gt;$', re.S),
     None),                                   # kind needs translating
    (re.compile(r'^&lt;p&gt;Chosen over (?P<count>\d+) alternative\(s\) by '
                r'(?P<who>.+?)\.&lt;/p&gt;&lt;p&gt;Reason: (?P<reason>.*?)'
                r'&lt;/p&gt;&lt;p&gt;This records the choice\. The order is '
                r'not confirmed by it\.&lt;/p&gt;$', re.S),
     'اختاره %(who)s على %(count)s عرضاً بديلاً. السبب: %(reason)s. وهذا '
     'يسجّل الاختيار، ولا يُؤكَّد الأمر به.'),
    (re.compile(r'^&lt;p&gt;Variation (?P<name>\S+) approved: '
                r'(?P<amount>\S+)\.&lt;/p&gt;&lt;p&gt;Contract value '
                r'(?P<before>\S+) (?:&amp;rarr;|→) (?P<after>\S+)\. Original '
                r'agreed value (?P<orig>\S+) is unchanged\.&lt;/p&gt;'
                r'&lt;p&gt;(?P<reason>.*?)&lt;/p&gt;$', re.S),
     'اعتُمد أمر التغيير %(name)s: %(amount)s. قيمة العقد %(before)s → '
     '%(after)s. والقيمة الأصلية المتفق عليها %(orig)s لم تتغيّر. '
     '%(reason)s'),
    (re.compile(r'^&lt;p&gt;&lt;b&gt;DEMO ASSUMPTION - not approved company '
                r'policy\.&lt;/b&gt; (?P<rest>.*)$', re.S),
     None),                                   # fixed demo note, below
    (re.compile(r'^Revision (?P<number>\d+) of (?P<ref>.+?)\.$'),
     'الإصدار %(number)s من %(ref)s.'),
    (re.compile(r'^Replaced by revision (?P<number>\d+), (?P<ref>.+?)\.$'),
     'استُبدل بالإصدار %(number)s، %(ref)s.'),
    (re.compile(r'^Re-inspection (?P<ref>.+?) raised for the same '
                r'quantity\.$'),
     'رُفعت إعادة الفحص %(ref)s للكمية نفسها.'),
    (re.compile(r'^Expected revenue has been updated based on the linked '
                r'Sales Orders\.(?P<rest>.*)$', re.S),
     'حُدّثت الإيرادات المتوقعة من أوامر البيع المرتبطة.%(rest)s'),
    (re.compile(r'^The backorder (?P<ref>.+?) has been created\.$'),
     'أُنشئ الطلب المتأخر %(ref)s.'),
    (re.compile(r'^The initial demand has been updated\. (?P<rest>.+)$',
                re.S),
     'حُدّث الطلب الأصلي. %(rest)s'),
    (re.compile(r'^&lt;ul&gt;&lt;li&gt;Approval request of '
                r'&lt;strong&gt;(?P<ref>.+?)&lt;/strong&gt; has been '
                r'approved On &lt;strong&gt;(?P<when>.+?)&lt;/strong&gt;'
                r'&lt;/li&gt;&lt;/ul&gt;$', re.S),
     'اعتُمد طلب %(ref)s في %(when)s'),
    (re.compile(r'^&lt;ul&gt;&lt;li&gt;Request for Department Approval of '
                r'&lt;strong&gt;(?P<ref>.+?)&lt;/strong&gt; On '
                r'&lt;strong&gt;(?P<when>.+?)&lt;/strong&gt;&lt;/li&gt;'
                r'&lt;/ul&gt;$', re.S),
     'طلب اعتماد القسم لـ%(ref)s في %(when)s'),
    (re.compile(r'^(?P<what>.+) created$'), None),           # model notice
    (re.compile(r'^(?P<what>.+) Created$'), None),
    (re.compile(r'^(?P<what>.+) تم إنشائها$'), None),
)

TRACKED = re.compile(r'<i>\((?P<label>[^)]+)\)</i>')


def strip(html):
    return ' '.join(re.sub(r'<[^>]+>', ' ', html or '')
                    .replace('&nbsp;', ' ').split())


def is_english(text):
    latin = sum(ch.isascii() and ch.isalpha() for ch in text)
    arabic = sum('؀' <= ch <= 'ۿ' for ch in text)
    return latin > arabic and latin > 3


def unescape(text):
    """Turn &lt;p&gt; back into a paragraph.

    Several of our own log entries were written with their HTML escaped,
    so the chatter showed the tags as text: "&lt;p&gt;Measured from the
    board...". Where one of those is rewritten, it is unescaped on the
    way out - the entry says the same thing and finally looks like a
    sentence instead of markup.
    """
    for entity, char in (('&lt;', '<'), ('&gt;', '>'), ('&quot;', '"'),
                         ('&#39;', "'"), ('&amp;', '&')):
        text = text.replace(entity, char)
    return text


def replace_longest_first(text, mapping):
    """Longest key first, so one value is never replaced inside another.

    The first version of this replaced "Approved" inside "Approved with
    Comments" and left "معتمدة with Comments" in the log of every drawing
    that came back with comments.
    """
    for english in sorted(mapping, key=len, reverse=True):
        text = re.sub(
            r'(?<![\w؀-ۿ])%s(?![\w؀-ۿ])'
            % re.escape(english), mapping[english].replace('\\', ''), text)
    return text


class Labels:
    """English label to Arabic, per model, from the model's own fields."""

    def __init__(self, env):
        self.env = env
        self.cache = {}

    def of(self, model):
        if model in self.cache:
            return self.cache[model]
        labels, values = {}, {}
        if model in self.env:
            record = self.env[model]
            english = record.with_context(lang='en_US').fields_get()
            arabic = record.with_context(lang='ar_001').fields_get()
            for name, info in english.items():
                if name not in arabic:
                    continue
                other = arabic[name]['string']
                if not is_english(other):
                    labels[info['string']] = other
                for key, text in (info.get('selection') or []):
                    match = dict(arabic[name].get('selection') or []).get(key)
                    if match and text != match:
                        values[text] = match
        self.cache[model] = labels, values
        return labels, values


def name_models(env):
    """Give the Construction app's models an Arabic name, on the record."""
    done = 0
    for model, arabic in MODEL_NAMES.items():
        record = env['ir.model'].search([('model', '=', model)], limit=1)
        if not record:
            continue
        if is_english(record.with_context(lang='ar_001').name or ''):
            record.with_context(lang='ar_001').name = arabic
            done += 1
    return done


def label_fields(env):
    """Same for the field labels a tracked change is built from."""
    done = 0
    for (model, name), arabic in FIELD_LABELS.items():
        field = env['ir.model.fields'].search(
            [('model', '=', model), ('name', '=', name)], limit=1)
        if not field:
            continue
        if is_english(field.with_context(lang='ar_001').field_description or ''):
            field.with_context(lang='ar_001').field_description = arabic
            done += 1
    return done


# Core access groups whose names Odoo's Arabic catalogue leaves out, and
# which show up in the "groups added" line on a user.
GROUPS = {
    "Show Full Accounting Features": "إظهار خصائص المحاسبة الكاملة",
    "Show Full Accounting Features - Readonly":
        "إظهار خصائص المحاسبة الكاملة - قراءة فقط",
    "Analytic Accounting": "المحاسبة التحليلية",
    "Tax display B2B": "عرض الضريبة بين الشركات",
    "Tax display B2C": "عرض الضريبة للمستهلك",
}


def name_groups(env):
    """Give those groups an Arabic name on the record, as for the menus."""
    done = 0
    for english, arabic in GROUPS.items():
        group = env['res.groups'].with_context(lang='en_US').search(
            [('name', '=', english)], limit=1)
        if not group:
            continue
        if is_english(group.with_context(lang='ar_001').name or ''):
            group.with_context(lang='ar_001').name = arabic
            done += 1
    return done


def group_names(env):
    """English group name to its Arabic name, for the group log lines."""
    names = {}
    for group in env['res.groups'].with_context(lang='en_US').search([]):
        arabic = group.with_context(lang='ar_001').name
        if arabic and not is_english(arabic):
            names[group.name] = arabic
    return names


def run(env):
    root = env.ref('base.user_root')
    if root.lang != 'ar_001':
        root.sudo().lang = 'ar_001'
        print("OdooBot now reads Arabic: nothing new is logged in English")

    subtypes = 0
    for subtype in env['mail.message.subtype'].search([]):
        english = subtype.with_context(lang='en_US').name or ''
        if not is_english(subtype.with_context(lang='ar_001').name or ''):
            continue
        arabic = SUBTYPES.get(english)
        if arabic:
            subtype.with_context(lang='ar_001').name = arabic
            subtypes += 1

    named, labelled = name_models(env), label_fields(env)
    grouped = name_groups(env)
    print(f"{named} model name(s), {labelled} field label(s), "
          f"{grouped} group name(s) and {subtypes} message type(s) now "
          f"read Arabic")

    labels = Labels(env)
    groups = group_names(env)
    models = env['ir.model']
    notices, changes, repaired, left = 0, 0, 0, {}

    for message in env['mail.message'].search([]):
        model = message.model
        if not model or model.startswith(SKIP_MODELS):
            continue
        # A message body is Markup, and Markup.replace escapes both of
        # its arguments: the first version of this matched nothing and
        # would have written &lt;i&gt; into the log if it had. Plain str
        # from here down.
        body = str(message.body or '')
        text = strip(body)
        if not text:
            continue

        # An entry whose markup was stored escaped shows its tags as
        # text, whatever language it is in. Unescape it where the escaped
        # part is plainly our own markup.
        if any(tag in body for tag in ('&lt;p&gt;', '&lt;br/&gt;',
                                       '&lt;ul&gt;', '&lt;strong&gt;',
                                       '&lt;b&gt;')):
            mended = unescape(body)
            message.sudo().body = mended
            body, text, repaired = mended, strip(mended), repaired + 1
            if not is_english(text):
                continue

        mended = replace_longest_first(body, REPAIRS)
        if mended != body:
            message.sudo().body = mended
            body, text, repaired = mended, strip(mended), repaired + 1
            if not is_english(text):
                continue

        if not is_english(text):
            continue

        field_labels, field_values = labels.of(model)

        # A tracked change: translate the label and any selection value,
        # and leave every name, number and date exactly as it stands.
        if TRACKED.search(body):
            new = body
            for found in TRACKED.finditer(body):
                english = found.group('label')
                arabic = field_labels.get(english)
                if arabic:
                    new = new.replace(f"<i>({english})</i>",
                                      f"<i>({arabic})</i>")
            new = replace_longest_first(new, dict(field_values, **VALUES))
            if new != body:
                message.sudo().body = new
                changes += 1
            else:
                left[text[:70]] = left.get(text[:70], 0) + 1
            continue

        # The group lines carry our own group names, which do have Arabic.
        if 'المجموعات:' in text or 'groups:' in text:
            new = replace_longest_first(body, groups)
            new = replace_longest_first(
                new, {"Added groups: ": "أُضيفت المجموعات: ",
                      "Removed groups: ": "أُزيلت المجموعات: "})
            if new != body:
                message.sudo().body = new
                notices += 1
            else:
                left[text[:70]] = left.get(text[:70], 0) + 1
            continue

        for pattern, template in SENTENCES:
            found = pattern.match(text)
            if not found:
                continue
            parts = found.groupdict()
            if 'kind' in parts:                      # handover accepted
                kind = ("التسليم النهائي" if parts['kind'] == 'Final'
                        else "التسليم الأولي")
                message.sudo().body = (
                    "<p>%s مقبول في %s: %s.</p>"
                    % (kind, parts['date'], parts['ref']))
            elif text.startswith('&lt;p&gt;&lt;b&gt;DEMO ASSUMPTION'):
                message.sudo().body = (
                    "<p><b>افتراض عرض - ليست سياسة معتمدة للشركة.</b> "
                    "محتبس ١٠٪، ودفعة مقدمة ١٠٪ تُسترد بنسبة ١٠٪، وفترة ضمان "
                    "١٢ شهراً. والقيم الحقيقية تأتي من كل عقد.</p>")
            elif 'mode' in parts:                    # customer acceptance
                mode = ACCEPTANCE.get(parts['mode'], parts['mode'])
                message.sudo().body = (
                    "<p>سُجّل قبول العميل: %s، المرجع %s.</p>"
                    % (mode, parts['ref']))
            elif template is None:
                description = models._get(model).with_context(
                    lang='ar_001').name
                if is_english(description or ''):
                    left[text[:70]] = left.get(text[:70], 0) + 1
                    break
                message.sudo().body = f"<p>أُنشئ: {description}</p>"
            else:
                message.sudo().body = unescape(
                    "<p>%s</p>" % (template % parts))
            notices += 1
            break
        else:
            left[text[:70]] = left.get(text[:70], 0) + 1

    print(f"{notices} notice(s), {changes} tracked change(s) rewritten, "
          f"{repaired} repaired")
    if left:
        print(f"  left in English ({sum(left.values())} message(s), shape "
              f"not recognised):")
        for text, count in sorted(left.items(), key=lambda x: -x[1])[:10]:
            print(f"    {count:4}  {text}")
    env.cr.commit()


SUBTYPES = {
    "Discussions": "المحادثات",
    "Messages": "الرسائل",
    "Note": "ملاحظة",
    "Activities": "الأنشطة",
    "Task Created": "أُنشئت المهمة",
    "Stage Changed": "تغيّرت المرحلة",
    "Task Rating": "تقييم المهمة",
    "Update Created": "أُنشئ تحديث",
    "Milestone Reached": "بلوغ مرحلة",
    "Request Created": "أُنشئ طلب",
    "Status Changed": "تغيّرت الحالة",
    "Equipment Assigned": "إسناد معدة",
    "Maintenance Request Created": "أُنشئ طلب صيانة",
    "Validated": "مُصادق عليها",
    "Paid": "مدفوعة",
    "Invoice Created": "أُنشئت فاتورة",
    "Invitation Status": "حالة الدعوة",
    "Event Updates": "تحديثات الحدث",
    "Important Notification": "تنبيه مهم",
    "Changed Driver": "تغيّر السائق",
    "To Renew": "للتجديد",
    "Expired": "منتهية",
    "Contract to Renew": "عقد للتجديد",
    "Order Confirmed": "تأكيد الأمر",
    "Quotation Sent": "إرسال عرض السعر",
    "New Opportunity": "فرصة جديدة",
    "Opportunity Won": "فرصة مكسوبة",
    "Opportunity Lost": "فرصة خسرت",
}

run(env)  # noqa: F821  - env is the shell's
