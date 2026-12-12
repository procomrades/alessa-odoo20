"""Arabic for tk_construction_management, which ships none.

The vendor module is licensed, gitignored and never edited — so this does
what translate_core_menus.py does for Odoo's own menus: it writes the
Arabic value onto the records themselves, in the ar_001 context. The
English stays exactly as it was and an English user still reads English.
No vendor file is touched.

    odoo shell -c conf/odoo-dev.conf -d <database> \
        < setup/i18n/translate_vendor_module.py

Idempotent. Run it again after a vendor upgrade: an upgrade reloads the
module's own data and takes these values with it, so this is the step that
puts them back.

Scope: fields and selection values the vendor module OWNS, read from
ir_model_data. Scoping by the MODEL instead reported 920 strings to write,
because the vendor inherits res.users, hr.employee, project.project and
res.config.settings and every field any other module put on those came
along — 400-odd IANA timezone names, Italian e-invoicing labels, EDI
protocol names. Translating an IANA timezone would have been wrong, not
merely wasteful.

Two sources are preferred over anything written here, in order, so a term
already on screen somewhere reads the same in the vendor's forms:
Odoo's own ar_001, then setup/i18n/ar_terms.py. Only what neither covers
is in VENDOR_AR below — 224 construction labels.
"""
import os
import sys

# __file__ does not exist in a script piped into `odoo shell`, and an
# absolute path here would break the next time the tree moves - which it
# just did. The repo root is an addons-path entry, and setup/ is its
# sibling of the modules, so the addons path is where to look.
from odoo.tools import config                                 # noqa: E402
from odoo.tools.translate import xml_translate                # noqa: E402

# v20 hands this back as a list; older versions as a comma-separated string.
_paths = config['addons_path']
if isinstance(_paths, str):
    _paths = _paths.split(',')

for _entry in _paths:
    _candidate = os.path.join(str(_entry).strip(), 'setup', 'i18n')
    if os.path.exists(os.path.join(_candidate, 'ar_terms.py')):
        sys.path.insert(0, _candidate)
        break
else:
    raise SystemExit("ar_terms.py not found on any addons path entry")

from ar_terms import TERMS                                    # noqa: E402

OWNED = [('ir.model.fields', 'tk_construction_management')]


def has_latin(text):
    return any('a' <= c <= 'z' or 'A' <= c <= 'Z' for c in text or '')


# The vendor misspells some of its own labels — "Jon Cost" for job cost,
# "Forcast" for forecast, "Stockholder" where it means stakeholder. The
# Arabic says what the field means; an English typo is not a reason to
# write a wrong word in Arabic. Whitespace is sloppy too ("Subcontract  "
# with two trailing spaces), so lookups below are stripped.
VENDOR_AR = {
    "Actual Equipment Cost": "تكلفة المعدات الفعلية",
    "Actual Labour Cost": "تكلفة العمالة الفعلية",
    "Actual Material Cost": "تكلفة المواد الفعلية",
    "Actual Overhead Cost": "التكلفة غير المباشرة الفعلية",
    "Add. Qty": "كمية إضافية",
    "Allow Resubmit": "السماح بإعادة التقديم",
    "Area": "المساحة",
    "BOQ Qty": "كمية جدول الكميات",
    "Back Order": "طلب مؤجَّل",
    "Back Order Qty.": "كمية الطلب المؤجَّل",
    "Bill": "الفاتورة",
    "Boq": "جدول الكميات",
    "Budget Count": "عدد الموازنات",
    "Budget Line Count": "عدد سطور الموازنة",
    "Budget Qty.": "الكمية المُوازَنة",
    "Budget Utilization": "استهلاك الموازنة",
    "Budget Utilization(%)": "استهلاك الموازنة %",
    "Code": "الرمز",
    "Complete Billing": "إتمام الفوترة",
    "Completed Billing": "الفوترة المكتملة",
    "Construction": "الإنشاءات",
    "Construction Project": "مشروع إنشاءات",
    "Consume Location": "موقع الصرف",
    "Consume Order": "أمر صرف",
    "Consume Order Ref.": "مرجع أمر الصرف",
    "Contractor": "المقاول",
    "Cost / Hour": "التكلفة للساعة",
    "Cost / Unit": "تكلفة الوحدة",
    "Cost Equipment": "تكلفة المعدات",
    "Cost Labour": "تكلفة العمالة",
    "Cost Material": "تكلفة المواد",
    "Cost Overhead": "التكلفة غير المباشرة",
    "Create new warehouse": "إنشاء مستودع جديد",
    "Created By": "أنشأه",
    "Delivery Count": "عدد التسليمات",
    "Delivery Order Check": "فحص أمر التسليم",
    "Delivery Ready": "جاهز للتسليم",
    "Delivery Warehouse": "مستودع التسليم",
    "Department": "القسم",
    "Department Approval": "اعتماد القسم",
    "Department Manager": "مدير القسم",
    "Department Users": "مستخدمو القسم",
    "Depreciation Cost": "تكلفة الإهلاك",
    "Do": "تنفيذ",
    "Document Count": "عدد المستندات",
    "Document Permit": "تصريح المستند",
    "Driver Name": "اسم السائق",
    "Equip Subcontract": "معدات من الباطن",
    "Equipment Contract": "عقد معدات",
    "Equipment Contract Count": "عدد عقود المعدات",
    "Equipment Cost": "تكلفة المعدات",
    "Equipment Order": "أمر معدات",
    "Equipment Spent": "المنصرف على المعدات",
    "Estimation Cost": "التكلفة التقديرية",
    "Forcast Check": "فحص التوقّع",
    "Forcast Hours": "الساعات المتوقّعة",
    "Forcast Qty.": "الكمية المتوقّعة",
    "Forecast Qty.": "الكمية المتوقّعة",
    "Forward Transfer": "تحويل إلى الأمام",
    "From Material Requisition": "من طلب المواد",
    "From Purchase": "من الشراء",
    "From Template": "من القالب",
    "HR Department": "قسم الموارد البشرية",
    "Images": "الصور",
    "Import From": "استيراد من",
    "Inspection Task": "مهمة فحص",
    "Inspection Task Count": "عدد مهام الفحص",
    "Insurance": "التأمين",
    "Insurance No": "رقم التأمين",
    "Internal Transfer Line": "سطر تحويل داخلي",
    "Internal Transfer Ref.": "مرجع التحويل الداخلي",
    "Investment/Interest Cost": "تكلفة الاستثمار والفوائد",
    "Is Any Back Order": "يوجد طلب مؤجَّل",
    "Is Back Order": "طلب مؤجَّل",
    "Is Bill Created": "أُنشئت الفاتورة",
    "Is Created": "أُنشئ",
    "Is Equipment": "معدات",
    "Is Expense": "مصروف",
    "Is Forward Transfer": "تحويل إلى الأمام",
    "Is Labour": "عمالة",
    "Is Material": "مواد",
    "Is Material Requisition": "طلب مواد",
    "Is Order Created": "أُنشئ الأمر",
    "Is Overhead": "تكلفة غير مباشرة",
    "Is Po Create": "أُنشئ أمر الشراء",
    "Is use of (LENGTH x WIDTH x HEIGHT ) ?":
        "يُحسب بالطول × العرض × الارتفاع؟",
    "Issue Date": "تاريخ الإصدار",
    "JO PO Count": "عدد أوامر الشراء لأمر العمل",
    "Job Cost Sheet": "كشف تكاليف العمل",
    "Job Costing": "تكاليف العمل",
    "Jon Cost": "تكلفة العمل",
    "Jon Order": "أمر العمل",
    "Labour": "العمالة",
    "Labour Contract": "عقد عمالة",
    "Labour Contract Count": "عدد عقود العمالة",
    "Labour Cost": "تكلفة العمالة",
    "Labour Order": "أمر عمالة",
    "Labour Spent": "المنصرف على العمالة",
    "Labour Subcontract": "عمالة من الباطن",
    "Last Purchase Price": "آخر سعر شراء",
    "Latitude": "دائرة العرض",
    "Length(m)": "الطول (م)",
    "Line Added": "أُضيف السطر",
    "Longitude": "خط الطول",
    "MRQ Count": "عدد طلبات المواد",
    "MRQ Order": "أمر طلب المواد",
    "MRQ PO Count": "عدد أوامر الشراء لطلب المواد",
    "Material Arrived": "وصلت المواد",
    "Material Consume": "صرف المواد",
    "Material Consume Count": "عدد عمليات صرف المواد",
    "Material Consume Ref.": "مرجع صرف المواد",
    "Material Line": "سطر مواد",
    "Material Order": "أمر مواد",
    "Material Purchase": "شراء المواد",
    "Material Req": "طلب مواد",
    "Material Req Line": "سطر طلب المواد",
    "Material Requisition": "طلب المواد",
    "Material Requisition Ref.": "مرجع طلب المواد",
    "Material Spent": "المنصرف على المواد",
    "Material Transfer": "تحويل المواد",
    "Mobile": "الجوال",
    "Overhead Contract": "عقد تكاليف غير مباشرة",
    "Overhead Contract Count": "عدد عقود التكاليف غير المباشرة",
    "Overhead Cost": "التكلفة غير المباشرة",
    "Overhead Order": "أمر تكاليف غير مباشرة",
    "Overhead Spent": "المنصرف على التكاليف غير المباشرة",
    "Overhead Subcontract": "تكاليف غير مباشرة من الباطن",
    "Partial Complete": "مكتمل جزئياً",
    "Payment State": "حالة الدفع",
    "Per BOQ RA. Qty.": "الكمية بتحليل أسعار جدول الكميات",
    "Phase Forcast Qty": "الكمية المتوقّعة للمرحلة",
    "Phase Prefix": "بادئة المرحلة",
    "Phase(WBS)": "المرحلة (هيكل تجزئة العمل)",
    "Picking Warehouse": "مستودع السحب",
    "Pickup / Delivery Warehouse": "مستودع السحب والتسليم",
    "Pickup Warehouse": "مستودع السحب",
    "Pin Code": "الرمز البريدي",
    "Planning": "التخطيط",
    "Po Created": "أُنشئ أمر الشراء",
    "Price / Qty": "السعر للكمية",
    "Project": "المشروع",
    "Project Count": "عدد المشاريع",
    "Project Phase Count": "عدد مراحل المشروع",
    "Project Phase(WBS)": "مرحلة المشروع (هيكل تجزئة العمل)",
    "Purchase Count": "عدد المشتريات",
    "Purchase Equip Count": "عدد مشتريات المعدات",
    "Purchase Labour Count": "عدد مشتريات العمالة",
    "Purchase Overhead Count": "عدد مشتريات التكاليف غير المباشرة",
    "QC Responsible": "مسؤول ضبط الجودة",
    "Qty": "الكمية",
    "Qty.": "الكمية",
    "Quality Check Status": "حالة فحص الجودة",
    "Ra Bills": "فواتير تحليل الأسعار",
    "Rate Analysis": "تحليل الأسعار",
    "Rate Analysis Equipment": "تحليل أسعار المعدات",
    "Rate Analysis Labour": "تحليل أسعار العمالة",
    "Rate Analysis Material": "تحليل أسعار المواد",
    "Rate Analysis Overhead": "تحليل أسعار التكاليف غير المباشرة",
    "Ready for Delivery": "جاهز للتسليم",
    "Reject Reason": "سبب الرفض",
    "Remain Hours": "الساعات المتبقية",
    "Remain Qty.": "الكمية المتبقية",
    "Remaining Budget": "الموازنة المتبقية",
    "Remaining Hours": "الساعات المتبقية",
    "Remaining Qty.": "الكمية المتبقية",
    "Remark": "ملاحظة",
    "Rent": "الإيجار",
    "Responsible User": "المستخدم المسؤول",
    "Retention(%)": "محجوز الضمان %",
    "Risk": "المخاطر",
    "Risk Covered": "المخاطر المغطّاة",
    "Schedule End Date": "تاريخ النهاية المجدول",
    "Schedule Start Date": "تاريخ البداية المجدول",
    "Scrap Order": "أمر إتلاف",
    "Scrap Order Line": "سطر أمر الإتلاف",
    "Scrap of": "إتلاف",
    "Site": "الموقع",
    "Site Dimension": "أبعاد الموقع",
    "Site Image": "صورة الموقع",
    "Source Ref.": "المرجع المصدر",
    "Stakeholder": "صاحب المصلحة",
    "Stockholder": "صاحب المصلحة",
    "Street1": "العنوان",
    "Sub Activities": "الأنشطة الفرعية",
    "Sub Categories": "الفئات الفرعية",
    "Sub Project": "مشروع فرعي",
    "Sub Total": "الإجمالي الفرعي",
    "Sub Work Type": "نوع العمل الفرعي",
    "Subcontract": "عقد من الباطن",
    "Task Count": "عدد المهام",
    "Tax Amount": "مبلغ الضريبة",
    "Total Area": "المساحة الإجمالية",
    "Total Budget Amount": "إجمالي مبلغ الموازنة",
    "Total Charge": "إجمالي التحميل",
    "Total Cost": "إجمالي التكلفة",
    "Total Equipment Cost": "إجمالي تكلفة المعدات",
    "Total Labour Cost": "إجمالي تكلفة العمالة",
    "Total Material Cost": "إجمالي تكلفة المواد",
    "Total Overhead Cost": "إجمالي التكاليف غير المباشرة",
    "Total Price": "إجمالي السعر",
    "Total Qty.": "إجمالي الكمية",
    "Total Remain BOQ Qty": "إجمالي المتبقي من كمية جدول الكميات",
    "Transfer Ref.": "مرجع التحويل",
    "Type": "النوع",
    "UOM": "وحدة القياس",
    "Unit of Measure": "وحدة القياس",
    "Use existing warehouse": "استخدام مستودع قائم",
    "Used Budget Qty.": "الكمية المستهلكة من الموازنة",
    "Used Qty": "الكمية المستخدمة",
    "Used Qty.": "الكمية المستخدمة",
    "Utilization(%)": "الاستهلاك %",
    "Vehicle No": "رقم المركبة",
    "Waiting Department Approval": "بانتظار اعتماد القسم",
    "Waiting for approval": "بانتظار الاعتماد",
    "Warehouse Code": "رمز المستودع",
    "Warehouse Name": "اسم المستودع",
    "Width(m)": "العرض (م)",
    "Work Order": "أمر العمل",
    "Work Order Count": "عدد أوامر العمل",
    "Work Sub Type": "نوع العمل الفرعي",
    "Work Type": "نوع العمل",
    "Work Type Jobs": "أعمال نوع العمل",
    "Work order": "أمر العمل",
    # selection values the first pass surfaced
    "Alert": "تنبيه",
    "Incomplete": "غير مكتمل",
    "Other": "أخرى",
    "Today": "اليوم",
    "Waiting Approval": "بانتظار الاعتماد",

    # terms that live in the view arch, action titles and model
    # descriptions rather than on a field - the dashboard tiles,
    # tab headings, button labels and column footers a person
    # actually reads.
    "Add to Internal Transfer": "إضافة إلى تحويل داخلي",
    "Are you sure you want to create construction project?":
        "هل أنت متأكد من إنشاء مشروع الإنشاءات؟",
    "Area(m²)": "المساحة (م²)",
    "Authorised Signature": "التوقيع المعتمد",
    "Avtar": "الصورة الرمزية",
    "BOQ": "جدول الكميات",
    "Back Orders": "الطلبات المؤجَّلة",
    "Boq Budget": "موازنة جدول الكميات",
    "Budget Analysis": "تحليل الموازنة",
    "Budget Construction": "موازنة الإنشاءات",
    "Budget Details": "تفاصيل الموازنة",
    "Budget Spent": "المنصرف من الموازنة",
    "Calculation": "الاحتساب",
    "Construction Budget": "موازنة الإنشاءات",
    "Construction Dashboard": "لوحة الإنشاءات",
    "Construction Job Cost Equipment Line": "سطر معدات تكلفة العمل",
    "Construction Job Cost Material Line": "سطر مواد تكلفة العمل",
    "Construction Scrap Order": "أمر إتلاف",
    "Construction Sub Project": "مشروع إنشاءات فرعي",
    "Construction Work Order Equipment Line": "سطر معدات أمر العمل",
    "Construction department": "قسم الإنشاءات",
    "Consume Orders": "أوامر الصرف",
    "Contact Details": "بيانات الاتصال",
    "Contact image": "صورة جهة الاتصال",
    "Cost Labour Line": "سطر تكلفة العمالة",
    "Cost Overhead Line": "سطر التكلفة غير المباشرة",
    "Create Back Order": "إنشاء طلب مؤجَّل",
    "Create Bill": "إنشاء فاتورة",
    "Create Bill/PO": "إنشاء فاتورة أو أمر شراء",
    "Create Budget": "إنشاء موازنة",
    "Create Consume Order": "إنشاء أمر صرف",
    "Create Entries": "إنشاء القيود",
    "Create Forward Transfer": "إنشاء تحويل إلى الأمام",
    "Create Internal Transfer": "إنشاء تحويل داخلي",
    "Create PO": "إنشاء أمر شراء",
    "Create Phase (WBS)": "إنشاء مرحلة",
    "Create Phase(WBS) Entries": "إنشاء قيود المرحلة",
    "Create Project Phase (WBS)": "إنشاء مرحلة مشروع",
    "Create Sub Project": "إنشاء مشروع فرعي",
    "Create Subcontract": "إنشاء عقد من الباطن",
    "Create Work Order": "إنشاء أمر عمل",
    "Customer Comment": "ملاحظة العميل",
    "Delivery Orders": "أوامر التسليم",
    "Department Details": "تفاصيل القسم",
    "Department Name": "اسم القسم",
    "Description / Justification": "الوصف / المبرر",
    "Documents Types": "أنواع المستندات",
    "Driver Details": "تفاصيل السائق",
    "Email :": "البريد الإلكتروني:",
    "Engineers": "المهندسون",
    "Equip Contract Line": "سطر عقد المعدات",
    "Equipment Details": "تفاصيل المعدات",
    "Equipment Quality Check": "فحص جودة المعدات",
    "Equipment Subcontract": "معدات من الباطن",
    "Equipments": "المعدات",
    "Extra Expense": "مصروف إضافي",
    "Geographic Location": "الموقع الجغرافي",
    "Import Material Line": "استيراد سطر مواد",
    "Import Material for Material Requisition": "استيراد مواد لطلب المواد",
    "Import Material from Sheet": "استيراد المواد من ملف",
    "Inspection Tasks": "مهام الفحص",
    "Insurance Risk": "مخاطر التأمين",
    "Internal Transfer": "تحويل داخلي",
    "Internal transfer material requisition": "طلب مواد بتحويل داخلي",
    "Job order material line": "سطر مواد أمر العمل",
    "Labour Contract Line": "سطر عقد العمالة",
    "Labour Details": "تفاصيل العمالة",
    "Labour Quality Check": "فحص جودة العمالة",
    "Labour Sub Contract": "عمالة من الباطن",
    "Labours": "العمالة",
    "MREQ": "طلب مواد",
    "MREQ PO": "أمر شراء طلب المواد",
    "MRQ PO": "أمر شراء طلب المواد",
    "Managers": "المدراء",
    "Map Location": "الموقع على الخريطة",
    "Material Consume Line": "سطر صرف المواد",
    "Material Consume Order": "أمر صرف مواد",
    "Material Purchase Line": "سطر شراء المواد",
    "Material Quality Check": "فحص جودة المواد",
    "Material Requisition Line": "سطر طلب المواد",
    "Material Template": "قالب المواد",
    "Material Transfer Line": "سطر تحويل المواد",
    "Other Details": "تفاصيل أخرى",
    "Overhead Contract Line": "سطر عقد التكاليف غير المباشرة",
    "Overhead Details": "تفاصيل التكاليف غير المباشرة",
    "Overhead Quality Check": "فحص جودة التكاليف غير المباشرة",
    "Overheads": "التكاليف غير المباشرة",
    "Permits & Approvals": "التصاريح والاعتمادات",
    "Policy Risk": "مخاطر الوثيقة",
    "Print Budget Excel Report": "طباعة تقرير الموازنة (إكسل)",
    "Product Template Line": "سطر قالب المنتج",
    "Project / Sub Project": "المشروع / المشروع الفرعي",
    "Project Budget": "موازنة المشروع",
    "Project Details": "تفاصيل المشروع",
    "Project Dimension": "أبعاد المشروع",
    "Project Document Type": "نوع مستند المشروع",
    "Project Documents": "مستندات المشروع",
    "Project Images": "صور المشروع",
    "Project Insurance": "تأمين المشروع",
    "Project Measurement": "قياسات المشروع",
    "Project Phase(WBS) Entries": "قيود مراحل المشروع",
    "Project Phases": "مراحل المشروع",
    "Project Warehouse": "مستودع المشروع",
    "QC Request": "طلب ضبط جودة",
    "Rate Analysis Equipment Line": "سطر تحليل أسعار المعدات",
    "Rate Analysis Labour Line": "سطر تحليل أسعار العمالة",
    "Rate Analysis Material Line": "سطر تحليل أسعار المواد",
    "Rate Analysis Overhead Line": "سطر تحليل أسعار التكاليف غير المباشرة",
    "Ready for Transfer": "جاهز للتحويل",
    "Reject Requisition": "رفض الطلب",
    "Required Equipments": "المعدات المطلوبة",
    "Required Labours": "العمالة المطلوبة",
    "Required Materials": "المواد المطلوبة",
    "Required Overheads": "التكاليف غير المباشرة المطلوبة",
    "Requisition Reject Reason": "سبب رفض الطلب",
    "Set Sequence prefix for Project Phase(WBS)":
        "تحديد بادئة ترقيم مراحل المشروع",
    "Signature": "التوقيع",
    "Site Project": "مشروع الموقع",
    "Spent": "المنصرف",
    "Stack Holder Line": "سطر صاحب المصلحة",
    "StackHolder": "صاحب المصلحة",
    "Start Construction": "بدء التنفيذ",
    "Stockholders": "أصحاب المصلحة",
    "Sub Activity": "نشاط فرعي",
    "Sub Project WBS": "هيكل تجزئة المشروع الفرعي",
    "Sub Projects": "المشاريع الفرعية",
    "Subcontract Bills/PO": "فواتير وأوامر شراء الباطن",
    "Task Description": "وصف المهمة",
    "Task Details": "تفاصيل المهمة",
    "This is to clearify that": "نفيدكم بأن",
    "Title.": "العنوان",
    "To Whom it may concern": "إلى من يهمه الأمر",
    "Total Area(m²)": "المساحة الإجمالية (م²)",
    "Validate All": "اعتماد الكل",
    "Vehicle Details": "تفاصيل المركبة",
    "View Consume Orders": "عرض أوامر الصرف",
    "View Contract": "عرض العقد",
    "View Subcontract": "عرض عقد الباطن",
    "WBS Entries": "قيود هيكل تجزئة العمل",
    "Additional Info": "معلومات إضافية",
    "Are you sure you want to create consume order":
        "هل أنت متأكد من إنشاء أمر الصرف؟",
    "Import": "استيراد",
    "Phone:": "الهاتف:",
    "Project Name": "اسم المشروع",
    "Sequences": "التسلسلات",
    "Set Sequence prefix for Project Phase": "تحديد بادئة ترقيم مراحل المشروع",
    "Street 2...": "تتمة العنوان...",
    "Street...": "العنوان...",
    "Tasks": "المهام",
    "Validate": "اعتماد",
    "ZIP": "الرمز البريدي",
    "hours": "ساعات",
    "Warehouse Selection": "اختيار المستودع",
    "Work Completion Certificate": "شهادة إنجاز الأعمال",
    "Work Order Labour Line": "سطر عمالة أمر العمل",
    "Work Order Number": "رقم أمر العمل",
    "Work Order Overhead Line": "سطر التكاليف غير المباشرة لأمر العمل",
    "Work Order PO": "أمر شراء أمر العمل",
    "Work Type & Phase": "نوع العمل والمرحلة",
    "Work Type & Project Phase(WBS)": "نوع العمل ومرحلة المشروع",
    "amount": "المبلغ",
    "budget": "الموازنة",
    "cost": "التكلفة",
    "equipment_spent": "المنصرف على المعدات",
    "has successfully completed": "قد أنجز بنجاح",
    "labour_spent": "المنصرف على العمالة",
    "material_spent": "المنصرف على المواد",
    "overhead_spent": "المنصرف على التكاليف غير المباشرة",
    "percentage": "النسبة",
    "qty": "الكمية",
    "remaining_budget": "الموازنة المتبقية",
    "sub_total": "الإجمالي الفرعي",
    "total_cost": "إجمالي التكلفة",
    "total_price": "إجمالي السعر",
}


def harvest(env):
    """Odoo's own Arabic, keyed by its English, from non-vendor fields.

    Preferred over anything written here: it is already on screen
    elsewhere in this system, so reusing it is how "Company" reads the
    same word in the vendor's form as in Odoo's own.
    """
    owned = set(env['ir.model.data'].sudo().search([
        ('model', '=', 'ir.model.fields'),
        ('module', '=', 'tk_construction_management'),
    ]).mapped('res_id'))
    found = {}
    fields_en = env['ir.model.fields'].sudo().with_context(lang='en_US')
    fields_ar = env['ir.model.fields'].sudo().with_context(lang='ar_001')
    for record in fields_en.search([]):
        if record.id in owned:
            continue
        english = record.field_description
        arabic = fields_ar.browse(record.id).field_description
        if english and arabic and arabic != english and not has_latin(arabic):
            found.setdefault(english, arabic)
    return found


def lookup(label, harvested):
    """Odoo's Arabic, then the house dictionary, then ours. Stripped,
    because the vendor's own labels carry stray whitespace."""
    for key in (label, label.strip()):
        for source in (harvested, TERMS, VENDOR_AR):
            value = source.get(key)
            if value and not has_latin(value):
                return value
    return None


def run(env):
    harvested = harvest(env)

    def data_ids(model):
        """The ids of `model` records this module owns."""
        return env['ir.model.data'].sudo().search([
            ('model', '=', model),
            ('module', '=', 'tk_construction_management'),
        ]).mapped('res_id')

    owned_ids = data_ids('ir.model.fields')

    Fields = env['ir.model.fields'].sudo()
    done = skipped = unknown_count = 0
    unknown = {}

    for record in Fields.browse(owned_ids).exists():
        english = Fields.with_context(lang='en_US').browse(
            record.id).field_description
        current = Fields.with_context(lang='ar_001').browse(
            record.id).field_description
        if not english or not has_latin(current or english):
            skipped += 1
            continue
        arabic = lookup(english, harvested)
        if not arabic:
            unknown[english] = unknown.get(english, 0) + 1
            unknown_count += 1
            continue
        Fields.browse(record.id).update_field_translations(
            'field_description', {'ar_001': arabic})
        done += 1

    Selection = env['ir.model.fields.selection'].sudo()
    for option in Selection.search([('field_id', 'in', owned_ids)]):
        english = Selection.with_context(lang='en_US').browse(
            option.id).name
        current = Selection.with_context(lang='ar_001').browse(
            option.id).name
        if not english or not has_latin(current or english):
            skipped += 1
            continue
        arabic = lookup(english, harvested)
        if not arabic:
            unknown[english] = unknown.get(english, 0) + 1
            unknown_count += 1
            continue
        Selection.browse(option.id).update_field_translations(
            'name', {'ar_001': arabic})
        done += 1

    # ── views, action titles, model descriptions ────────────────────────
    # The dashboard tiles, tab headings and button labels live in the view
    # arch, not on a field - which is why the first pass translated 1,652
    # labels and a user still opened the Construction dashboard to English.
    #
    # xml_translate is Odoo's own walker: it knows which attributes carry
    # text (string, help, placeholder, confirm, title, sum...) and which
    # must never be touched (name, domain, context, widget), and it visits
    # text nodes. A regex over the arch would eventually rewrite a domain.
    views = env['ir.ui.view'].sudo().browse(
        data_ids('ir.ui.view')).exists()
    view_terms = 0
    for view in views:
        english = view.with_context(lang='en_US').arch_db
        if not english:
            continue
        pairs = {}

        def collect(term, _pairs=pairs):
            # Markup fragments and sentences split across tags are left
            # alone on purpose: translating half a sentence gives Arabic in
            # English word order, and rewriting a fragment that carries its
            # own markup risks the view itself.
            if '<' in term or '\n' in term or len(term) > 45:
                return term
            arabic = lookup(term, harvested)
            if arabic:
                _pairs[term] = arabic
            elif has_latin(term):
                unknown[term] = unknown.get(term, 0) + 1
            return term

        xml_translate(collect, english)
        if pairs:
            # update_field_translations, NOT `with_context(lang=...).arch_db = x`.
            # Assigning the field in a language context rewrote the en_US
            # source as well - the English arch of every vendor view was
            # replaced by Arabic, so an English user saw Arabic and the
            # module's own source of truth in the database was wrong. This
            # API takes {lang: {source_term: translation}} and touches only
            # the translation.
            view.update_field_translations('arch_db', {'ar_001': pairs})
            view_terms += len(pairs)
    done += view_terms

    for model_name in ('ir.actions.act_window', 'ir.model',
                       'ir.actions.report'):
        records = env[model_name].sudo().browse(
            data_ids(model_name)).exists()
        for record in records:
            english = record.with_context(lang='en_US').name
            current = record.with_context(lang='ar_001').name
            if not english or not has_latin(current or english):
                skipped += 1
                continue
            arabic = lookup(english, harvested)
            if not arabic:
                unknown[english] = unknown.get(english, 0) + 1
                unknown_count += 1
                continue
            record.update_field_translations('name', {'ar_001': arabic})
            done += 1

    env.cr.commit()
    print(f"  translated          : {done}  (of which {view_terms} in views)")
    print(f"  already Arabic      : {skipped}")
    print(f"  no Arabic yet       : {len(unknown)} distinct")
    if unknown:
        print("  add these to VENDOR_AR:")
        for english, count in sorted(unknown.items())[:40]:
            print(f"    {english!r}  ({count})")


run(env)                                                      # noqa: F821
