"""The last English on screen: record names, not labels.

A catalogue translates what we wrote. It cannot touch what Odoo created
when the database was made - the warehouse's locations and operation
types, the journals, the sequences, the analytic plan - because those
are records, and their names are data. They are what is left reading
English on an otherwise Arabic system: a transfer called "Receipts" out
of a location called "Stock".

Two kinds of name, handled differently and on purpose:

* a **translatable** name (operation types, journals, products, units,
  projects, the analytic plan) gets its Arabic written in the ar_001
  value, and the English stays exactly as it was;
* a **plain** name (locations, sequences, partners) is renamed, because
  there is nowhere else to put the Arabic. Nothing in this project
  searches those by name - checked before writing this - and the code
  that matters, a sequence's `code` or a location's `usage`, is not
  touched.

Anything with no Arabic here is left in English and listed at the end,
so what remains stays visible rather than looking finished.

    odoo shell -d <database> < setup/i18n/translate_data.py
"""

NAMES = {
    # the warehouse, as a storekeeper reads it
    "Stock": "المخزون",
    "Input": "الاستلام",
    "Output": "التسليم",
    "Packing Zone": "منطقة التغليف",
    "Quality Control": "ضبط الجودة",
    "Production": "الإنتاج",
    "Customers": "العملاء",
    "Vendors": "الموردون",
    "Inventory adjustment": "تسوية المخزون",
    "Inter-company transit": "ترانزيت بين الشركات",
    "Inter-warehouse transit": "ترانزيت بين المستودعات",
    "Scrap": "الإتلاف",
    "Partner Locations": "مواقع الشركاء",
    "Virtual Locations": "مواقع افتراضية",
    "Physical Locations": "مواقع فعلية",
    "Transit Locations": "مواقع الترانزيت",
    "Pre-Production": "ما قبل الإنتاج",
    "Post-Production": "ما بعد الإنتاج",

    # what a transfer is called
    "Receipts": "أوامر الاستلام",
    "Delivery Orders": "أوامر التسليم",
    "Internal Transfers": "التحويلات الداخلية",
    "Pick": "التجهيز",
    "Pack": "التغليف",
    "Cross Dock": "العبور",
    "Storage": "التخزين",
    "Returns": "المرتجعات",
    "Dropship": "الشحن المباشر",
    "PoS Orders": "طلبات نقاط البيع",
    "Manufacturing": "التصنيع",
    "Pick Components": "تجهيز المكوّنات",
    "Store Finished Product": "تخزين المنتج الجاهز",

    # money
    "Main Cash Box": "الصندوق الرئيسي",
    "Petty Cash Custody": "عهدة النثرية",
    "Bank - Projects Account": "بنك - حساب المشاريع",
    "Cash": "النقد",
    "Bank": "البنك",
    "Miscellaneous Operations": "عمليات متنوعة",
    "Customer Invoices": "فواتير العملاء",
    "Vendor Bills": "فواتير الموردين",
    "Exchange Difference": "فروق العملة",
    "Project Plan": "خطة المشاريع",

    # odds and ends
    "Internal": "داخلي",
    # What a project calls its work: the portal prints this field next to
    # the count, so "37 Tasks" stayed English on an Arabic page.
    "Tasks": "المهام",
    "KWH": "كيلوواط·ساعة",
    "Insurance": "تأمين",
    "Contracted rate for the item": "بند متعاقد عليه",
    "Administrator": "مدير النظام",
    "OdooBot": "النظام",
    "Auditor": "المدقق",
    "Audit Reviewer": "مراجع التدقيق",
}

# A sequence Odoo names after the warehouse it belongs to:
# "<warehouse> Sequence picking". The job's own name is Arabic already,
# so only the tail is translated and the name is left otherwise alone.
SEQUENCE_TAILS = {
    "Sequence picking": "تسلسل التجهيز",
    "Sequence packing": "تسلسل التغليف",
    "Sequence internal": "تسلسل التحويل الداخلي",
    "Sequence in": "تسلسل الاستلام",
    "Sequence out": "تسلسل التسليم",
    "Sequence cross dock": "تسلسل العبور",
    "Sequence quality control": "تسلسل ضبط الجودة",
    "Sequence storage": "تسلسل التخزين",
    "Sequence return": "تسلسل المرتجعات",
    "Sequence scrap": "تسلسل الإتلاف",
    "Sequence production": "تسلسل الإنتاج",
    "Sequence picking before manufacturing": "تسلسل التجهيز قبل التصنيع",
    "Sequence stock after manufacturing": "تسلسل التخزين بعد التصنيع",
}

SEQUENCES = {
    "Batch Transfer": "تحويل مجمّع",
    "Blanket Order": "أمر إطاري",
    "Change Order": "أمر تغيير",
    "Construction Contract": "عقد مقاولة",
    "Customer Advance": "دفعة مقدمة من العميل",
    "Drawing Transmittal": "محضر تسليم مخططات",
    "Equipment Subcontract": "عقد باطن آليات",
    "Group Payments Number Sequence": "تسلسل أرقام الدفعات المجمّعة",
    "Handover": "تسليم",
    "Interim Payment Certificate": "شهادة دفع مرحلية",
    "Internal Transfer": "تحويل داخلي",
    "Job Costing": "تكلفة أمر عمل",
    "Job Order": "أمر عمل",
    "Labour Subcontract": "عقد باطن عمالة",
    "Lead Mining Request": "طلب استخراج عملاء",
    "Material Request": "طلب مواد",
    "Material Requisition": "طلب مواد",
    "Material Sequence": "تسلسل المواد",
    "Overhead Allocation": "توزيع المصاريف غير المباشرة",
    "Overhead Subcontract": "عقد باطن مصاريف",
    "Packages": "الطرود",
    "Payment": "دفعة",
    "Petty Cash Top-up": "تعزيز النثرية",
    "Petty Cash Voucher": "سند نثرية",
    "Picking INT": "تجهيز داخلي",
    "Project Budget Version": "إصدار ميزانية المشروع",
    "Project Closure": "إغلاق المشروع",
    "Purchase Order": "أمر شراء",
    "Purchase Template": "قالب شراء",
    "Retention Release": "فك احتباس",
    "Revenue Recognition": "الاعتراف بالإيراد",
    "Sales Order": "أمر بيع",
    "Scrap Order Sequence": "تسلسل أوامر الإتلاف",
    "Serial Numbers": "الأرقام التسلسلية",
    "Stock orderpoint": "نقطة إعادة الطلب",
    "Subcontract": "عقد باطن",
    "Subcontractor Advance": "دفعة مقدمة لمقاول الباطن",
    "Subcontractor Payment Certificate": "شهادة دفع لمقاول الباطن",
    "Subcontractor Retention Release": "فك احتباس مقاول الباطن",
    "Work Inspection": "فحص أعمال",
    "EPC Fake Serial": "رقم تسلسلي تجريبي",
    "Quality Alert": "تنبيه جودة",
    "Quality Check": "فحص جودة",
    "Quality Point": "نقطة فحص",
    "Unbuild": "تفكيك",
}

# Names the system builds from one of ours: only the English part moves.
PREFIXES = {
    "Client material - ": "مواد المالك - ",
}

# Records whose names belong to the person using the system, not to us.
LEAVE_ALONE = ("Loai test", "yasser test", "test manager", "Odoo AI",
               "Public user", "Portal User Template", "Default User Template")


def is_english(text):
    latin = sum(ch.isascii() and ch.isalpha() for ch in text or '')
    arabic = sum('؀' <= ch <= 'ۿ' for ch in text or '')
    return latin > arabic and latin > 2


def arabic_for(name):
    if name in LEAVE_ALONE:
        return None
    if name in NAMES:
        return NAMES[name]
    if name in SEQUENCES:
        return SEQUENCES[name]
    for english, arabic in PREFIXES.items():
        if name.startswith(english):
            return arabic + name[len(english):]
    for tail in sorted(SEQUENCE_TAILS, key=len, reverse=True):
        arabic = SEQUENCE_TAILS[tail]
        if name.endswith(' ' + tail):
            return name[:-len(tail)] + arabic
    return None


TARGETS = [
    ('stock.location', 'name'), ('stock.picking.type', 'name'),
    ('project.project', 'label_tasks'),
    ('account.journal', 'name'), ('product.template', 'name'),
    ('uom.uom', 'name'), ('project.project', 'name'),
    ('account.analytic.plan', 'name'), ('account.analytic.account', 'name'),
    ('ir.sequence', 'name'), ('res.partner', 'name'),
    ('crm.stage', 'name'), ('crm.team', 'name'), ('hr.department', 'name'),
    ('maintenance.team', 'name'), ('product.category', 'name'),
    ('account.payment.term', 'name'), ('stock.warehouse', 'name'),
]


def default_language(env):
    """Make Arabic the language the front end falls back to.

    The customer portal came out in English with the client logged in and
    the company Arabic, and /ar/my/home came out in Arabic - so nothing
    was missing, something was choosing. http_routing picks the request's
    language from the URL, then a cookie, then the context, and finally
    `_get_default_lang()`, which reads the default language for new
    partners and, finding none set, takes whichever language happens to
    be first.

    Setting that default is the setting Odoo intends for this - Settings
    ‣ Translations ‣ default language - and it decides the portal, the
    sign-up pages and every other frontend route at once.
    """
    current = env['ir.default'].sudo()._get('res.partner', 'lang')
    if current == 'ar_001':
        return False
    env['ir.default'].sudo().set('res.partner', 'lang', 'ar_001')
    return True


def run(env):
    if default_language(env):
        print("  Arabic is now the default language of the front end")
    translated, renamed, left = 0, 0, {}
    for model, field in TARGETS:
        if model not in env:
            continue
        Model = env[model].with_context(active_test=False)
        is_translatable = Model._fields[field].translate
        for record in Model.with_context(lang='ar_001').search([]):
            current = record[field] or ''
            if not is_english(current):
                continue
            english = (record.with_context(lang='en_US')[field]
                       if is_translatable else current)
            arabic = arabic_for(english)
            if not arabic:
                left.setdefault(f"{model}: {english}", 0)
                left[f"{model}: {english}"] += 1
                continue
            if is_translatable:
                record.with_context(lang='ar_001')[field] = arabic
                translated += 1
            else:
                record[field] = arabic
                renamed += 1

    print(f"{env.cr.dbname}: {translated} name(s) translated, "
          f"{renamed} renamed")
    if left:
        print(f"  still English ({len(left)}):")
        for name in sorted(left)[:14]:
            print(f"    {name}")
    env.cr.commit()


run(env)  # noqa: F821  - env is the shell's
