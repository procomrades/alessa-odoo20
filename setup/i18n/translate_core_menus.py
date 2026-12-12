"""Arabic for the menus Odoo itself leaves in English.

Measured on all three demo databases: of the menus still reading English,
only four were ours. The rest belong to Odoo's own modules - accountant,
sale, timesheet_grid, calendar, base - whose Arabic catalogue upstream
simply does not carry those labels. A Kuwaiti accountant opening
المحاسبة ‣ إعداد التقارير found "Balance Sheet", "Trial Balance",
"General Ledger" in English.

Core addons are never edited here, and a translation is not ours to ship
in a module for somebody else's records either. So this writes the Arabic
value of the menu record itself, in the ar_001 context: the English stays
exactly as it was, and an English user still reads English.

    odoo shell -d <database> < setup/i18n/translate_core_menus.py

Run it again after installing an app, for the menus it brings with it. It
is idempotent: a menu that already reads Arabic is left alone.
"""

MENUS = {
    "Apply Schedule Upgrades": "تطبيق الترقيات المجدولة",
    "Assistant Rules": "قواعد المساعد",
    "Assistant": "المساعد",
    "Audit Trail": "سجل التدقيق",
    "Automatic Rules": "القواعد التلقائية",
    "Balance Sheet": "قائمة المركز المالي",
    "Batch Transfers": "التحويلات المجمّعة",
    "Benefits": "المزايا",
    "Billable Time": "الوقت القابل للفوترة",
    "Bills To Receive": "فواتير منتظرة",
    "Calendars": "التقاويم",
    "Cash Flow Statement": "قائمة التدفقات النقدية",
    "Cashflow Analysis": "تحليل التدفق النقدي",
    "Categories": "الفئات",
    "Cities": "المدن",
    "Company Holidays": "عطلات الشركة",
    "Configuration": "التهيئة",
    "Contract Types": "أنواع العقود",
    "Cost Items": "بنود التكلفة",
    "Days Off": "أيام الراحة",
    "Depreciation Models": "نماذج الإهلاك",
    "Employee Targets": "مستهدفات الموظفين",
    "Employee Types": "أنواع الموظفين",
    "Executive Summary": "الملخص التنفيذي",
    "Expense Products": "بنود النفقات",
    "Forecast Margins": "الهوامش المتوقعة",
    "General Ledger": "دفتر الأستاذ العام",
    "In-App Purchase Accounts": "حسابات الشراء داخل التطبيق",
    "Insurance Risks": "مخاطر التأمين",
    "Inventory Valuation": "تقييم المخزون",
    "Invoice Reminders": "تذكيرات الفواتير",
    "Jobs": "الوظائف",
    "Ledgers": "الدفاتر",
    "Local Assistant Rules": "قواعد المساعد المحلية",
    "Logs": "السجلات",
    "Margins": "الهوامش",
    "Marketplaces": "منصات البيع",
    "OAuth Clients": "عملاء OAuth",
    "Online Payments": "المدفوعات الإلكترونية",
    "Other Inputs": "مدخلات أخرى",
    "Payments": "المدفوعات",
    "Payslip Adjustments": "تسويات قسيمة الراتب",
    "Planning by Equipment": "التخطيط حسب المعدة",
    "Planning by Workcenter": "التخطيط حسب مركز العمل",
    "Premium Pay": "الأجر الإضافي",
    "Profit and Loss": "الأرباح والخسائر",
    "Report Actions": "إجراءات التقارير",
    "Requests": "الطلبات",
    "Rounding Methods": "طرق التقريب",
    "Scopes": "النطاقات",
    "Sections": "الأقسام",
    "Services & Material": "الخدمات والمواد",
    "Settings": "الإعدادات",
    "Share links": "روابط المشاركة",
    "Stock by Location": "المخزون حسب الموقع",
    "System Notifications": "تنبيهات النظام",
    "Tax Report": "تقرير الضريبة",
    "Teams": "الفرق",
    "Templates": "القوالب",
    "Time Management": "إدارة الوقت",
    "Time Offs": "الإجازات",
    "Time Types": "أنواع الوقت",
    "Timesheets Assistant": "مساعد الجداول الزمنية",
    "Trial Balance": "ميزان المراجعة",
    "UTMs": "مصادر الحملات",
    "User Sessions": "جلسات المستخدمين",
    "User-defined Dashboard Filters": "مرشحات لوحات البيانات",
    "Valuation Adjustments": "تسويات التقييم",
    "Work Locations": "مواقع العمل",
    "Working Days": "أيام العمل",
    "Working Schedules": "جداول العمل",
}


def is_arabic(text):
    arabic = sum('؀' <= ch <= 'ۿ' for ch in text or '')
    latin = sum(ch.isascii() and ch.isalpha() for ch in text or '')
    return arabic > latin


def run(env):
    menus = env['ir.ui.menu'].with_context(lang='ar_001').search([])
    done, skipped, unknown = 0, 0, {}
    for menu in menus:
        if is_arabic(menu.name):
            continue
        data = env['ir.model.data'].search(
            [('model', '=', 'ir.ui.menu'), ('res_id', '=', menu.id)], limit=1)
        # Ours are translated in their own catalogue, where the term is
        # shared with every other place it appears. Everything else -
        # Odoo's own modules and the third-party Construction app - is
        # translated here, on the record. The Construction app needs it
        # even though our menus file already renames some of its menus:
        # a name written in a data file lands on the English value, and a
        # record that already carried an Arabic value keeps it, so the
        # old English text can go on showing to an Arabic reader.
        if data.module.startswith('pc_'):
            skipped += 1
            continue
        english = menu.with_context(lang='en_US').name
        arabic = MENUS.get(english)
        if not arabic:
            unknown.setdefault(english, 0)
            unknown[english] += 1
            continue
        menu.with_context(lang='ar_001').name = arabic
        done += 1

    env.cr.commit()
    print(f"{env.cr.dbname}: {done} core menu(s) now read Arabic, "
          f"{skipped} of ours left to their catalogue")
    if unknown:
        print("  no Arabic yet (add them to MENUS):")
        for english, count in sorted(unknown.items()):
            print(f"    {english}  ({count})")


run(env)  # noqa: F821  - env is the shell's
