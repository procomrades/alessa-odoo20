# -*- coding: utf-8 -*-
"""English to Arabic, once, for every module we wrote.

Keyed by the exact msgid the template exports, so a term shared by six
modules is translated here once. Trade words follow what a Kuwaiti
contractor says on site and writes in a payment certificate: شهادة دفع
مرحلية, محتبس, الدفعة المقدمة, أمر تغيير, جدول الكميات - not literal
renderings of the English.

Placeholders (%s, %(name)s) are carried through unchanged; the Arabic is
written around them so the sentence still reads when they are filled.
"""

TERMS = {
    # ------------------------------------------------------------------
    # the app, its menus and the six steps of the cycle
    # ------------------------------------------------------------------
    "Construction - One App": "المقاولات - تطبيق واحد",
    "Construction - Project Desk": "المقاولات - منصة العمل",
    "Construction - Project Lifecycle": "دورة حياة المشروع",
    "Construction - Work Inspection": "فحص الأعمال",
    "Construction - Drawing Cycle Gate": "بوابة مخططات المرحلة",
    "Construction - Delivery Cycle": "دورة تنفيذ المقاولات",
    "Construction - Delivery Cycle Billing": "فوترة دورة التنفيذ",
    "Contracting Delivery Cycle": "دورة تنفيذ المقاولات",
    "The Construction app's menus open the governed records":
        "قوائم تطبيق المقاولات تفتح السجلات المحكومة",
    "One screen per job, and menus that follow the cycle":
        "شاشة واحدة لكل وظيفة، وقوائم تمشي مع الدورة",
    "A stage waits for the drawings that let it be built":
        "المرحلة تنتظر المخططات التي تسمح بتنفيذها",
    "Contracting - Retention, Payment Certificates & Revenue Recognition":
        "المقاولات - المحتبس وشهادات الدفع والاعتراف بالإيراد",

    "1 · Tendering": "١ · المناقصة",
    "2 · Contract & Budget": "٢ · العقد والميزانية",
    "3 · Planning": "٣ · التخطيط",
    "4 · Execution": "٤ · التنفيذ",
    "5 · Billing": "٥ · الفوترة",
    "6 · Handover & Closure": "٦ · التسليم والإغلاق",

    "Jobs": "الوظائف",
    "Job": "الوظيفة",
    "Dashboard": "اللوحة",
    "Opportunities": "الفرص",
    "Quotations": "عروض الأسعار",
    "Main Contracts": "العقود الرئيسية",
    "Contract": "العقد",
    "Contracts": "العقود",
    "Construction Contract": "عقد مقاولة",
    "Construction Projects": "مشاريع المقاولات",
    "Project": "المشروع",
    "Work Board": "لوح العمل",
    "Work items": "بنود العمل",
    "Work Orders": "أوامر العمل",
    "Delivery Cycles": "دورات التنفيذ",
    "Payment Certificates": "شهادات الدفع المرحلية",
    "Certificates": "الشهادات",
    "Certificate": "الشهادة",
    "Customer Advances": "الدفعات المقدمة من العميل",
    "Retention Releases": "فك الاحتباس",
    "Revenue Recognition": "الاعتراف بالإيراد",
    "Variations": "أوامر التغيير",
    "Work Inspections": "فحص الأعمال",
    "Handovers": "التسليمات",
    "Handover & Closure": "التسليم والإغلاق",
    "Project Closure": "الإغلاق المالي للمشروع",
    "Snags": "ملاحظات التسليم",
    "Subcontractor Agreements": "عقود مقاولي الباطن",
    "Subcontractor Certificates": "شهادات مقاولي الباطن",
    "Subcontracts": "عقود الباطن",
    "Material Requests": "طلبات المواد",
    "Cost Nodes": "عقد التكلفة",
    "Cost by Building": "التكلفة حسب المبنى",
    "Budget Versions": "إصدارات الميزانية",
    "Drawings": "المخططات",
    "Configuration": "الإعدادات",
    "Config Settings": "إعدادات التهيئة",
    "Cost Control": "ضبط التكلفة",
    "Contracting": "المقاولات",

    # ------------------------------------------------------------------
    # the job screen: the money, the site, and what is waiting
    # ------------------------------------------------------------------
    "The money": "المال",
    "The site": "الموقع",
    "What is waiting": "ما ينتظر قراراً",
    "Waiting": "ينتظر",
    "Waiting Count": "عدد ما ينتظر",
    "<p class='text-muted'>Nothing is waiting on a decision.</p>":
        "<p class='text-muted'>لا شيء ينتظر قراراً.</p>",
    "<span class=\"o_stat_text\">Work items</span>":
        "<span class=\"o_stat_text\">بنود العمل</span>",
    "<span class=\"o_stat_text\">Contract</span>":
        "<span class=\"o_stat_text\">العقد</span>",
    "<span class=\"o_stat_text\">Certificates</span>":
        "<span class=\"o_stat_text\">الشهادات</span>",
    "<span class=\"o_stat_text\">Closure</span>":
        "<span class=\"o_stat_text\">الإغلاق</span>",
    "<span class=\"o_stat_text\">Drawings awaited</span>":
        "<span class=\"o_stat_text\">مخططات منتظرة</span>",
    "<span class=\"o_stat_text\">Handovers</span>":
        "<span class=\"o_stat_text\">التسليمات</span>",
    "<span class=\"o_stat_text\">On order</span>":
        "<span class=\"o_stat_text\">تحت الأمر</span>",
    "<span class=\"o_stat_text\">Open inspections</span>":
        "<span class=\"o_stat_text\">فحوص مفتوحة</span>",
    "<span class=\"o_stat_text\">Open Snags</span>":
        "<span class=\"o_stat_text\">ملاحظات مفتوحة</span>",
    "<span class=\"o_stat_text\">Subcontracts</span>":
        "<span class=\"o_stat_text\">عقود الباطن</span>",
    "<span class=\"o_stat_text\">Variations pending</span>":
        "<span class=\"o_stat_text\">تغييرات معلّقة</span>",
    "<span class=\"o_stat_text\">Variations</span>":
        "<span class=\"o_stat_text\">أوامر التغيير</span>",
    "<span class=\"o_stat_text\">Built on site</span>":
        "<span class=\"o_stat_text\">المنفَّذ بالموقع</span>",
    "<span class=\"o_stat_text\">Vendor Bill</span>":
        "<span class=\"o_stat_text\">فاتورة المورّد</span>",
    "Drawings awaited": "مخططات منتظرة",
    "Inspections": "الفحوص",
    "Certificate Count": "عدد الشهادات",
    "Drawing Count": "عدد المخططات",
    "Drawing Pending": "مخططات معلّقة",
    "Inspection Open": "فحوص مفتوحة",
    "Variation Pending": "تغييرات معلّقة",
    "Handover Count": "عدد التسليمات",
    "Measure work on %s": "قياس الأعمال في %s",
    "Purchases for %s": "مشتريات %s",
    "Work on %s": "أعمال %s",
    "Checks on %s": "فحوص %s",

    "No contract yet: the accepted quotation has not been confirmed.":
        "لا عقد بعد: عرض السعر المقبول لم يُؤكَّد.",
    "Nothing is measured on the board yet, so there is nothing to certify.":
        "لا شيء مقيس على اللوح بعد، فلا شيء يُشهد به.",
    "No subcontractor is engaged on this job yet.":
        "لا مقاول باطن مرتبط بهذه الوظيفة بعد.",
    "Everything is certified and no handover has been raised.":
        "كل شيء مشهود ولم يُرفع تسليم.",
    "Everything is settled: the project can be closed":
        "كل شيء مسوّى: يمكن إغلاق المشروع",
    "%(amount)s is billed ahead of receipt, which is an adjustment owed.":
        "%(amount)s مفوترة قبل الاستلام، وهي تسوية واجبة.",
    "%(count)s snag(s) are open, so the handover cannot be accepted":
        "%(count)s ملاحظة مفتوحة، فلا يمكن قبول التسليم",
    "%(count)s snag(s) are still open": "%(count)s ملاحظة ما زالت مفتوحة",
    "%(count)s snag(s) are still open on %(handover)s.":
        "%(count)s ملاحظة ما زالت مفتوحة على %(handover)s.",
    "%(count)s subcontractor certificate(s) are not posted.":
        "%(count)s شهادة مقاول باطن غير مرحّلة.",
    "%(count)s subcontractor certificate(s) are not posted":
        "%(count)s شهادة مقاول باطن غير مرحّلة",
    "%(count)s payment certificate(s) are not posted":
        "%(count)s شهادة دفع غير مرحّلة",
    "%(count)s change order(s) await a decision":
        "%(count)s أمر تغيير ينتظر قراراً",
    "%(name)s awaits approval": "%(name)s ينتظر الاعتماد",
    "%(name)s awaits approval: %(amount)s": "%(name)s ينتظر الاعتماد: %(amount)s",
    "%(name)s is a draft worth %(amount)s: submit it":
        "%(name)s مسوّدة بقيمة %(amount)s: ارفعها",
    "%(name)s is approved and not posted, so the customer has not been billed":
        "%(name)s معتمدة وغير مرحّلة، فلم يُفاتَر العميل",
    "%(name)s rejects %(qty)s of %(item)s: re-inspect it or waive it with a reason":
        "%(name)s يرفض %(qty)s من %(item)s: أعد الفحص أو تجاوزه بسبب مكتوب",
    "%(names)s still has goods or bills to come":
        "%(names)s ما زال عليه مواد أو فواتير لم تصل",

    # ------------------------------------------------------------------
    # the certificate: valuation, retention, advance
    # ------------------------------------------------------------------
    "Approval": "الاعتماد",
    "Approve": "اعتماد",
    "Approve Internally": "اعتماد داخلي",
    "Approve with Comments": "اعتماد مع ملاحظات",
    "Approve (Finance)": "اعتماد (المالية)",
    "Approve (Project Manager)": "اعتماد (مدير المشروع)",
    "Approve (Quantity Surveyor)": "اعتماد (مساح الكميات)",
    "Approve Variations": "اعتماد أوامر التغيير",
    "Approved": "معتمدة",
    "Approved Date": "تاريخ الاعتماد",
    "Approved On": "تاريخ الاعتماد",
    "Approved by": "اعتمدها",
    "Approved internally by": "اعتمدها داخلياً",
    "Approved internally on": "تاريخ الاعتماد الداخلي",
    "Approved variations": "أوامر التغيير المعتمدة",
    "Approved with Comments": "معتمدة مع ملاحظات",
    "Submit": "رفع",
    "Submitted": "مرفوعة",
    "Submitted by": "رفعها",
    "Cancel": "إلغاء",
    "Cancelled": "ملغاة",
    "Draft": "مسوّدة",
    "Posted": "مرحّلة",
    "Accept": "قبول",
    "Accepted": "مقبول",
    "Accepted On": "تاريخ القبول",
    "Accepted by": "قبِلها",
    "Acceptance Date": "تاريخ القبول",
    "Acceptance reference": "مرجع القبول",
    "Accepted in writing": "مقبول كتابةً",
    "Accepted verbally, recorded": "مقبول شفهياً ومثبّت",
    "Acknowledged": "مُستلَم",
    "Acknowledged By": "استلمها",
    "Acknowledged Date": "تاريخ الاستلام",
    "Action Needed": "يحتاج إجراءً",
    "Awaiting Answer": "بانتظار الرد",
    "Awaiting inspection": "بانتظار الفحص",
    "Measure from the Board": "قياس من اللوح",
    "Certify & Bill": "شهادة وفوترة",
    "Build Payment Schedule": "بناء جدول الدفعات",
    "Close the Project": "إغلاق المشروع",
    "Close": "إغلاق",
    "Closed": "مغلق",
    "Closed On": "تاريخ الإغلاق",
    "Closed by": "أغلقها",
    "Closure": "الإغلاق",
    "Closure reference": "مرجع الإغلاق",
    "Complete": "مكتمل",
    "Completion": "الإنجاز",
    "Completion %": "نسبة الإنجاز",
    "Completion Method": "طريقة حساب الإنجاز",
    "Completion % x contract value.": "نسبة الإنجاز × قيمة العقد.",
    "Valuation": "التقييم",
    "Cumulative Value": "القيمة التراكمية",
    "Previously Certified": "المشهود سابقاً",
    "This Period": "هذه الفترة",
    "Retention Amount": "قيمة المحتبس",
    "Advance Recovery": "استرداد الدفعة المقدمة",
    "Advance Recovery %": "نسبة استرداد الدفعة المقدمة",
    "Net Payable": "صافي المستحق",
    "Gross Amount": "القيمة الإجمالية",
    "Period Start": "بداية الفترة",
    "Period End": "نهاية الفترة",
    "Measured Items": "البنود المقيسة",
    "BoQ Item": "بند جدول الكميات",
    "Bill of Quantities": "جدول الكميات",
    "Contract Bill of Quantities": "جدول كميات العقد",
    "Bill of quantities item reference.": "مرجع بند جدول الكميات.",
    "BoQ Total": "إجمالي جدول الكميات",
    "Contract Qty": "الكمية التعاقدية",
    "Certified Qty": "الكمية المشهودة",
    "Certified Amount": "القيمة المشهودة",
    "Certified %": "نسبة الشهادة",
    "Certified": "مشهود",
    "Certified To Date": "المشهود حتى تاريخه",
    "Already certified": "مشهود سابقاً",
    "Customer Invoice": "فاتورة العميل",
    "Certificate Count": "عدد الشهادات",
    "Certificate number": "رقم الشهادة",
    "Certificate reference": "مرجع الشهادة",
    "Correction": "تصحيح",
    "Correction Reason": "سبب التصحيح",
    "Corrects": "يصحّح",
    "Contract Value": "قيمة العقد",
    "Contract Value Before": "قيمة العقد قبل",
    "Contract Value After": "قيمة العقد بعد",
    "Contract reference": "مرجع العقد",
    "Contract Terms": "شروط العقد",
    "Commercial Terms": "الشروط التجارية",
    "Contract Position": "موقف العقد",
    "Contract Asset": "أصل عقد",
    "Contract Asset (Unbilled Revenue)": "أصل عقد (إيراد غير مفوتر)",
    "Contract Liability": "التزام عقد",
    "Contract Liability (Billings)": "التزام عقد (المفوتر)",
    "Contract Revenue": "إيراد العقد",
    "Actual Cost": "التكلفة الفعلية",
    "Budgeted cost at completion. Drives cost-to-cost completion.":
        "التكلفة المقدّرة عند الإنجاز. عليها يُحسب الإنجاز تكلفةً إلى تكلفة.",
    "Balance To Complete": "المتبقي للإنجاز",
    "Billing Mode": "طريقة الفوترة",
    "Advance": "الدفعة المقدمة",
    "Advance %": "نسبة الدفعة المقدمة",
    "Advance Outstanding": "المتبقي من الدفعة المقدمة",
    "Advance Paid": "الدفعة المقدمة المسددة",
    "Advance Received": "الدفعة المقدمة المستلمة",
    "Advance Recovered": "المسترد من الدفعة المقدمة",
    "Advances": "الدفعات المقدمة",
    "Advances to Subcontractors": "الدفعات المقدمة لمقاولي الباطن",
    "Amount": "القيمة",
    "Amounts withheld by the customer; an asset, never a deduction from revenue.":
        "مبالغ يحتبسها العميل؛ وهي أصل، وليست خصماً من الإيراد.",
    "Analytic Account": "الحساب التحليلي",
    "Change": "التغيير",
    "Change Description": "وصف التغيير",
    "Change Order": "أمر تغيير",
    "Change Order Line": "سطر أمر تغيير",
    "Client": "العميل",
    "Client instruction": "توجيه العميل",
    "Consultant": "الاستشاري",
    "Consultant instruction": "توجيه الاستشاري",
    "Consultant's Comments": "ملاحظات الاستشاري",
    "Comments": "ملاحظات",
    "Comments returned with the review": "الملاحظات العائدة مع المراجعة",
    "Company": "الشركة",
    "Contact": "جهة الاتصال",
    "Copies": "النسخ",
    "Code": "الرمز",
    "Cost": "التكلفة",
    "Cost and contract": "التكلفة والعقد",
    "Date": "التاريخ",
    "Unit": "الوحدة",
    "Checklist": "قائمة الفحص",
    "Checks": "الفحوص",
    "Check": "فحص",
    "Check Done": "فحص منجز",
    "Check Open": "فحص مفتوح",
    "Check Total": "إجمالي الفحوص",
    "Checked by": "فحصها",
    "Checks not ticked": "فحوص غير مؤشّرة",
    "Checks open": "فحوص مفتوحة",
    "Checks this stage puts on its work":
        "الفحوص التي تضعها هذه المرحلة على أعمالها",
    "Choose a delivery cycle first.": "اختر دورة تنفيذ أولاً.",
    "Choose the Delivery Cycle": "اختر دورة التنفيذ",
    "Confirming the contract writes the whole project plan":
        "تأكيد العقد يكتب خطة المشروع كاملة",
    "Confirming the order writes this cycle's stages, their tasks and the contract.":
        "تأكيد الأمر يكتب مراحل هذه الدورة ومهامها والعقد.",
    "Agreed quantity": "الكمية المتفق عليها",
    "Architectural": "معماري",
    "As-Built": "كما نُفّذ",
    "Active": "نشط",
    "Activities": "الأنشطة",
    "Activity State": "حالة النشاط",
    "Activity Type Icon": "أيقونة نوع النشاط",
    "Activity Plans": "خطط الأنشطة",
    "Activity Exception Decoration": "تمييز استثناء النشاط",
    "Attachment Count": "عدد المرفقات",
    "Display Name": "الاسم المعروض",
    "Batch or Lot": "الدفعة أو التشغيلة",
    "Built": "منفَّذ",
    "Built %": "نسبة التنفيذ",
    "Built, by value": "المنفَّذ بالقيمة",
    "Built by value %": "نسبة التنفيذ بالقيمة",
    "Margin %": "نسبة الهامش",
    "Discipline": "التخصص",
    "Status": "الحالة",
    "State": "الحالة",
    "Notes": "ملاحظات",
    "Reference": "المرجع",
    "Customer": "العميل",
    "Received by": "استلمها",

    # ------------------------------------------------------------------
    # the gates, in the words a person reads when stopped
    # ------------------------------------------------------------------
    "%(user)s prepared %(name)s and cannot also approve it.":
        "%(user)s أعدّ %(name)s فلا يمكن أن يعتمدها أيضاً.",
    "%(contract)s is %(state)s, so it cannot take a variation.":
        "%(contract)s في حالة %(state)s، فلا يقبل أمر تغيير.",
    "%(label)s must be between 0 and 100 (got %(value)s).":
        "%(label)s يجب أن تكون بين ٠ و١٠٠ (الوارد %(value)s).",
    "%(name)s is not awaiting %(stage)s approval.":
        "%(name)s لا ينتظر اعتماد %(stage)s.",
    "%s already has a payment schedule. Remove its stage lines to build it again.":
        "%s له جدول دفعات بالفعل. احذف سطور مراحله لبنائه من جديد.",
    "%s belongs to another contract.": "%s يتبع عقداً آخر.",
    "%s cannot be rejected now.": "%s لا يمكن رفضه الآن.",
    "%s cannot carry a negative quantity.": "%s لا يحمل كمية سالبة.",
    "%s certifies more than the whole contract.": "%s يشهد بأكثر من العقد كله.",
    "%s certifies nothing.": "%s لا يشهد بشيء.",
    "%s changes nothing. A variation says which items move and by how much.":
        "%s لا يغيّر شيئاً. أمر التغيير يقول أي البنود تتحرك وبكم.",
    "%s has no bill of quantities, so nothing can be certified against it.":
        "%s بلا جدول كميات، فلا يمكن الشهادة بشيء عليه.",
    "%s has no payment stages, so there is no schedule to build.":
        "%s بلا مراحل دفع، فلا جدول يُبنى.",
    "%s has no project, so there is no board to measure from.":
        "%s بلا مشروع، فلا لوح يُقاس منه.",
    "%s has no stages, so confirming a quotation on it would plan nothing.":
        "%s بلا مراحل، فتأكيد عرض سعر عليه لا يخطّط شيئاً.",
    "%s has not been inspected yet, so there is nothing to re-inspect.":
        "%s لم يُفحص بعد، فلا شيء يُعاد فحصه.",
    "%s has not been submitted, so there is nothing to answer.":
        "%s لم يُرفع، فلا شيء يُجاب عليه.",
    "%s has to be inspected before it is accepted.":
        "%s يجب فحصه قبل قبوله.",
    "%s is already closed.": "%s مغلق بالفعل.",
    "%s is already marked reached.": "%s مؤشّر كمرحلة مبلوغة بالفعل.",
    "%s is already settled.": "%s مسوّى بالفعل.",
    "%s is approved. A variation that was agreed is not edited: raise another one.":
        "%s معتمد. أمر التغيير المتفق عليه لا يُعدّل: ارفع غيره.",
    "%s is no longer a draft, so its measure is fixed.":
        "%s لم يبق مسوّدة، فقياسه ثابت.",
    "%s is no longer a quotation.": "%s لم يبق عرض سعر.",
    "%s is not a delivery cycle stage.": "%s ليست مرحلة في دورة تنفيذ.",
    "%s is not awaiting a decision.": "%s لا ينتظر قراراً.",
    "%s is not closed.": "%s غير مغلق.",
    "%s was accepted by the client. It is a certificate that was issued, not a draft.":
        "%s قبِله العميل. هي شهادة صادرة، لا مسوّدة.",
    "%s was already replaced or cancelled.": "%s استُبدل أو أُلغي سابقاً.",
    "A bill of quantities line cannot be negative.":
        "سطر جدول الكميات لا يكون سالباً.",
    "A company can have only one default delivery cycle.":
        "للشركة دورة تنفيذ افتراضية واحدة فقط.",
    "A correction must record why the earlier measure was wrong.":
        "التصحيح يجب أن يسجّل سبب خطأ القياس السابق.",
    "A correction must say which certificate it corrects.":
        "التصحيح يجب أن يحدد أي شهادة يصحّح.",
    "A discipline code must be unique.": "رمز التخصص يجب أن يكون فريداً.",
    "A mandatory drawing holds its stage's work until it comes back approved.":
        "المخطط الإلزامي يحجز أعمال مرحلته حتى يعود معتمداً.",
    "A measured quantity cannot be negative.": "الكمية المقيسة لا تكون سالبة.",
    "A rejected variation says why.": "أمر التغيير المرفوض يذكر السبب.",
    "A rejection says what was wrong: %s has no finding.":
        "الرفض يذكر ما الخطأ: %s بلا ملاحظة.",
    "A retention release must be positive.": "فك الاحتباس يجب أن يكون موجباً.",
    "A snag let through says why: %s has no reason.":
        "الملاحظة المتجاوَزة تذكر السبب: %s بلا سبب.",
    "A stage reaches itself once every task in it is closed.":
        "المرحلة تبلغ نفسها متى أُغلقت كل مهمة فيها.",
    "A waiver says why the rejected work is accepted anyway.":
        "التجاوز يذكر لماذا قُبل العمل المرفوض رغم رفضه.",
    "An advance must be a positive amount.":
        "الدفعة المقدمة يجب أن تكون قيمة موجبة.",
    "An advance must be positive.": "الدفعة المقدمة يجب أن تكون موجبة.",
    "An inspection covers a quantity, so %(name)s needs one greater than zero.":
        "الفحص يغطي كمية، فـ%(name)s يحتاج كمية أكبر من صفر.",
    "Attach the drawing file to %s before submitting it.":
        "أرفق ملف المخطط بـ%s قبل رفعه.",
    "Add at least one drawing revision before sending.":
        "أضف إصداراً واحداً على الأقل للمخطط قبل الإرسال.",
    "Cannot release %(amt)s: only %(out)s is still held on %(sub)s.":
        "لا يمكن فك %(amt)s: المحتبس المتبقي على %(sub)s هو %(out)s فقط.",
    "Cannot release %(amt)s: only %(out)s of retention is still held on %(contract)s.":
        "لا يمكن فك %(amt)s: المحتبس المتبقي على %(contract)s هو %(out)s فقط.",
    "Closing a project's books needs the project closure right.":
        "إغلاق دفاتر المشروع يحتاج صلاحية الإغلاق.",
    "Close and Reopen Projects": "إغلاق المشاريع وإعادة فتحها",
    "%(code)s was due on %(due)s and has not been submitted (%(days)s days late).":
        "%(code)s كان مستحقاً في %(due)s ولم يُرفع (متأخر %(days)s يوماً).",
    "%(rev)s came back on %(back)s, before it was submitted on %(sent)s.":
        "%(rev)s عاد في %(back)s، قبل إرساله في %(sent)s.",
    "%(rev)s was due back on %(due)s (%(days)s days late).":
        "%(rev)s كان مستحق العودة في %(due)s (متأخر %(days)s يوماً).",
    "(overdue)": "(متأخر)",
    "Agreed turnaround for the consultant's review.":
        "المدة المتفق عليها لمراجعة الاستشاري.",

    # ------------------------------------------------------------------
    # the printed certificate and transmittal
    # ------------------------------------------------------------------
    "<strong>Certificate No. / رقم الشهادة</strong>":
        "<strong>رقم الشهادة</strong>",
    "<strong>Date / التاريخ</strong>": "<strong>التاريخ</strong>",
    "<strong>Date</strong>": "<strong>التاريخ</strong>",
    "<strong>Finance / المالية</strong>": "<strong>المالية</strong>",
    "<strong>Gross / الإجمالي</strong>": "<strong>الإجمالي</strong>",
    "<strong>Issued To</strong>": "<strong>صادرة إلى</strong>",
    "<strong>Issued by</strong>": "<strong>أصدرها</strong>",
    "<strong>Net payable / صافي المستحق</strong>":
        "<strong>صافي المستحق</strong>",
    "<strong>Notes:</strong><br/>": "<strong>ملاحظات:</strong><br/>",
    "<strong>Period / الفترة</strong>": "<strong>الفترة</strong>",
    "<strong>Prepared / أعدّها</strong>": "<strong>أعدّها</strong>",
    "<strong>Project / المشروع</strong>": "<strong>المشروع</strong>",
    "<strong>Project Manager / مدير المشروع</strong>":
        "<strong>مدير المشروع</strong>",
    "<strong>Project</strong>": "<strong>المشروع</strong>",
    "<strong>Purpose</strong>": "<strong>الغرض</strong>",
    "<strong>Quantity Surveyor / مساح الكميات</strong>":
        "<strong>مساح الكميات</strong>",
    "<strong>Received by</strong>": "<strong>استلمها</strong>",
    "<strong>Subcontract / عقد الباطن</strong>": "<strong>عقد الباطن</strong>",
    "<strong>Subcontractor / مقاول الباطن</strong>":
        "<strong>مقاول الباطن</strong>",
    "<strong>Transmittal No.</strong>": "<strong>رقم الإحالة</strong>",
    "Amount<br/>القيمة": "القيمة",
    "Contract<br/>التعاقدية": "التعاقدية",
    "Advance recovery / استرداد الدفعة المقدمة": "استرداد الدفعة المقدمة",
    "'Certificate - %s' % object.name": "'شهادة - %s' % object.name",
    "'Drawing Register'": "'سجل المخططات'",
    "'Transmittal - %s' % object.name": "'إحالة - %s' % object.name",

    # ------------------------------------------------------------------
    # sentences the system writes into the log
    # ------------------------------------------------------------------
    "<p>%(type)s accepted on %(date)s: %(name)s.</p>":
        "<p>%(type)s قُبل في %(date)s: %(name)s.</p>",
    "<p><b>%(qty)s %(uom)s</b> of %(name)s</p>":
        "<p><b>%(qty)s %(uom)s</b> من %(name)s</p>",
    "<p>Left alone, because the board has no figure for them yet: %s</p>":
        "<p>تُركت كما هي، لأن اللوح لا يحمل لها رقماً بعد: %s</p>",
    "<p>Measured from the board: %(count)s item(s).</p><p>%(detail)s</p>%(skipped)s":
        "<p>مقيسة من اللوح: %(count)s بند.</p><p>%(detail)s</p>%(skipped)s",
    "<p>Project reopened by %(user)s: %(reason)s</p>":
        "<p>أعاد %(user)s فتح المشروع: %(reason)s</p>",
    "%(customer)s - %(ref)s": "%(customer)s - %(ref)s",
    "%(name)s - %(title)s": "%(name)s - %(title)s",
    "%(name)s - advance received": "%(name)s - دفعة مقدمة مستلمة",
    "%(name)s - advance recovered": "%(name)s - استرداد دفعة مقدمة",
    "%(name)s - advance to subcontractor": "%(name)s - دفعة مقدمة لمقاول الباطن",
    "%(name)s - materials on site": "%(name)s - مواد بالموقع",
    "%(name)s - retention released": "%(name)s - فك احتباس",
    "%(name)s - retention withheld": "%(name)s - احتباس محتجز",
    "%(name)s - revenue at %(pct).2f%% completion":
        "%(name)s - إيراد عند إنجاز %(pct).2f%%",
    "%(name)s - work certified": "%(name)s - أعمال مشهودة",
    "%(ref)s %(qty)s %(state)s": "%(ref)s %(qty)s %(state)s",
    "%(stage)s — %(pct).0f%% of the contract": "%(stage)s — %(pct).0f%% من العقد",
    "%s - advance recovered": "%s - استرداد دفعة مقدمة",
    "%s - certified value": "%s - القيمة المشهودة",
    "%s - retention withheld": "%s - احتباس محتجز",
    "<span>/</span>": "<span>/</span>",
    "<span>unticked</span>": "<span>غير مؤشّر</span>",
}


# ----------------------------------------------------------------------
# Second pass: the field labels, states and short refusals across the
# rest of the modules. Kept apart only by when it was written; it is one
# dictionary by the time anything reads it.
# ----------------------------------------------------------------------
MORE = {
    # the records and their models
    "Construction - BoQ to Cost Node": "ربط جدول الكميات بعقد التكلفة",
    "Kuwait - Payroll (Indemnity, WPS, Overtime)":
        "رواتب الكويت (نهاية الخدمة وحماية الأجور والعمل الإضافي)",
    "Kuwait Labour Law end-of-service, wage protection files and overtime "
    "rates":
        "نهاية الخدمة وملفات حماية الأجور وأسعار العمل الإضافي بقانون العمل "
        "الكويتي",
    "Kuwait Payroll": "رواتب الكويت",
    "Employee Contract": "عقد الموظف",
    "Pay Run": "دفعة رواتب",
    "Time Type": "نوع الوقت",
    "Kuwait Payroll Officer": "مسؤول رواتب",
    "Kuwait Payroll Manager": "مدير رواتب",
    "Kuwait WPS / Bank Salary File": "ملف حماية الأجور / تحويل الرواتب",
    "Construction - Tender and Bid Management": "أليسا - إدارة المناقصات والعطاءات",
    "Kuwait tenders, bid opening results and submission documents":
        "مناقصات الكويت ومحاضر فتح المظاريف ومستندات التقديم",
    "Construction - Tender Bonds": "أليسا - الكفالات الابتدائية",
    "The tender bond gates the submission and follows the award":
        "الكفالة الابتدائية تحكم التقديم وتتبع الترسية",
    "Construction Tender": "مناقصة إنشاءات",
    "Tender Bid Opening Result": "نتيجة فتح مظروف",
    "Tender Submission Document": "مستند تقديم مناقصة",
    "Tenders": "المناقصات",
    "Keep the Tender Register": "حفظ سجل المناقصات",
    "Submit and Decide Tenders": "تقديم المناقصات والبتّ فيها",
    "Records tenders, chases the submission\n                documents, and "
    "writes down the bid opening.":
        "يسجّل المناقصات، ويتابع مستندات التقديم، ويكتب محضر فتح المظاريف.",
    "Submits the bid, and records the award or\n                the loss.":
        "يقدّم العطاء، ويسجّل الترسية أو الخسارة.",
    "Tenders: chase closing dates and bid validity":
        "المناقصات: متابعة مواعيد الإغلاق وسريان العطاءات",
    "Kuwait - Chart Cost Elements":
        "أليسا - عناصر التكلفة في الدليل الكويتي",
    "Maps the Kuwaiti chart's nine direct-cost accounts to the cost "
    "elements a node reports":
        "يربط حسابات التكلفة المباشرة التسعة في الدليل الكويتي بعناصر "
        "التكلفة التي تُقرأ على عقدة التكلفة",
    "Cost Element Account": "حساب عنصر تكلفة",
    "Construction - Equipment Costing": "أليسا - تكاليف المعدات",
    "Fleet and hired plant, costed by the day against a cost node":
        "المعدات المملوكة والمستأجرة، محمَّلةً على عقدة التكلفة",
    "Construction Equipment": "معدات الإنشاء",
    "Daily Equipment Deployment Sheet": "كشف تشغيل المعدات اليومي",
    "Daily Equipment Deployment Line": "سطر كشف تشغيل المعدات",
    "Site Equipment": "معدات الموقع",
    "Record Equipment Deployment": "تسجيل تشغيل المعدات",
    "Manage Equipment and Rates": "إدارة المعدات وأسعارها",
    "Writes the daily deployment sheet. Records\n                what worked "
    "where; does not set what it costs.":
        "يكتب كشف التشغيل اليومي: ما عمل وأين. ولا يضع سعره.",
    "Keeps the register and its rates, and\n                confirms or "
    "cancels a sheet - which is what puts plant cost\n                on the "
    "job and takes it off again.":
        "يحفظ السجل وأسعاره، ويعتمد الكشف أو يلغيه، وهو ما يُحمّل تكلفة "
        "المعدات على العمل ويرفعها عنه.",
    # A plant code, the same in every language; listed so the coverage line
    # counts it as settled rather than as work left undone.
    "EXC-02": "EXC-02",
    "Construction - Bank Guarantees, Bonds and Project Insurance":
        "أليسا - خطابات الضمان والكفالات وتأمين المشاريع",
    "Letters of guarantee, cash margins and CAR policies on a Kuwaiti "
    "construction contract":
        "خطابات الضمان والهوامش النقدية ووثائق التأمين الشامل للمقاولين على "
        "عقد مقاولات كويتي",
    "Construction - Guarantees Block Project Closure":
        "أليسا - الكفالات تمنع إقفال المشروع",
    "A project's books do not close over a bank guarantee still in force":
        "دفاتر المشروع لا تُقفل على كفالة بنكية ما زالت سارية",
    "Bank Guarantee / Letter of Guarantee": "كفالة بنكية / خطاب ضمان",
    "Project Insurance Policy": "وثيقة تأمين مشروع",
    "Bank Guarantees and Insurance": "الكفالات البنكية والتأمين",
    "Record Guarantees and Policies": "تسجيل الكفالات والوثائق",
    "Release and Liquidate Guarantees": "الإفراج عن الكفالات ومصادرتها",
    "Files the letter and the policy, and keeps\n                the dates "
    "current.":
        "يحفظ خطاب الضمان ووثيقة التأمين ويُحدّث تواريخهما.",
    "Puts a guarantee into force, releases it\n                and records a "
    "liquidation.":
        "يُقرّ سريان الكفالة ويُفرج عنها ويسجّل مصادرتها.",
    "Bonds: expire and chase bank guarantees":
        "الكفالات: إقفال المنتهية ومتابعة المقاربة",
    "Bonds: expire and chase insurance policies":
        "التأمين: إقفال المنتهية ومتابعة المقاربة",
    "Report Action": "إجراء طباعة",
    "Kuwait Overtime Type": "فئة عمل إضافي",
    "Kuwait Overtime Band": "شريحة عمل إضافي",
    "Construction - Site Overtime at the Labour Law Rate":
        "أليسا - العمل الإضافي بالموقع بسعر قانون العمل",
    "Prices a crew sheet's overtime hours at Article 64's rates":
        "يُسعِّر الساعات الإضافية في كشف العمالة بأسعار المادة 64",
    "End of Service Settlement": "تسوية نهاية الخدمة",
    "Prepares a settlement and generates a wage\n                file. Does "
    "not post the settlement entry.":
        "يُعدّ التسوية ويُنشئ ملف الأجور. ولا يُرحّل قيد التسوية.",
    "Posts the end-of-service entry, which is what\n                commits "
    "the company to the amount.":
        "يُرحّل قيد نهاية الخدمة، وهو ما يُلزم الشركة بالمبلغ.",
    "Construction - Site Labour Costing": "تكلفة عمالة الموقع",
    "Site hours reach the cost node they were worked on":
        "ساعات الموقع تصل إلى عقدة التكلفة التي عملت عليها",
    "Site Labour": "عمالة الموقع",
    "Record Site Labour": "تسجيل عمالة الموقع",
    "Manage Site Labour": "إدارة عمالة الموقع",
    "Daily Site Labour Sheet": "كشف عمالة الموقع اليومي",
    "Daily Site Labour Line": "سطر كشف عمالة الموقع",
    "Writes the daily crew sheet. Records hours;\n                does not set "
    "what an hour costs.":
        "يكتب كشف العمالة اليومي. يسجّل الساعات، ولا يحدّد سعر الساعة.",
    "Confirms and cancels a crew sheet, which is\n                what puts "
    "labour cost on the job and takes it off again.":
        "يعتمد الكشف ويلغيه، وهو ما يضع تكلفة العمالة على العمل ويرفعها عنه.",
    "Employee": "العامل",
    "Timesheet Count": "عدد سطور الجدول الزمني",
    "Construction - Estimate to Contract Schedule": "من التقدير إلى جدول العقد",
    "Construction - Estimate to Subcontract": "من التقدير إلى عقد الباطن",
    "Construction - Vendor App Bridge": "جسر تطبيق المقاولات",
    "Kuwait - Villa Quotation Templates": "قوالب عروض الفلل - الكويت",
    "Construction - Owner Materials": "مواد المالك",
    "Construction - Purchase Selection": "اختيار عروض الشراء",
    "Kuwait - Contracting Chart of Accounts": "الكويت - دليل حسابات المقاولات",
    "MOCI Audit Pack": "حزمة تدقيق وزارة التجارة",
    "Audit Pack": "حزمة التدقيق",
    "Audit Pack Cover": "غلاف حزمة التدقيق",
    "'Audit Pack Cover'": "'غلاف حزمة التدقيق'",
    "Audit Trail": "مسار التدقيق",
    "Include audit trail": "أدرج مسار التدقيق",
    "Include general ledger detail": "أدرج تفصيل دفتر الأستاذ",

    # money and accounting
    "Account": "الحساب",
    "Account Chart Template": "قالب دليل الحسابات",
    "Accumulated Depreciation": "مجمع الإهلاك",
    "Acquired": "مُقتنى",
    "Actual": "الفعلي",
    "Actual (incl. children)": "الفعلي (مع الفروع)",
    "Actual (this node)": "الفعلي (هذه العقدة)",
    "Amount Total": "إجمالي القيمة",
    "AP Ageing": "أعمار الدائنين",
    "AR Ageing": "أعمار المدينين",
    "Asset": "أصل",
    "Fixed Assets": "الأصول الثابتة",
    "Net Book Value": "القيمة الدفترية الصافية",
    "Balance": "الرصيد",
    "Base": "الأساس",
    "Basis": "الأساس",
    "Credit": "دائن",
    "Debit": "مدين",
    "Debits less credits (must be nil)": "المدين ناقص الدائن (يجب أن يكون صفراً)",
    "Currency": "العملة",
    "General Ledger": "دفتر الأستاذ العام",
    "Journal": "اليومية",
    "Journal Entries": "قيود اليومية",
    "Journal Entry": "قيد يومية",
    "Journal Item": "بند قيد",
    "Move": "القيد",
    "Counterpart analysis": "تحليل الطرف المقابل",
    "From accounts": "من الحسابات",
    "Financial Position": "المركز المالي",
    "Net": "الصافي",
    "Deductions": "الخصومات",
    "Outstanding": "المتبقي",
    "Opening": "افتتاحي",
    "Opening balance": "الرصيد الافتتاحي",
    "Closing": "ختامي",
    "Closing balance": "الرصيد الختامي",
    "Cumulative": "تراكمي",
    "Cumulative Amount": "القيمة التراكمية",
    "Cumulative Qty": "الكمية التراكمية",
    "Cumulative Work": "الأعمال التراكمية",
    "Cumulative<br/>التراكمية": "التراكمية",
    "Description<br/>الوصف": "الوصف",
    "Item<br/>البند": "البند",
    "<strong>Basis / الأساس</strong>": "<strong>الأساس</strong>",
    "<strong>Company / الشركة</strong>": "<strong>الشركة</strong>",
    "<strong>Currency / العملة</strong>": "<strong>العملة</strong>",
    "<span class=\"o_stat_text\">Costs</span>":
        "<span class=\"o_stat_text\">التكاليف</span>",

    # the cost hierarchy
    "Cost Hierarchy": "التسلسل التكلفي",
    "Cost Node": "عقدة تكلفة",
    "Cost Nodes": "عقد التكلفة",
    "Cost Node Actuals": "الفعلي على عقدة التكلفة",
    "Cost Node Budget Line": "سطر ميزانية عقدة التكلفة",
    "Cost Node Distribution Mixin": "خليط توزيع عقد التكلفة",
    "Cost Account": "حساب التكلفة",
    "Cost Type": "نوع التكلفة",
    "Cost to cost": "تكلفة إلى تكلفة",
    "Node": "العقدة",
    "Node Actual": "الفعلي على العقدة",
    "Node Budget": "ميزانية العقدة",
    "Node Budgets": "ميزانيات العقد",
    "Node Type": "نوع العقدة",
    "Add Child Node": "إضافة عقدة فرعية",
    "New node under %s": "عقدة جديدة تحت %s",
    "A cost node cannot be its own ancestor.":
        "عقدة التكلفة لا تكون سلفاً لنفسها.",
    "Children": "الفروع",
    "Child Count": "عدد الفروع",
    "Parent": "الأصل",
    "Parent Path": "مسار الأصل",
    "Building": "المبنى",
    "Buildings & Zones": "المباني والمحاور",
    "Floor": "الطابق",
    "Infrastructure": "البنية التحتية",
    "Manage Hierarchy and Budgets": "إدارة التسلسل والميزانيات",
    "Booked against this node and this account.":
        "مسجّل على هذه العقدة وهذا الحساب.",
    "Costs of what is ordered land here.": "تكاليف ما يُطلب تسقط هنا.",
    "Costs on %s": "تكاليف %s",
    "Budget": "الميزانية",
    "Budget (incl. children)": "الميزانية (مع الفروع)",
    "Budget (this node)": "الميزانية (هذه العقدة)",
    "Budget Line": "سطر ميزانية",
    "Budget Lines": "سطور الميزانية",
    "Budget Version": "إصدار الميزانية",
    "Budget vs Actual": "الميزانية مقابل الفعلي",
    "A budget cannot be negative.": "الميزانية لا تكون سالبة.",
    "Approve Project Budgets": "اعتماد ميزانيات المشاريع",
    "Over Budget": "تجاوز الميزانية",
    "Comparison": "المقارنة",
    "Margin": "الهامش",
    "Margin Percent": "نسبة الهامش",
    "Estimated Cost": "التكلفة المقدّرة",

    # overheads and petty cash
    "Overhead": "المصاريف غير المباشرة",
    "Overhead Allocation": "توزيع المصاريف غير المباشرة",
    "Overhead Allocation Line": "سطر توزيع المصاريف",
    "Overhead Allocation Run": "دورة توزيع المصاريف",
    "Overhead Allocations": "توزيعات المصاريف",
    "Overhead Cost Pool": "مجمع مصاريف غير مباشرة",
    "Allocated Overhead": "المصاريف الموزّعة",
    "Cost Pools": "مجمعات التكلفة",
    "Allocate %": "نسبة التوزيع",
    "Allocated": "موزّع",
    "Allocation": "التوزيع",
    "Allocations": "التوزيعات",
    "Driver": "محرّك التوزيع",
    "Driver Base": "أساس المحرّك",
    "Equal split": "تقسيم متساوٍ",
    "Manual Weight": "وزن يدوي",
    "Manual weights": "أوزان يدوية",
    "Headcount (from timesheets)": "عدد العاملين (من الجداول الزمنية)",
    "How the pool is spread across projects.":
        "كيف يُوزّع المجمع على المشاريع.",
    "%(pool)s to %(project)s": "%(pool)s إلى %(project)s",
    "%s allocated to projects": "%s موزّعة على المشاريع",
    "Charge Projects To": "تحميل المشاريع على",
    "Charged To": "محمّل على",
    "Direct": "مباشر",
    "A pool code must be unique per company.":
        "رمز المجمع يجب أن يكون فريداً في الشركة.",
    "Compute": "احسب",
    "Computed": "محسوب",
    "Compute the run before reviewing it.": "احسب الدورة قبل مراجعتها.",
    "Only a draft run can be recomputed.":
        "الدورة المسوّدة فقط يمكن إعادة حسابها.",
    "Only an approved run can be posted.":
        "الدورة المعتمدة فقط يمكن ترحيلها.",
    "Custodian": "أمين الصندوق",
    "Custodies": "الأمانات",
    "Close Custody": "إغلاق الأمانة",
    "Cash Movement": "حركة نقدية",
    "Cash still in the custodian's hands.": "النقد الباقي بيد الأمين.",
    "Money handed back rather than advanced.": "مال مرتجع لا مصروف.",
    "Float Limit": "حد العهدة",
    "Funded From": "ممول من",
    "Funded Total": "إجمالي التمويل",
    "Funding": "التمويل",
    "Paid From": "مدفوع من",
    "Only a draft movement can be posted.":
        "الحركة المسوّدة فقط يمكن ترحيلها.",
    "Only a draft voucher can be settled.":
        "السند المسوّد فقط يمكن تسويته.",
    "Only a settled voucher can be un-settled.":
        "السند المسوّى فقط يمكن فك تسويته.",

    # drawings
    "Drawing": "المخطط",
    "Drawing Register": "سجل المخططات",
    "Drawing Register Entry": "سجل مخطط",
    "Drawing Register Export": "تصدير سجل المخططات",
    "Drawing Discipline": "تخصص المخطط",
    "Drawing File": "ملف المخطط",
    "Drawing No.": "رقم المخطط",
    "Drawing Required by a Delivery Stage": "مخطط تطلبه مرحلة تنفيذ",
    "Drawing Requirement Count": "عدد المخططات المطلوبة",
    "Drawing Revision": "إصدار المخطط",
    "Drawing Transmittal": "إحالة مخططات",
    "Drawing Transmittal Line": "سطر إحالة مخططات",
    "Drawing Type": "نوع المخطط",
    "Drawing title": "عنوان المخطط",
    "Drawings Awaited": "مخططات منتظرة",
    "Drawings Required": "المخططات المطلوبة",
    "Drawings not approved": "مخططات غير معتمدة",
    "Drawings this stage requires": "المخططات التي تطلبها هذه المرحلة",
    "Export Drawing Register": "تصدير سجل المخططات",
    "Export Register (Excel)": "تصدير السجل (إكسل)",
    "Export to Excel": "تصدير إلى إكسل",
    "No drawings match those criteria.": "لا مخططات تطابق هذه المعايير.",
    "Disciplines": "التخصصات",
    "Discipline": "التخصص",
    "Architectural": "معماري",
    "Electrical": "كهربائي",
    "Mechanical": "ميكانيكي",
    "HVAC": "تكييف وتهوية",
    "Current Revision": "الإصدار الحالي",
    "New Revision": "إصدار جديد",
    "Next Revision": "الإصدار التالي",
    "First Submitted": "أول إرسال",
    "First Submitted Date": "تاريخ أول إرسال",
    "Overdue Submission": "إرسال متأخر",
    "Overdue submissions only": "المتأخرة فقط",
    "Drawing Register: chase overdue reviews":
        "سجل المخططات: متابعة المراجعات المتأخرة",
    "For Approval": "للاعتماد",
    "For Construction": "للتنفيذ",
    "For Information": "للعلم",
    "For Record": "للحفظ",
    "Issued for Construction": "صادر للتنفيذ",
    "Issued To": "صادر إلى",
    "Design development": "تطوير التصميم",
    "Only a draft revision can be submitted.":
        "الإصدار المسوّد فقط يمكن رفعه.",
    "Only a draft transmittal can be sent.":
        "الإحالة المسوّدة فقط يمكن إرسالها.",
    "Copies": "النسخ",
    "Caption": "التسمية",
    "Index": "الفهرس",
    "Contents": "المحتويات",

    # material requests and purchasing
    "Material": "المادة",
    "Materials": "المواد",
    "Material Request": "طلب مواد",
    "Material Request Line": "سطر طلب مواد",
    "Material Requests": "طلبات المواد",
    "My Requests": "طلباتي",
    "Material Requests: chase overdue requests":
        "طلبات المواد: متابعة الطلبات المتأخرة",
    "Add at least one material line.": "أضف سطر مواد واحداً على الأقل.",
    "Approve (Engineer)": "اعتماد (المهندس)",
    "Approve (Procurement)": "اعتماد (المشتريات)",
    "Engineer": "المهندس",
    "Engineer Approval": "اعتماد المهندس",
    "First approval level.": "أول مستوى اعتماد.",
    "Approvals": "الاعتمادات",
    "Awaiting Approval": "بانتظار الاعتماد",
    "Approved, Not Ordered": "معتمد وغير مطلوب",
    "Approved on": "تاريخ الاعتماد",
    "Create RFQ": "إنشاء طلب عرض سعر",
    "Create RFQ from Material Request": "طلب عرض سعر من طلب المواد",
    "Create Request for Quotation": "إنشاء طلب عرض سعر",
    "Order Now": "اطلب الآن",
    "Ordered": "مطلوب",
    "Not Ordered": "غير مطلوب",
    "Fully Ordered": "مطلوب بالكامل",
    "Partially Ordered": "مطلوب جزئياً",
    "Fully Received": "مستلم بالكامل",
    "Partially Received": "مستلم جزئياً",
    "Partially Served": "ملبّى جزئياً",
    "Fulfilment": "التلبية",
    "Fulfilment Status": "حالة التلبية",
    "Nothing left to order on %s.": "لا شيء بقي ليُطلب على %s.",
    "Nothing outstanding.": "لا شيء متبقٍ.",
    "Ordered, not received": "مطلوب وغير مستلم",
    "Invoiced by vendors": "مفوتر من المورّدين",
    "Default Vendor": "المورّد الافتراضي",
    "Alternative Count": "عدد العروض البديلة",
    "Choose This Quotation": "اختر هذا العرض",
    "Chosen by": "اختارها",
    "Chosen on": "تاريخ الاختيار",
    "Deliver To": "التسليم إلى",
    "Date Request": "تاريخ الطلب",
    "Date Required": "التاريخ المطلوب",
    "Only a draft request can be submitted.":
        "الطلب المسوّد فقط يمكن رفعه.",

    # client material
    "Client Material": "مواد المالك",
    "Client Materials": "مواد المالك",
    "Client material": "مواد المالك",
    "Client Material Store": "مخزن مواد المالك",
    "Client material - %s": "مواد المالك - %s",
    "Create the Client Material Store": "إنشاء مخزن مواد المالك",
    "Authorise Client Material Transfers": "تصريح تحويل مواد المالك",
    "Material Owner": "مالك المواد",
    "Materials On Site": "مواد بالموقع",
    "Materials on Site": "مواد بالموقع",
    "Materials Off Site": "مواد خارج الموقع",
    "Materials on site cannot be negative.": "المواد بالموقع لا تكون سالبة.",

    # the cycle, the board and the schedule
    "Cycle": "الدورة",
    "Cycle Stage": "مرحلة الدورة",
    "Cycle name": "اسم الدورة",
    "Default cycle": "الدورة الافتراضية",
    "Delivery Cycle": "دورة التنفيذ",
    "Delivery Cycle Stage": "مرحلة دورة التنفيذ",
    "Delivery Plan Written": "خطة التنفيذ مكتوبة",
    "Delivery Stage": "مرحلة التنفيذ",
    "Opportunity's Cycle": "دورة الفرصة",
    "Payment Stage": "مرحلة دفع",
    "Payment %": "نسبة الدفعة",
    "Mark Stage Reached": "تأشير بلوغ المرحلة",
    "One check per line": "فحص واحد في كل سطر",
    "Open checks": "فحوص مفتوحة",
    "On the board": "على اللوح",
    "Item of Work": "بند عمل",
    "Items on the schedule": "بنود الجدول",
    "Executed to date": "المنفَّذ حتى تاريخه",
    "Measurement": "القياس",
    "Load Bill of Quantities": "تحميل جدول الكميات",
    "Existing Item": "بند قائم",
    "Contracted rate for the item": "السعر التعاقدي للبند",
    "Contracted rate, not a cost build-up": "سعر تعاقدي، لا تحليل تكلفة",
    "%s - against contracted value": "%s - مقابل القيمة التعاقدية",
    "%s - contracted rate (DEMO)": "%s - السعر التعاقدي (عرض)",
    "%s - site": "%s - الموقع",
    "%s - subtotal": "%s - المجموع الجزئي",
    "Copied from the template %s": "منسوخ من القالب %s",
    "Create the Quotation": "إنشاء عرض السعر",
    "Milestone invoice": "فاتورة مرحلة",
    "Milestones": "المراحل",
    "Manual Progress %": "نسبة الإنجاز اليدوية",
    "Hold on unpaid stages": "التوقف عند المراحل غير المدفوعة",

    # certificates, handover and closure
    "Interim Payment Certificate": "شهادة دفع مرحلية",
    "Payment Certificate": "شهادة دفع",
    "Payment Certificate Line": "سطر شهادة دفع",
    "Customer Advance": "دفعة مقدمة من العميل",
    "Customer Acceptance": "قبول العميل",
    "Is Customer Accepted": "مقبول من العميل",
    "Finance": "المالية",
    "Finance Certification": "تصديق المالية",
    "Held and Advanced": "المحتبس والمقدَّم",
    "Handover": "التسليم",
    "Handover Type": "نوع التسليم",
    "Final handover": "التسليم النهائي",
    "Finally handed over, books open": "مُسلَّم نهائياً والدفاتر مفتوحة",
    "Final account": "الحساب الختامي",
    "Final contract value": "قيمة العقد النهائية",
    "Original contract": "العقد الأصلي",
    "Original contract value": "قيمة العقد الأصلية",
    "Defect": "عيب",
    "Defects liability (months)": "فترة الضمان (أشهر)",
    "Defects liability until": "الضمان حتى",
    "In defects liability until %s": "في فترة الضمان حتى %s",
    "Is Warranty Elapsed": "انتهت فترة الضمان",
    "Financially closed": "مغلق مالياً",
    "Lifecycle": "دورة الحياة",
    "In execution": "قيد التنفيذ",
    "In force": "ساري",
    "In progress": "جارٍ",
    "In Progress": "جارٍ",
    "Finished": "منتهٍ",
    "Not started": "لم يبدأ",
    "Open Snag Count": "عدد الملاحظات المفتوحة",
    "Evidence": "الإثبات",
    "Finding": "الملاحظة",
    "Outcome": "النتيجة",
    "Pass": "ناجح",
    "Passed": "ناجح",
    "Inspected": "مفحوص",
    "Inspected by": "فحصها",
    "Inspection On": "تاريخ الفحص",
    "Is Superseded": "مُستبدل",
    "Critical": "حرج",
    "Normal": "عادي",
    "Instruction reference": "مرجع التوجيه",
    "Entry": "القيد",
    "Entry reference": "مرجع القيد",
    "%s can no longer be rejected.": "%s لم يبق قابلاً للرفض.",
    "Only a draft advance can be posted.":
        "الدفعة المقدمة المسوّدة فقط يمكن ترحيلها.",
    "Only a draft certificate can be re-loaded.":
        "الشهادة المسوّدة فقط يمكن إعادة تحميلها.",
    "Only a draft certificate can be submitted.":
        "الشهادة المسوّدة فقط يمكن رفعها.",
    "Only a draft handover can be inspected.":
        "التسليم المسوّد فقط يمكن فحصه.",
    "Only a draft release can be posted.":
        "فك الاحتباس المسوّد فقط يمكن ترحيله.",
    "Only a draft version can be approved.":
        "الإصدار المسوّد فقط يمكن اعتماده.",
    "No default account on journal %s.": "لا حساب افتراضي على اليومية %s.",
    "No miscellaneous journal found for %s.": "لا يومية متنوعة لـ%s.",
    "No miscellaneous journal found.": "لا يومية متنوعة.",
    "No purchase journal found for %s.": "لا يومية مشتريات لـ%s.",
    "No sales journal found for %s.": "لا يومية مبيعات لـ%s.",
    "No receivable account is set on %s.": "لا حساب مدين محدّد على %s.",

    # the common furniture of every record
    "Name": "الاسم",
    "Description": "الوصف",
    "Document": "المستند",
    "Item": "البند",
    "Label": "التسمية",
    "Line": "السطر",
    "Note": "ملاحظة",
    "Internal": "داخلي",
    "Internal notes": "ملاحظات داخلية",
    "Location": "الموقع",
    "Partner": "الشريك",
    "(no partner)": "(بلا شريك)",
    "Lead": "المهلة",
    "Deadline": "الموعد النهائي",
    "Date Start": "تاريخ البدء",
    "Date End": "تاريخ الانتهاء",
    "Date From": "من تاريخ",
    "Date To": "إلى تاريخ",
    "Effective From": "ساري من",
    "Done": "منجز",
    "Done On": "تاريخ الإنجاز",
    "Open": "مفتوح",
    "Overdue": "متأخر",
    "Not due": "غير مستحق",
    # "New" is deliberately NOT translated: it is a placeholder the code
    # compares a stored name against before drawing a sequence, not a
    # label. Translating it once stopped six flows from ever drawing
    # their number. The code is language-proof now, and this stays out
    # as the second lock on the same door.
    "No": "لا",
    "Yes": "نعم",
    "Mandatory": "إلزامي",
    "Consumed": "مستهلك",
    "Consumed %": "نسبة الاستهلاك",
    "Icon": "الأيقونة",
    "Material Symbols icon e.g. checklist":
        "أيقونة Material Symbols مثل checklist",
    "Leave empty for every project": "اتركه فارغاً ليشمل كل المشاريع",
    "Created by": "أنشأها",
    "Created on": "تاريخ الإنشاء",
    "Last Updated by": "آخر تحديث بواسطة",
    "Last Updated on": "تاريخ آخر تحديث",
    "Last edited by": "آخر تعديل بواسطة",
    "Last edited on": "تاريخ آخر تعديل",
    "Followers": "المتابعون",
    "Followers (Partners)": "المتابعون (الشركاء)",
    "Follows": "يتابع",
    "Followed by": "يتابعه",
    "Is Follower": "متابع",
    "Messages": "الرسائل",
    "Has Message": "يحتوي رسائل",
    "Message Delivery error": "خطأ في تسليم الرسالة",
    "Number of Actions": "عدد الإجراءات",
    "Number of errors": "عدد الأخطاء",
    "Number of messages requiring action": "عدد الرسائل التي تحتاج إجراءً",
    "Number of messages with delivery error": "عدد الرسائل الفاشلة التسليم",
    "My Activity Deadline": "موعد نشاطي النهائي",
    "Next Activity Calendar Event": "حدث التقويم للنشاط التالي",
    "Next Activity Deadline": "موعد النشاط التالي",
    "Next Activity Summary": "ملخص النشاط التالي",
    "Next Activity Type": "نوع النشاط التالي",
    "Icon to indicate an exception activity.": "أيقونة للدلالة على نشاط استثنائي.",
    "ID": "المعرّف",
    "File Data": "بيانات الملف",
    "File Name": "اسم الملف",
    "Date: ______________________": "التاريخ: ______________________",
    "Name: ______________________": "الاسم: ______________________",
    "%(name)s - %(desc)s": "%(name)s - %(desc)s",
    "%(name)s - %(kind)s": "%(name)s - %(kind)s",
}

TERMS.update(MORE)


# ----------------------------------------------------------------------
# Third pass: the money box on the job screen, the stat buttons whose
# labels run over two lines, and the sentences the system shows a person
# when it refuses them. These matter most: a gate nobody can read is a
# gate nobody can satisfy.
# ----------------------------------------------------------------------
GATES = {
    "Recognised revenue": "الإيراد المعترف به",
    "Recognised cost": "التكلفة المعترف بها",
    "Recognised This Period": "المعترف به هذه الفترة",
    "Ordered, not received": "مطلوب وغير مستلم",
    "Received, not invoiced": "مستلم وغير مفوتر",
    "Purchase commitment": "الالتزام الشرائي",
    "Purchase Lines": "سطور الشراء",
    "Purchase Order": "أمر شراء",
    "Purchase Order Count": "عدد أوامر الشراء",
    "Purchase Order Line": "سطر أمر شراء",
    "Purchase Orders": "أوامر الشراء",
    "Purchase Orders for %s": "أوامر الشراء لـ%s",
    "Costs booked to the contract's analytic account.":
        "التكاليف المسجّلة على الحساب التحليلي للعقد.",
    "Costs carrying this analytic account count towards completion.":
        "التكاليف التي تحمل هذا الحساب التحليلي تُحسب في الإنجاز.",
    "Budget less actual. Negative is an overrun.":
        "الميزانية ناقص الفعلي. السالب تجاوز.",

    # stat buttons whose label runs over two lines
    "<span class=\"o_stat_text\">Measure</span>\n"
    "                                <span class=\"o_stat_text\">work</span>":
        "<span class=\"o_stat_text\">قياس</span>\n"
        "                                <span class=\"o_stat_text\">الأعمال</span>",
    "<span class=\"o_stat_text\">Customer</span>\n"
    "                                <span class=\"o_stat_text\">Invoice</span>":
        "<span class=\"o_stat_text\">فاتورة</span>\n"
        "                                <span class=\"o_stat_text\">العميل</span>",
    "<span class=\"o_stat_text\">Closure</span>\n"
    "                        <span class=\"o_stat_text\">File</span>":
        "<span class=\"o_stat_text\">ملف</span>\n"
        "                        <span class=\"o_stat_text\">الإغلاق</span>",
    "<i class=\"oi\" data-icon=\"assignment\" title=\"Measured\" "
    "data-tooltip=\"Built to date\"/>":
        "<i class=\"oi\" data-icon=\"assignment\" title=\"المقيس\" "
        "data-tooltip=\"المنفَّذ حتى تاريخه\"/>",
    "<i class=\"oi\" data-icon=\"check_box_outline_blank\" title=\"Checks\" "
    "data-tooltip=\"Checks not ticked\"/>":
        "<i class=\"oi\" data-icon=\"check_box_outline_blank\" title=\"الفحوص\" "
        "data-tooltip=\"فحوص غير مؤشّرة\"/>",
    "<strong>Approved by / اعتمدها</strong>": "<strong>اعتمدها</strong>",
    "<strong>Prepared by / أعدّها</strong>": "<strong>أعدّها</strong>",

    # the desk's remaining lines
    "%(amount)s of goods are received and not invoiced: the vendor's bill is "
    "outstanding.":
        "%(amount)s مواد مستلمة وغير مفوترة: فاتورة المورّد لم تصل.",
    "%(count)s drawing(s) are not approved, so the work they release cannot "
    "close: %(codes)s":
        "%(count)s مخطط غير معتمد، فالأعمال التي تفرج عنها لا تُغلق: %(codes)s",
    "%(count)s item(s) are measured and no certificate has been raised: "
    "measure one from the board.":
        "%(count)s بند مقيس ولم تُرفع شهادة: اقس واحدة من اللوح.",
    "A material owner is named but no client material store exists: create it "
    "before anything is received.":
        "مالك المواد محدّد ولا يوجد مخزن لمواد المالك: أنشئه قبل استلام أي شيء.",

    # segregation of duties, in the words the person is stopped with
    "%(user)s submitted this certificate and cannot also approve it. Approval "
    "must come from someone else.":
        "%(user)s رفع هذه الشهادة فلا يمكن أن يعتمدها أيضاً. الاعتماد يأتي من "
        "شخص آخر.",
    "%(user)s submitted this variation and cannot also approve it. Approval "
    "comes from somebody else.":
        "%(user)s رفع أمر التغيير هذا فلا يمكن أن يعتمده أيضاً. الاعتماد يأتي "
        "من شخص آخر.",
    "%(user)s raised %(name)s and cannot approve it. Approval must come from "
    "someone else.":
        "%(user)s رفع %(name)s فلا يمكن أن يعتمده. الاعتماد يأتي من شخص آخر.",
    "%(user)s already approved %(name)s at the %(level)s level. Each level "
    "must be a different person.":
        "%(user)s اعتمد %(name)s على مستوى %(level)s. كل مستوى يجب أن يكون "
        "شخصاً مختلفاً.",
    "%(user)s already signed %(name)s as %(level)s. Each stage must be a "
    "different person.":
        "%(user)s وقّع %(name)s بصفة %(level)s. كل مرحلة يجب أن تكون شخصاً "
        "مختلفاً.",
    "%(user)s prepared this run and cannot also review it. Allocation moves "
    "cost between projects, so it needs a second pair of eyes.":
        "%(user)s أعدّ هذه الدورة فلا يمكن أن يراجعها أيضاً. التوزيع ينقل "
        "التكلفة بين المشاريع، فيحتاج عيناً ثانية.",

    # the gates that protect the money
    "Cumulative certified value (%(cum)s) exceeds the contract value "
    "(%(val)s) on %(contract)s.":
        "القيمة المشهودة التراكمية (%(cum)s) تتجاوز قيمة العقد (%(val)s) على "
        "%(contract)s.",
    "Cumulative certified value (%(cum)s) exceeds the subcontract value "
    "(%(val)s).":
        "القيمة المشهودة التراكمية (%(cum)s) تتجاوز قيمة عقد الباطن (%(val)s).",
    "%(item)s: measured %(qty)s against a contract quantity of %(contract)s. "
    "Raise a variation rather than certifying beyond the contract.":
        "%(item)s: المقيس %(qty)s مقابل كمية تعاقدية %(contract)s. ارفع أمر "
        "تغيير بدل الشهادة بما يتجاوز العقد.",
    "%(item)s: measured %(qty)s against a contract quantity of %(max)s. Raise "
    "a variation before over-certifying.":
        "%(item)s: المقيس %(qty)s مقابل كمية تعاقدية %(max)s. ارفع أمر تغيير "
        "قبل الشهادة بالزيادة.",
    "%(item)s: measured %(qty)s, but only %(ok)s may be certified - "
    "%(blocked)s is held by %(reasons)s.":
        "%(item)s: المقيس %(qty)s، والمسموح الشهادة به %(ok)s فقط - %(blocked)s "
        "محجوزة بسبب %(reasons)s.",
    "%(item)s: %(qty)s is less than the %(prev)s already certified. An "
    "ordinary certificate cannot go backwards: raise a correction "
    "certificate, which credits the difference and leaves the posted one "
    "untouched.":
        "%(item)s: %(qty)s أقل من %(prev)s المشهود سابقاً. الشهادة العادية لا "
        "ترجع للخلف: ارفع شهادة تصحيح، تُقيّد الفرق دائناً وتترك المرحّلة كما هي.",
    "%(item)s has %(certified)s certified, so the contract cannot be cut to "
    "%(remaining)s. Work that was measured and paid for is not omitted: a "
    "correction certificate reduces a measure.":
        "%(item)s مشهود منه %(certified)s، فلا يمكن تخفيض العقد إلى "
        "%(remaining)s. العمل المقيس والمدفوع لا يُحذف: شهادة التصحيح هي التي "
        "تخفّض القياس.",
    "%(name)s now certifies %(gross)s: the work it measures has been "
    "certified by another certificate since it was prepared. Re-measure it, "
    "or raise a correction.":
        "%(name)s تشهد الآن بـ%(gross)s: الأعمال التي تقيسها شهدت بها شهادة "
        "أخرى بعد إعدادها. أعد قياسها أو ارفع تصحيحاً.",
    "%(name)s cannot be cancelled: %(later)s %(verb)s posted after it and "
    "%(pronoun)s measure includes it. Cancel %(those)s first, or raise a "
    "correction certificate instead.":
        "%(name)s لا يمكن إلغاؤها: %(later)s رُحّلت بعدها وقياسها يشملها. ألغِ "
        "%(those)s أولاً، أو ارفع شهادة تصحيح بدلاً من ذلك.",
    "A posted certificate cannot be reset to draft; cancel it instead, so its "
    "journal entry is reversed rather than left behind.":
        "الشهادة المرحّلة لا تُعاد إلى مسوّدة؛ ألغها بدلاً من ذلك، فيُعكس قيدها "
        "ولا يُترك خلفها.",
    "%(amount)s of advance has already been recovered on certificates. Cancel "
    "those first.":
        "%(amount)s من الدفعة المقدمة مُسترد على شهادات. ألغها أولاً.",

    # the gates that protect the work
    "%(task)s: %(done)s built against %(agreed)s agreed. Extra work goes "
    "through a variation, which raises the item, not through measuring past "
    "it.":
        "%(task)s: المنفَّذ %(done)s مقابل %(agreed)s متفق عليه. العمل الزائد "
        "يمر بأمر تغيير يرفع البند، لا بقياس يتجاوزه.",
    "%(task)s is the work order for this phase, not work in it. The phase is "
    "reached by the items underneath it: mark those, and the stage is "
    "certified once, from what was measured.":
        "%(task)s هو أمر العمل لهذه المرحلة، لا عمل داخلها. المرحلة تُبلغ "
        "ببنودها التي تحتها: أشّرها، وتُشهد المرحلة مرة واحدة من المقيس.",
    "%(task)s cannot be finished yet: %(open)s of %(total)s checks are not "
    "ticked.\n\n%(detail)s":
        "%(task)s لا يمكن إنهاؤها بعد: %(open)s من %(total)s فحصاً غير "
        "مؤشّر.\n\n%(detail)s",
    "%(task)s is in %(stage)s, and %(count)s drawing(s) for that stage are "
    "not approved yet:\n\n%(detail)s\n\nThe work was never released to be "
    "built.":
        "%(task)s في %(stage)s، و%(count)s مخطط لهذه المرحلة غير معتمد "
        "بعد:\n\n%(detail)s\n\nالأعمال لم تُفرج للتنفيذ.",
    "%(stage)s cannot be reached while an earlier stage is unpaid:\n"
    "%(list)s\n\nRegister the payment, or lift the hold on the cycle.":
        "%(stage)s لا تُبلغ ومرحلة سابقة غير مدفوعة:\n%(list)s\n\nسجّل الدفعة، "
        "أو ارفع التوقف عن الدورة.",
    "A stage cannot be finished while an earlier stage's bill is unpaid, so "
    "the site cannot work ahead of the money.":
        "المرحلة لا تُنهى وفاتورة مرحلة سابقة غير مدفوعة، فلا يسبق الموقع المال.",
    "%(name)s certifies work that inspection is holding:\n\n%(problems)s\n\n"
    "The quantity that passed may be certified; raise a re-inspection, or an "
    "approved waiver, for the rest.":
        "%(name)s تشهد بأعمال يحجزها الفحص:\n\n%(problems)s\n\nالكمية الناجحة "
        "يمكن الشهادة بها؛ ارفع إعادة فحص أو تجاوزاً معتمداً للباقي.",
    "%(item)s carries %(contract)s in the contract, so an inspection cannot "
    "cover %(qty)s of it.":
        "%(item)s يحمل %(contract)s في العقد، فلا يغطي الفحص %(qty)s منه.",
    "%(item)s carries %(contract)s and %(covered)s is already under "
    "inspection, so %(qty)s more would cover the same work twice. Re-inspect "
    "the existing record instead of raising another.":
        "%(item)s يحمل %(contract)s و%(covered)s تحت الفحص بالفعل، فـ%(qty)s "
        "إضافية تغطي العمل نفسه مرتين. أعد فحص السجل القائم بدل رفع غيره.",
    "%(name)s re-inspects %(orig)s, so it cannot cover %(qty)s. Work that was "
    "never inspected is not released by looking again at work that was: raise "
    "its own inspection.":
        "%(name)s يعيد فحص %(orig)s، فلا يغطي %(qty)s. العمل الذي لم يُفحص لا "
        "يُفرج عنه بإعادة النظر في عمل فُحص: ارفع له فحصاً خاصاً.",
    "%(name)s was already recorded as %(state)s. A finding is not edited: "
    "raise a re-inspection.":
        "%(name)s سُجّل بالفعل كـ%(state)s. الملاحظة لا تُعدّل: ارفع إعادة فحص.",
    "A finding answered by a later inspection no longer holds the quantity: "
    "the later one does.":
        "الملاحظة التي أجابها فحص لاحق لا تحجز الكمية: اللاحق هو الذي يحجزها.",
    "A mandatory inspection blocks its quantity until it passes. An optional "
    "one records a finding without holding payment.":
        "الفحص الإلزامي يحجز كميته حتى ينجح. والاختياري يسجّل ملاحظة دون حجز "
        "الدفع.",
    "A mandatory drawing holds its stage until it comes back approved. An "
    "information drawing does not.":
        "المخطط الإلزامي يحجز مرحلته حتى يعود معتمداً. ومخطط العلم لا يحجز.",

    # handover, retention and closure
    "%(name)s has %(count)s open snag(s). Close them, or waive them with a "
    "reason, before the works are taken over.":
        "%(name)s عليه %(count)s ملاحظة مفتوحة. أغلقها أو تجاوزها بسبب مكتوب "
        "قبل تسلّم الأعمال.",
    "%(contract)s was never taken over, so the defects period has not started "
    "and the retention is not due. Raise the provisional handover first.":
        "%(contract)s لم يُتسلَّم، فلم تبدأ فترة الضمان والمحتبس غير مستحق. ارفع "
        "التسليم الأولي أولاً.",
    "%(other)s already took the works over provisionally. The second handover "
    "is the final one.":
        "%(other)s تسلّم الأعمال أولياً بالفعل. التسليم الثاني هو النهائي.",
    "%(name)s cannot be closed:\n\n%(blockers)s\n\nA closed project that "
    "still owes or is owed money is a report that lies.":
        "%(name)s لا يمكن إغلاقه:\n\n%(blockers)s\n\nمشروع مغلق وعليه أو له مال "
        "هو تقرير يكذب.",
    "A project can have only one budget version in force.":
        "للمشروع إصدار ميزانية ساري واحد فقط.",
    "%(name)s cannot go from %(old)s to %(new)s. An approved budget is not "
    "un-approved: approve a new version instead.":
        "%(name)s لا ينتقل من %(old)s إلى %(new)s. الميزانية المعتمدة لا يُلغى "
        "اعتمادها: اعتمد إصداراً جديداً.",
    "%s was approved and cannot be deleted. It is the record of what was "
    "agreed.":
        "%s معتمد ولا يمكن حذفه. هو سجل ما اتُّفق عليه.",
    "%s was approved, so no line can be added to it.":
        "%s معتمد، فلا يُضاف إليه سطر.",
    "%s was approved, so no line can be added to it. Approve a new version "
    "instead.":
        "%s معتمد، فلا يُضاف إليه سطر. اعتمد إصداراً جديداً.",
    "%s has no budget lines, so there is nothing to approve.":
        "%s بلا سطور ميزانية، فلا شيء يُعتمد.",
    "%s is in force. Approve a new version instead of cancelling this one.":
        "%s ساري. اعتمد إصداراً جديداً بدل إلغائه.",
    "%s already carries cost and cannot be deleted. Archive it instead.":
        "%s يحمل تكلفة بالفعل ولا يمكن حذفه. أرشفه بدلاً من ذلك.",
    "%s is a payment stage, so it needs a percentage: reaching it would "
    "otherwise certify nothing.":
        "%s مرحلة دفع، فتحتاج نسبة: وإلا فبلوغها لا يشهد بشيء.",

    # the contract's own door
    "%(order)s has no record of the customer accepting it. Confirming an "
    "order is something we do; accepting it is something they do. Record the "
    "signature, or the letter or email they accepted on, before opening a "
    "contract.":
        "%(order)s لا يحمل سجلاً بقبول العميل له. تأكيد الأمر شيء نفعله نحن، "
        "وقبوله شيء يفعلونه هم. سجّل التوقيع أو الخطاب أو البريد الذي قبلوا "
        "عليه قبل فتح عقد.",
    "%(order)s already has the contract %(contract)s. A second contract from "
    "one accepted quotation would bill the customer twice for the same work.":
        "%(order)s له العقد %(contract)s بالفعل. عقد ثانٍ من عرض سعر مقبول واحد "
        "يفاتر العميل مرتين على العمل نفسه.",
    "%s is already agreed, so its terms cannot be changed here. A change to "
    "an agreed contract needs its own approved route.":
        "%s متفق عليه، فلا تُغيّر شروطه هنا. تغيير عقد متفق عليه يحتاج مساره "
        "المعتمد.",
    "%s has been accepted by the customer. A revision after acceptance is a "
    "change to the contract, not to the quotation.":
        "%s قبِله العميل. التعديل بعد القبول تغيير على العقد، لا على عرض السعر.",
    "%s is approved and part of the contract. Raise another variation to undo "
    "it: the history stays.":
        "%s معتمد وجزء من العقد. ارفع أمر تغيير آخر لعكسه: التاريخ يبقى.",
    "An acceptance that is not a signature needs its reference - the letter, "
    "email or order number it came on.":
        "القبول غير الموقَّع يحتاج مرجعه - الخطاب أو البريد أو رقم الأمر الذي "
        "جاء عليه.",
    "Customer acceptance recorded: %(mode)s, reference %(ref)s.":
        "سُجّل قبول العميل: %(mode)s، المرجع %(ref)s.",

    # purchasing and client material
    "%(name)s is one of %(count)s quotations being compared and none has been "
    "chosen yet. Record the choice and its reason first; confirming is a "
    "separate step.":
        "%(name)s واحد من %(count)s عرضاً تُقارن ولم يُختر أي منها بعد. سجّل "
        "الاختيار وسببه أولاً؛ والتأكيد خطوة منفصلة.",
    "%s has nothing to compare against. A choice between one quotation and "
    "nothing is not a comparison: create the alternatives first.":
        "%s لا شيء يُقارن به. الاختيار بين عرض واحد ولا شيء ليس مقارنة: أنشئ "
        "البدائل أولاً.",
    "%(name)s was already chosen by %(user)s on %(when)s. A decision that was "
    "made is not made again quietly: if the choice has changed, say so in the "
    "chatter and record the new comparison.":
        "%(name)s اختاره %(user)s في %(when)s. القرار المتخذ لا يُتخذ ثانية "
        "بصمت: إن تغيّر الاختيار فقله في المحادثة وسجّل المقارنة الجديدة.",
    "%(qty)s of %(product)s belongs to %(owner)s and was free-issued to "
    "%(source)s. Moving it to %(dest)s needs an authorised transfer: the "
    "client gave it for their own job.":
        "%(qty)s من %(product)s تملكها %(owner)s وسُلّمت مجاناً لـ%(source)s. "
        "نقلها إلى %(dest)s يحتاج تحويلاً مصرّحاً: العميل أعطاها لوظيفته.",
    "An authorised transfer of client material says why.":
        "تحويل مواد المالك المصرّح يذكر السبب.",
    "%(name)s is already on a confirmed purchase order (%(orders)s). Cancel "
    "the order first.":
        "%(name)s على أمر شراء مؤكد بالفعل (%(orders)s). ألغِ الأمر أولاً.",
}

TERMS.update(GATES)


# ----------------------------------------------------------------------
# Fourth pass: the rest of the labels, states, columns and short helps,
# across every module. Strings that are already Arabic in the source map
# to themselves, so the coverage figure counts them as done rather than
# leaving them to look untranslated.
# ----------------------------------------------------------------------
LABELS = {
    # certificates and billing
    "Payment certificate": "شهادة دفع مرحلية",
    "Payment certificate %(name)s - %(project)s":
        "شهادة دفع %(name)s - %(project)s",
    "Payment stages raise payment certificates":
        "مراحل الدفع ترفع شهادات دفع",
    "Payment stages total %": "إجمالي نسب مراحل الدفع",
    "Payments": "الدفعات",
    "Percentage of Completion": "نسبة الإنجاز",
    "Period": "الفترة",
    "Period Amount": "قيمة الفترة",
    "Previous Qty": "الكمية السابقة",
    "Previous<br/>السابقة": "السابقة",
    "This Period<br/>الحالية": "الحالية",
    "Rate<br/>السعر": "السعر",
    "Unit<br/>الوحدة": "الوحدة",
    "Previously Recognised": "المعترف به سابقاً",
    "Prepare Certificates": "إعداد الشهادات",
    "Prepared By": "أعدّها",
    "Prepared by": "أعدّها",
    "Only an approved certificate can be posted.":
        "الشهادة المعتمدة فقط يمكن ترحيلها.",
    "Only a draft change order can be submitted.":
        "أمر التغيير المسوّد فقط يمكن رفعه.",
    "Only a sent transmittal can be acknowledged.":
        "الإحالة المرسلة فقط يمكن إقرار استلامها.",
    "Posting Date": "تاريخ الترحيل",
    "Post": "ترحيل",
    "Posted journal items only": "البنود المرحّلة فقط",
    "Position": "الموقف",
    "Profit or Loss": "الأرباح والخسائر",
    "Result for the period": "نتيجة الفترة",
    "Trial Balance": "ميزان المراجعة",
    "Revenue (IFRS 15)": "الإيراد (المعيار ١٥)",
    "Revenue Earned": "الإيراد المستحق",
    "Revenue Recognised": "الإيراد المعترف به",
    "Revenue To Recognise": "الإيراد الواجب الاعتراف به",
    "Revenue recognised but not yet certified.":
        "إيراد معترف به ولم يُشهد به بعد.",
    "Recognition": "الاعتراف",
    "Recompute": "إعادة الحساب",
    "Reversal of %s": "عكس %s",
    "Retention %": "نسبة المحتبس",
    "Retention Held": "المحتبس المحتجز",
    "Retention Outstanding": "المحتبس المتبقي",
    "Retention Payable": "محتبس دائن",
    "Retention Payable - Subcontractors": "محتبس دائن - مقاولو الباطن",
    "Retention Receivable": "محتبس مدين",
    "Retention Release": "فك احتباس",
    "Retention Released": "المحتبس المفكوك",
    "Still Held": "ما زال محتجزاً",
    "retention of %(amount)s is still held":
        "محتبس بقيمة %(amount)s ما زال محتجزاً",
    "Remaining Amount": "القيمة المتبقية",
    "Remaining Qty": "الكمية المتبقية",
    "Work This Period": "أعمال الفترة",
    "Work this period / أعمال الفترة": "أعمال الفترة",
    "Materials on site / مواد بالموقع": "مواد بالموقع",
    "Tax": "الضريبة",
    "VAT": "ضريبة القيمة المضافة",
    "Total": "الإجمالي",
    "Unit Price": "سعر الوحدة",
    "Quantity": "الكمية",
    "Rate": "السعر",
    "Section": "القسم",
    "Sheet": "الورقة",
    "Scale": "المقياس",
    "Sequence": "الترتيب",
    "Priority": "الأولوية",
    "Print": "طباعة",
    "Send": "إرسال",
    "Sent": "مرسلة",
    "Type": "النوع",
    "Title": "العنوان",
    "When": "متى",
    "Where": "أين",
    "Reason": "السبب",
    "Terms": "الشروط",
    "Start": "البدء",
    "Stage": "المرحلة",
    "Stages": "المراحل",
    "Stage Count": "عدد المراحل",
    "Stage Reached": "المرحلة مبلوغة",
    "Reach when tasks close": "تُبلغ عند إغلاق المهام",
    "Phase": "المرحلة",
    "Planned": "مخطط",
    "Running": "جارٍ",
    "Unscheduled": "غير مجدول",
    "Status Board": "لوحة الحالة",
    "Reporting": "التقارير",
    "Share %": "النسبة",
    "Share of direct cost": "نسبة من التكلفة المباشرة",
    "Share of revenue": "نسبة من الإيراد",
    "Variance": "الفرق",
    "Top Level": "المستوى الأعلى",
    "Use Cost Nodes": "استخدام عقد التكلفة",
    "Project Account": "حساب المشروع",
    "Project Budget Version": "إصدار ميزانية المشروع",
    "Project Control": "ضبط المشروع",
    "Project Control - %s": "ضبط المشروع - %s",
    "Project Cost Node": "عقدة تكلفة المشروع",
    "Project Cost Roll-up": "تجميع تكلفة المشروع",
    "Project Lifecycle": "دورة حياة المشروع",
    "Project Milestone": "مرحلة المشروع",
    "Project: %s": "المشروع: %s",
    "Projects": "المشاريع",
    "Project / Site": "المشروع / الموقع",
    "Site / Area": "الموقع / المنطقة",
    "Zone / Area": "المحور / المنطقة",
    "The project": "المشروع",
    "Where the project stands": "موقف المشروع",
    "Where it stands": "الموقف",
    "What is still open": "ما زال مفتوحاً",
    "What this cycle brings": "ما تأتي به هذه الدورة",
    "Pool": "المجمع",
    "Pool Accounts": "حسابات المجمع",
    "Prepare Allocations": "إعداد التوزيعات",
    "Review and Post Allocations": "مراجعة التوزيعات وترحيلها",
    "Review & Approve": "مراجعة واعتماد",
    "Reviewed By": "راجعها",
    "Reviewed by": "راجعها",
    "%(company)s | %(start)s to %(end)s | %(cur)s":
        "%(company)s | من %(start)s إلى %(end)s | %(cur)s",
    "%(name)s - overhead allocation %(start)s to %(end)s":
        "%(name)s - توزيع مصاريف من %(start)s إلى %(end)s",

    # petty cash
    "Petty Cash": "النثرية",
    "Petty Cash Account": "حساب النثرية",
    "Petty Cash Custodies": "أمانات النثرية",
    "Petty Cash Custody": "أمانة نثرية",
    "Petty Cash Top-up": "تعزيز النثرية",
    "Petty Cash Voucher": "سند نثرية",
    "Petty Cash Vouchers": "سندات النثرية",
    "Site Petty Cash": "نثرية الموقع",
    "Site Petty Cash (نثرية الموقع)": "نثرية الموقع",
    "Topup": "تعزيز",
    "Voucher": "السند",
    "Vouchers": "السندات",
    "Settle": "تسوية",
    "Settled": "مسوّى",
    "Settled Total": "إجمالي المسوّى",
    "Un-settle": "فك التسوية",
    "Return Balance to Bank": "إرجاع الرصيد للبنك",
    "Return to Bank": "إرجاع للبنك",
    "Returned": "مُرجع",
    "Returned Total": "إجمالي المُرجع",
    "returned to bank": "مُرجع للبنك",
    "custody funded": "الأمانة ممولة",
    "There is nothing left to return.": "لا شيء بقي للإرجاع.",
    "The amount must be positive.": "القيمة يجب أن تكون موجبة.",
    "The float limit cannot be negative.": "حد العهدة لا يكون سالباً.",
    "Cannot return %(amt)s: the custody only holds %(bal)s.":
        "لا يمكن إرجاع %(amt)s: الأمانة تحمل %(bal)s فقط.",
    "Cannot settle %(amt)s: the custody only holds %(bal)s.":
        "لا يمكن تسوية %(amt)s: الأمانة تحمل %(bal)s فقط.",
    "%(name)s still holds %(bal)s. Return it to the bank before closing the "
    "custody.":
        "%(name)s ما زالت تحمل %(bal)s. أرجعها للبنك قبل إغلاق الأمانة.",
    "Transfer": "تحويل",
    "Receipt": "سند قبض",
    "Receipts": "سندات القبض",
    "Received": "مستلم",
    "Received In": "مستلم في",

    # drawings, revisions and transmittals
    "Drawing Register: chase overdue submissions":
        "سجل المخططات: متابعة الإرسالات المتأخرة",
    "Planned Submission": "الإرسال المخطط",
    "Planned Submission Date": "تاريخ الإرسال المخطط",
    "Submitted Date": "تاريخ الرفع",
    "Submission Overdue": "الإرسال متأخر",
    "Submit within (days)": "الرفع خلال (أيام)",
    "Review Due": "المراجعة مستحقة",
    "Review Due Date": "تاريخ استحقاق المراجعة",
    "Review Overdue": "المراجعة متأخرة",
    "Review Period (days)": "مدة المراجعة (أيام)",
    "Raise Next Revision": "رفع الإصدار التالي",
    "Revision": "الإصدار",
    "Revisions": "الإصدارات",
    "Revisions & Submittals": "الإصدارات والإرسالات",
    "Revisions of %s": "إصدارات %s",
    "Revision Count": "عدد الإصدارات",
    "Revision Number": "رقم الإصدار",
    "Revision Reason": "سبب الإصدار",
    "Revision of": "إصدار من",
    "Revised by": "عدّله",
    "Revs": "الإصدارات",
    "Rev.": "إصدار",
    "R0": "ص٠",
    "Revision %(number)s of %(name)s.": "الإصدار %(number)s من %(name)s.",
    "Replaced by revision %(number)s, %(name)s.":
        "استُبدل بالإصدار %(number)s، %(name)s.",
    "Superseded": "مُستبدل",
    "What changed": "ما تغيّر",
    "What changed in this revision.": "ما تغيّر في هذا الإصدار.",
    "Why this revision replaces the one before it":
        "لماذا يستبدل هذا الإصدار ما قبله",
    "Why this version replaces the one before it":
        "لماذا يستبدل هذا الإصدار ما قبله",
    "Why this version replaces the one before it.":
        "لماذا يستبدل هذا الإصدار ما قبله.",
    "%(name)s replaces %(current)s, so it has to say why.":
        "%(name)s يستبدل %(current)s، فعليه أن يذكر السبب.",
    "%(name)s cannot be replaced: %(what)s. Revising it would cancel work "
    "that is already under way.":
        "%(name)s لا يمكن استبداله: %(what)s. تعديله يلغي أعمالاً جارية بالفعل.",
    "%(name)s is required on %(req)s, before it was raised on %(raised)s.":
        "%(name)s مطلوب في %(req)s، قبل رفعه في %(raised)s.",
    "%(name)s was required by %(date)s and is still %(status)s.":
        "%(name)s كان مطلوباً بتاريخ %(date)s وما زال %(status)s.",
    "Shop Drawing": "مخطط تصنيعي",
    "Shop Drawings": "المخططات التصنيعية",
    "Released for construction": "مُفرج للتنفيذ",
    "Releases Stage": "يفرج عن المرحلة",
    "Required to build": "مطلوب للتنفيذ",
    "Structural": "إنشائي",
    "Plumbing": "صحي",
    "Sheet Size": "مقاس الورقة",
    "Transmittal": "إحالة مخططات",
    "Transmittal Line": "سطر إحالة",
    "Transmittals": "الإحالات",
    "Purpose": "الغرض",
    "The consultant or client who answered.": "الاستشاري أو العميل الذي أجاب.",
    "When this drawing is due to be submitted.":
        "متى يُستحق رفع هذا المخطط.",
    "Short reference, e.g. B1 or L03.": "مرجع قصير، مثل B1 أو L03.",
    "e.g. ARC-101": "مثل ARC-101",
    "e.g. Block B, level 3": "مثل بلوك B، الدور الثالث",
    "e.g. Blockwork": "مثل أعمال البلوك",
    "e.g. Building B1": "مثل المبنى B1",
    "e.g. Head office": "مثل المركز الرئيسي",

    # inspections and snags
    "Work Inspection": "فحص أعمال",
    "Quantity Inspected": "الكمية المفحوصة",
    "Re-inspect": "إعادة فحص",
    "Re-inspected by": "أعاد الفحص",
    "Re-inspection of": "إعادة فحص لـ",
    "Reject": "رفض",
    "Rejected": "مرفوض",
    "Rejection": "الرفض",
    "Rejection Reason": "سبب الرفض",
    "Rejected work already certified: %s": "أعمال مرفوضة مشهود بها: %s",
    "Rejection waived by %(user)s: %(reason)s":
        "تجاوز %(user)s الرفض: %(reason)s",
    "Record the reason for rejecting %s.": "سجّل سبب رفض %s.",
    "Record why %s is being rejected.": "سجّل لماذا يُرفض %s.",
    "Reason, required before rejecting": "السبب، مطلوب قبل الرفض",
    "Waive": "تجاوز",
    "Waive Work Inspections": "تجاوز فحوص الأعمال",
    "Waive the Rejection": "تجاوز الرفض",
    "Waived": "متجاوَز",
    "Waived by": "تجاوزه",
    "Waived by approval": "متجاوَز باعتماد",
    "Waiver": "التجاوز",
    "Waiver Reason": "سبب التجاوز",
    "Reason for the waiver": "سبب التجاوز",
    "Why the rejected work is accepted anyway":
        "لماذا يُقبل العمل المرفوض رغم ذلك",
    "What the inspector found": "ما وجده الفاحص",
    "What the inspector found.": "ما وجده الفاحص.",
    "What was found": "ما وُجد",
    "The work on site this inspection covers.":
        "الأعمال بالموقع التي يغطيها هذا الفحص.",
    "You may not approve at the %s stage.":
        "لا يحق لك الاعتماد في مرحلة %s.",
    "Snag": "ملاحظة تسليم",
    "Snag Count": "عدد الملاحظات",
    "Snag List": "قائمة الملاحظات",
    "Where on site the defect is.": "موضع العيب في الموقع.",
    "Site condition": "حالة الموقع",

    # handover, variations and closure
    "Provisional handover": "التسليم الأولي",
    "Taken over on": "تاريخ التسلّم",
    "Works Handed Over": "الأعمال المُسلَّمة",
    "Works handed over": "الأعمال المُسلَّمة",
    "the works were never finally handed over":
        "الأعمال لم تُسلَّم نهائياً",
    "the customer has accepted it": "العميل قبِله",
    "the client": "العميل",
    "it has a contract": "له عقد",
    "it has deliveries": "له تسليمات",
    "it has invoices": "له فواتير",
    "Signed Off By": "صادق عليها",
    "Signed online": "موقَّع إلكترونياً",
    "signature": "توقيع",
    "Signature: _________________": "التوقيع: _________________",
    "Record Customer Acceptance": "تسجيل قبول العميل",
    "The letter, email or order number": "الخطاب أو البريد أو رقم الأمر",
    "Variation Items": "بنود أمر التغيير",
    "Variation number": "رقم أمر التغيير",
    "Variation value": "قيمة أمر التغيير",
    "Variations awaiting decision": "أوامر تغيير تنتظر قراراً",
    "Reason for the change": "سبب التغيير",
    "Time extension (days)": "تمديد المدة (أيام)",
    "Site instruction or letter number": "رقم توجيه الموقع أو الخطاب",
    "Reopen": "إعادة فتح",
    "Reopen Reason": "سبب إعادة الفتح",
    "Reopened": "مُعاد فتحه",
    "Reopened by": "أعاد فتحه",
    "Reopening": "إعادة الفتح",
    "Why a closed project is being reopened":
        "لماذا يُعاد فتح مشروع مغلق",
    "Reset to Draft": "إرجاع إلى مسوّدة",
    "Produce Pack": "إنتاج الحزمة",
    "Produced on": "تاريخ الإنتاج",
    "Produced: %s": "أُنتجت: %s",
    "Product Moves (Stock Move Line)": "حركات المواد",
    "The period starts after it ends.": "الفترة تبدأ بعد انتهائها.",

    # subcontracts
    "Subcontract": "عقد باطن",
    "Subcontracting": "التعاقد من الباطن",
    "Subcontracting Cost": "تكلفة الباطن",
    "Subcontractor": "مقاول الباطن",
    "Subcontractors": "مقاولو الباطن",
    "Subcontractor Advance": "دفعة مقدمة لمقاول الباطن",
    "Subcontractor Certificate Line": "سطر شهادة مقاول الباطن",
    "Subcontractor Payment Certificate": "شهادة دفع لمقاول الباطن",
    "Subcontractor Retention Release": "فك احتباس مقاول الباطن",
    "Subcontractor Retention Releases": "فك احتباس مقاولي الباطن",
    "Subcontract Bill of Quantities Line": "سطر جدول كميات عقد الباطن",
    "Sub Project Budget": "ميزانية المشروع الفرعي",
    "Scope of the subcontract": "نطاق عقد الباطن",
    "What the subcontractor is engaged to do.":
        "ما تعاقد عليه مقاول الباطن.",

    # requests and purchasing
    "Raise Requests": "رفع الطلبات",
    "Raised By": "رفعها",
    "Raised by": "رفعها",
    "Request": "الطلب",
    "Request Line": "سطر الطلب",
    "Requests": "الطلبات",
    "Requested": "مطلوب",
    "Requested by": "طلبها",
    "Requested quantity must be positive.": "الكمية المطلوبة يجب أن تكون موجبة.",
    "Requests for Quotation": "طلبات عروض الأسعار",
    "Request for quotation raised: %s": "رُفع طلب عرض سعر: %s",
    "RFQ Wizard Line": "سطر معالج طلب العرض",
    "Required By": "مطلوب بتاريخ",
    "Qty Ordered": "الكمية المطلوبة",
    "Qty Received": "الكمية المستلمة",
    "Qty Remaining": "الكمية المتبقية",
    "Qty Requested": "الكمية المرغوبة",
    "Urgency": "الاستعجال",
    "Urgent": "عاجل",
    "Procurement": "المشتريات",
    "Procurement Approval": "اعتماد المشتريات",
    "Project Manager": "مدير المشروع",
    "Project Manager Approval": "اعتماد مدير المشروع",
    "Project Manager Sign-off": "مصادقة مدير المشروع",
    "Quantity Surveyor": "مساح الكميات",
    "Second approval level.": "ثاني مستوى اعتماد.",
    "Responsible": "المسؤول",
    "Responsible User": "المستخدم المسؤول",
    "Recorded by": "سجّلها",
    "The site request this order answers.":
        "طلب الموقع الذي يجيبه هذا الأمر.",
    "The kind of job this is.": "نوع هذه الوظيفة.",
    "What kind of job is this?": "ما نوع هذه الوظيفة؟",
    "Used for any line with no vendor of its own.":
        "يُستخدم لأي سطر بلا مورّد خاص به.",
    "Applied to every line that has no node of its own.":
        "يُطبّق على كل سطر بلا عقدة خاصة به.",
    "Vendor": "المورّد",
    "Vendor Bill": "فاتورة مورّد",
    "Selected quotation": "العرض المختار",
    "Quotations compared with this one": "العروض المقارنة بهذا العرض",
    "The other quotations in this comparison. Not alternative_po_ids, which "
    "includes this order itself.":
        "العروض الأخرى في هذه المقارنة. ليست alternative_po_ids التي تضم هذا "
        "الأمر نفسه.",
    "There is something to compare, nothing has been chosen yet, and this "
    "quotation is still a quotation.":
        "هناك ما يُقارن، ولم يُختر شيء بعد، وهذا العرض ما زال عرضاً.",
    "What will refuse a choice here, read from the same helper the refusal "
    "itself raises from.":
        "ما يرفض الاختيار هنا، مقروءاً من المصدر نفسه الذي يرفع منه الرفض.",
    "Part of a comparison": "داخل مقارنة",
    "Open to being chosen": "قابل للاختيار",
    "Standing in the way": "ما يمنع الاختيار",
    "This quotation is being compared against %(count)s other quotation(s) "
    "and none has been chosen yet. Confirm refuses it until the choice and "
    "its reason are recorded.":
        "هذا العرض يُقارن بـ %(count)s عرضاً آخر ولم يُختر أي منها بعد. "
        "والتأكيد يرفضه حتى يُسجّل الاختيار وسببه.",
    "No reason is recorded for the choice. The file has to answer later, "
    "without the person who decided, why this quotation was taken.":
        "لا سبب مسجّل للاختيار. على الملف أن يجيب لاحقاً، بغير من قرّر، "
        "لماذا أُخذ هذا العرض.",
    "%(names)s %(verb)s already confirmed. Choosing this quotation would not "
    "undo that, and nothing here cancels a committed order: settle it with "
    "the vendor first.":
        "%(names)s مؤكَّد سلفاً. اختيار هذا العرض لا ينقض ذلك، ولا شيء هنا "
        "يلغي أمراً مُلتزماً به: سوِّه مع المورّد أولاً.",
    "%(name)s cannot be chosen yet:\n\n%(blockers)s":
        "%(name)s لا يمكن اختياره بعد:\n\n%(blockers)s",
    "Terms being compared": "الشروط المقارنة",
    "The choice": "الاختيار",
    "Why this quotation": "لماذا هذا العرض",
    "Why this quotation and not the others": "لماذا هذا العرض لا غيره",
    "%(name)s is already %(state)s, so there is nothing left to choose.":
        "%(name)s في حالة %(state)s، فلا شيء بقي ليُختار.",
    "Schedule at list prices": "الجدول بأسعار القائمة",
    "Priced from": "مُسعّر من",
    "Quotation Template": "قالب عرض السعر",
    "Sale Order": "أمر البيع",
    "Sales Order": "أمر البيع",
    "Sales Order Line": "سطر أمر البيع",
    "Task": "المهمة",
    "Task Check": "فحص المهمة",
    "Work": "العمل",
    "Work order - %s": "أمر عمل - %s",
    "The contract value must be positive.": "قيمة العقد يجب أن تكون موجبة.",
    "The order of versions on a project.": "ترتيب الإصدارات على المشروع.",
    "This company has no warehouse to put it in.":
        "هذه الشركة بلا مستودع يُوضع فيه.",
    "Unsupported comparison on Variance.": "مقارنة غير مدعومة على الفرق.",
    "Unsupported search on Overdue.": "بحث غير مدعوم على المتأخر.",
    "Unsupported search on Submission Overdue.":
        "بحث غير مدعوم على تأخر الإرسال.",
    "Wizard": "المعالج",
    "Ratings": "التقييمات",
    "SMS Delivery error": "خطأ في تسليم الرسالة النصية",
    "m³": "م³",

    # fragments the messages are assembled from
    "is": "هو",
    "are": "هي",
    "was": "كان",
    "were": "كانت",
    "it": "هو",
    "its": "ـه",
    "them": "ـها",
    "their": "ـها",
    "of": "من",

    # technical names the exporter picks up from view attributes
    "advance_percent": "advance_percent",
    "recovery_percent": "recovery_percent",
    "manual_progress": "manual_progress",
    "contract_id": "contract_id",
    "project_id": "project_id",
    "id": "id",

    # source strings that are already Arabic
    "الأساس": "الأساس",
    "البلوك واللياسة": "البلوك واللياسة",
    "البند": "البند",
    "التشطيبات والتسليم": "التشطيبات والتسليم",
    "الحفر والردم والأساسات": "الحفر والردم والأساسات",
    "الهيكل الخرساني": "الهيكل الخرساني",
    "حزمة تقارير التدقيق": "حزمة تقارير التدقيق",
    "دورة تنفيذ فيلا سكنية": "دورة تنفيذ فيلا سكنية",
    "سجل المخططات": "سجل المخططات",
    "شهادة دفع مرحلية": "شهادة دفع مرحلية",
    "محضر تسليم مخططات": "محضر تسليم مخططات",
}

TERMS.update(LABELS)


# ----------------------------------------------------------------------
# Fifth pass: the helps and refusals a person reads mid-task - the
# tooltips under a field and the sentences that explain why something was
# stopped. These carry the reasoning, so they are translated as prose
# rather than word for word.
# ----------------------------------------------------------------------
HELPS = {
    "%(child)s belongs to %(a)s but its parent belongs to %(b)s. A hierarchy "
    "cannot span projects.":
        "%(child)s يتبع %(a)s وأصله يتبع %(b)s. التسلسل لا يمتد بين مشروعين.",
    "%(item)s points at a cost node on %(other)s, but the contract delivers "
    "%(own)s.":
        "%(item)s يشير إلى عقدة تكلفة على %(other)s، والعقد ينفّذ %(own)s.",
    "%(line)s puts a budget on %(node)s, which belongs to %(other)s, into a "
    "version of %(own)s.":
        "%(line)s يضع ميزانية على %(node)s التابعة لـ%(other)s في إصدار "
        "لـ%(own)s.",
    "%(name)s is not waiting for %(stage)s approval.":
        "%(name)s لا ينتظر اعتماد %(stage)s.",
    "%(names)s %(verb)s already approved. A budget that was agreed is not "
    "edited: approve a new version instead.":
        "%(names)s معتمدة بالفعل. الميزانية المتفق عليها لا تُعدّل: اعتمد "
        "إصداراً جديداً.",
    "%(other)s of this chain is already accepted. A customer accepts one "
    "revision, not two: the accepted one is the agreement.":
        "%(other)s من هذه السلسلة مقبول بالفعل. العميل يقبل إصداراً واحداً لا "
        "اثنين: المقبول هو الاتفاق.",
    "%s is a draft but carries an approval. Approval is recorded by "
    "approving, not entered.":
        "%s مسوّدة وتحمل اعتماداً. الاعتماد يُسجّل بالاعتماد لا بالكتابة.",
    "<p>Construction records written: project %(project)s, sub project "
    "%(site)s, %(phases)s WBS phase(s) and work order(s).</p>":
        "<p>كُتبت سجلات تطبيق المقاولات: المشروع %(project)s، المشروع الفرعي "
        "%(site)s، و%(phases)s مرحلة وأمر عمل.</p>",
    "A revision starts as a copy of the version it follows, so the change is "
    "made against what was agreed.":
        "الإصدار يبدأ نسخة من الذي يليه، فيُجرى التغيير على ما اتُّفق عليه.",
    "A second cost axis under the project - building, zone, floor, section - "
    "with budgets, actuals and variance rolled up the tree":
        "محور تكلفة ثانٍ تحت المشروع - مبنى، محور، طابق، قسم - بميزانياته "
        "وفعليّه وفروقه مجمّعة صعوداً في الشجرة",
    "Advances paid out. Recovering one on a certificate credits this account, "
    "so the advance is actually extinguished.":
        "الدفعات المقدمة المصروفة. استردادها على شهادة يُقيّد هذا الحساب "
        "دائناً، فتُقفل الدفعة فعلاً.",
    "Advances received from customers. Recovering an advance on a payment "
    "certificate debits this account, closing the liability.":
        "الدفعات المقدمة المستلمة من العملاء. استرداد الدفعة على شهادة دفع "
        "يُقيّد هذا الحساب مديناً، فيُقفل الالتزام.",
    "Allocate %% must be above 0 and at most 100 (got %s).":
        "نسبة التوزيع يجب أن تكون أكبر من ٠ وحتى ١٠٠ (الوارد %s).",
    "Allocate head-office cost pools onto projects at period end, with a "
    "review step and a direct/indirect cost roll-up":
        "توزيع مجمعات مصاريف المركز الرئيسي على المشاريع في نهاية الفترة، "
        "بخطوة مراجعة وتجميع للتكلفة المباشرة وغير المباشرة",
    "Amounts withheld by the customer. An asset: the customer still owes "
    "them. Never a deduction from revenue.":
        "مبالغ يحتبسها العميل. وهي أصل: العميل ما زال مديناً بها. وليست خصماً "
        "من الإيراد أبداً.",
    "Approving a variation changes the contract value, so it needs the "
    "variation approver right.":
        "اعتماد أمر التغيير يغيّر قيمة العقد، فيحتاج صلاحية معتمد أوامر "
        "التغيير.",
    "Building & Zone Cost Hierarchy (التسلسل التكلفي للمباني والمحاور)":
        "التسلسل التكلفي للمباني والمحاور",
    "Building, zone or floor this cost belongs to. Setting it adds the node "
    "to the analytic distribution alongside the project.":
        "المبنى أو المحور أو الطابق الذي تتبعه هذه التكلفة. تحديده يضيف "
        "العقدة إلى التوزيع التحليلي بجانب المشروع.",
    "Created automatically in the Buildings & Zones plan.":
        "تُنشأ تلقائياً في خطة المباني والمحاور.",
    "Credited only by the percentage-of-completion entry.":
        "لا يُقيّد دائناً إلا بقيد نسبة الإنجاز.",
    "Days added to the contract period. A variation that adds work without "
    "adding time is a decision somebody should make knowingly.":
        "أيام تُضاف لمدة العقد. أمر تغيير يضيف عملاً دون وقت قرارٌ يجب أن "
        "يتخذه أحد وهو يعلم.",
    "Delivery plan written from %(cycle)s: %(stages)s stages.":
        "كُتبت خطة التنفيذ من %(cycle)s: %(stages)s مرحلة.",
    "Drawing Register & Transmittals (سجل المخططات ومحضر التسليم)":
        "سجل المخططات ومحاضر التسليم",
    "Each project's share is debited here, carrying the project's analytic "
    "account.":
        "نصيب كل مشروع يُقيّد هنا مديناً، حاملاً الحساب التحليلي للمشروع.",
    "Everything certified is credited here. Billing never touches revenue.":
        "كل ما يُشهد به يُقيّد هنا دائناً. والفوترة لا تمس الإيراد.",
    "Final approval, and turns the request into an RFQ.":
        "الاعتماد النهائي، ويحوّل الطلب إلى طلب عرض سعر.",
    "Free-issued client material, kept out of our books and off other jobs":
        "مواد المالك المسلّمة مجاناً، خارج دفاترنا وبعيدة عن وظائف أخرى",
    "Funding %(amt)s would take the custody to %(new)s, above its float limit "
    "of %(lim)s.":
        "تمويل %(amt)s يرفع الأمانة إلى %(new)s، فوق حد عهدتها %(lim)s.",
    "Goods ordered from this request are received here, so they arrive at the "
    "site that asked for them.":
        "المواد المطلوبة من هذا الطلب تُستلم هنا، فتصل إلى الموقع الذي طلبها.",
    "How long the company carries the defects after handover. A demo default: "
    "the real period comes from each contract.":
        "كم تحمل الشركة العيوب بعد التسليم. قيمة افتراضية للعرض: المدة "
        "الحقيقية تأتي من كل عقد.",
    "How many checks this stage puts on each of its task cards.":
        "كم فحصاً تضع هذه المرحلة على كل بطاقة من مهامها.",
    "How much of the item is built, measured on site. This is what a "
    "certificate measures, so it is recorded once, here.":
        "كم نُفّذ من البند، مقيساً بالموقع. وهذا ما تقيسه الشهادة، فيُسجّل مرة "
        "واحدة، هنا.",
    "How much of the item this inspection covers. A finding applies to this "
    "quantity, not to the whole item.":
        "كم يغطي هذا الفحص من البند. الملاحظة تنطبق على هذه الكمية لا على "
        "البند كله.",
    "IFRS 15 percentage-of-completion, interim payment certificates, "
    "retention and customer advances for Kuwaiti contracting":
        "نسبة الإنجاز وفق المعيار ١٥، وشهادات الدفع المرحلية، والمحتبس، "
        "ودفعات العملاء المقدمة، للمقاولات الكويتية",
    "If checked, new messages require your attention.":
        "إذا حُدّد، فهناك رسائل جديدة تحتاج انتباهك.",
    "If checked, some messages have a delivery error.":
        "إذا حُدّد، فبعض الرسائل فيها خطأ تسليم.",
    "Inspection holds the quantity it covers, not the whole item":
        "الفحص يحجز الكمية التي يغطيها، لا البند كله",
    "Kuwaiti contracting chart of accounts (KWD) for a contracting group":
        "دليل حسابات المقاولات الكويتية (د.ك) لعروض مجموعة العيسي",
    "Leave empty for work the contract does not carry yet.":
        "اتركه فارغاً لعمل لا يحمله العقد بعد.",
    "Leave empty to use every project with an analytic account.":
        "اتركه فارغاً ليشمل كل مشروع له حساب تحليلي.",
    "Letting rejected work through needs the inspection waiver right. "
    "Inspecting and waiving are not the same permission.":
        "تمرير العمل المرفوض يحتاج صلاحية تجاوز الفحص. الفحص والتجاوز ليسا "
        "صلاحية واحدة.",
    "Links what was ordered back to what the site asked for, so requested, "
    "ordered and received quantities stay comparable.":
        "يربط ما طُلب شراؤه بما طلبه الموقع، فتبقى الكميات المرغوبة والمطلوبة "
        "والمستلمة قابلة للمقارنة.",
    "MOCI Audit Pack (حزمة تقارير التدقيق — وزارة التجارة والصناعة)":
        "حزمة تقارير التدقيق — وزارة التجارة والصناعة",
    "Marking %(task)s reached certifies %(pct).2f%% of the contract, so it is "
    "a project manager's to mark.":
        "تأشير بلوغ %(task)s يشهد بـ%(pct).2f%% من العقد، فهو من عمل مدير "
        "المشروع.",
    "Material Requests (مسار طلب المواد قبل أمر الشراء)":
        "طلبات المواد - المسار قبل أمر الشراء",
    "Materials delivered but not yet built in. An asset until consumed.":
        "مواد مسلّمة ولم تُنفَّذ بعد. أصل حتى تُستهلك.",
    "Materials delivered to site but not yet built in. An asset until "
    "consumed.":
        "مواد وصلت الموقع ولم تُنفَّذ بعد. أصل حتى تُستهلك.",
    "Materials held off site. Recorded for information; not valued in this "
    "certificate.":
        "مواد محفوظة خارج الموقع. تُسجّل للعلم؛ ولا تُقيَّم في هذه الشهادة.",
    "Measure at least one bill of quantities item.":
        "اقس بنداً واحداً على الأقل من جدول الكميات.",
    "Ministry of Commerce and Industry — وزارة التجارة والصناعة":
        "وزارة التجارة والصناعة",
    "Moving a client's material between jobs needs the client material "
    "authoriser right.":
        "نقل مواد المالك بين الوظائف يحتاج صلاحية مصرّح مواد المالك.",
    "Net assets (assets less liabilities and equity)":
        "صافي الأصول (الأصول ناقص الالتزامات وحقوق الملكية)",
    "No %(label)s account is configured for %(company)s.\n\nSet it in "
    "Accounting ‣ Configuration ‣ Settings ‣ Contracting.":
        "لا حساب %(label)s محدّد لـ%(company)s.\n\nحدّده في المحاسبة ‣ "
        "الإعدادات ‣ التهيئة ‣ المقاولات.",
    "No %(label)s account is configured for %(company)s.\n\nSet it in "
    "Accounting ‣ Configuration ‣ Settings ‣ Subcontracting.":
        "لا حساب %(label)s محدّد لـ%(company)s.\n\nحدّده في المحاسبة ‣ "
        "الإعدادات ‣ التهيئة ‣ التعاقد من الباطن.",
    "No asset register installed; summarised from the chart of accounts":
        "لا سجل أصول مثبّت؛ ملخّص من دليل الحسابات",
    "No drawings are on the register yet: the work cannot be released to be "
    "built until they are approved.":
        "لا مخططات على السجل بعد: لا تُفرج الأعمال للتنفيذ حتى تُعتمد.",
    "No float limit is defined for %(name)s. Set one before funding the "
    "custody.":
        "لا حد عهدة محدّد لـ%(name)s. حدّده قبل تمويل الأمانة.",
    "No item on %s could be matched to a payment stage. Arrange the quotation "
    "in sections, one per stage, and build it again.":
        "لا بند في %s يطابق مرحلة دفع. رتّب عرض السعر في أقسام، قسماً لكل "
        "مرحلة، ثم ابنه من جديد.",
    "No open contract on %s, so the stage cannot be certified.":
        "لا عقد مفتوح على %s، فلا يمكن الشهادة بالمرحلة.",
    "No project has an analytic account to carry a share.":
        "لا مشروع له حساب تحليلي يحمل نصيباً.",
    "No vendor for: %s. Set a vendor on the line or a default above.":
        "لا مورّد لـ%s. حدّد مورّداً على السطر أو افتراضياً أعلاه.",
    "Nothing has been bought against this job yet: compare vendors and raise "
    "the first order.":
        "لم يُشترَ شيء على هذه الوظيفة بعد: قارن المورّدين وارفع أول أمر.",
    "Nothing on the board is measured yet. Record what is built on the tasks, "
    "and the certificate follows.":
        "لا شيء على اللوح مقيس بعد. سجّل المنفَّذ على المهام، والشهادة تتبع.",
    "Nothing to allocate: the selected pools hold no cost between %(start)s "
    "and %(end)s.":
        "لا شيء للتوزيع: المجمعات المختارة لا تحمل تكلفة بين %(start)s "
        "و%(end)s.",
    "One bilingual Excel workbook for the external auditor: statements, trial "
    "balance, ledger, ageing, assets and the audit trail":
        "ملف إكسل واحد ثنائي اللغة للمدقق الخارجي: القوائم، وميزان المراجعة، "
        "ودفتر الأستاذ، والأعمار، والأصول، ومسار التدقيق",
    "One confirmation fills the Construction app too":
        "تأكيد واحد يملأ تطبيق المقاولات أيضاً",
    "Only a certificate approved by all three stages can be certified.":
        "الشهادة المعتمدة من المراحل الثلاث فقط يمكن تصديقها.",
    "Only a draft recognition entry can be posted.":
        "قيد الاعتراف المسوّد فقط يمكن ترحيله.",
    "Only a draft retention release can be posted.":
        "فك الاحتباس المسوّد فقط يمكن ترحيله.",
    "Only a rejected inspection is waived. %(name)s is %(state)s.":
        "لا يُتجاوز إلا فحص مرفوض. %(name)s في حالة %(state)s.",
    "Only a submitted certificate can be approved.":
        "الشهادة المرفوعة فقط يمكن اعتمادها.",
    "Only a submitted change order can be approved.":
        "أمر التغيير المرفوع فقط يمكن اعتماده.",
    "Only an approved request can be turned into an RFQ.":
        "الطلب المعتمد فقط يمكن تحويله إلى طلب عرض سعر.",
    "Order of revisions. The highest is the current one.":
        "ترتيب الإصدارات. الأعلى هو الحالي.",
    "Ordered less received. What the vendors still owe us.":
        "المطلوب ناقص المستلم. ما زال على المورّدين.",
    "Overhead Allocation (توزيع المصاريف غير المباشرة على المشاريع)":
        "توزيع المصاريف غير المباشرة على المشاريع",
    "Payment stage: %(pct).2f%% of the contract is certified when this stage "
    "is marked reached.\n\n":
        "مرحلة دفع: يُشهد بـ%(pct).2f%% من العقد عند تأشير بلوغها.\n\n",
    "Petty cash custody per site or project: float, top-up, vouchers, "
    "settlement and close":
        "أمانة نثرية لكل موقع أو مشروع: العهدة، والتعزيز، والسندات، والتسوية، "
        "والإغلاق",
    "Positive figures are costs borne by the project.":
        "الأرقام الموجبة تكاليف يحملها المشروع.",
    "Posted journal items only — القيود المرحّلة فقط": "القيود المرحّلة فقط",
    "Price the work first: the schedule is a share of it.":
        "سعّر العمل أولاً: الجدول نسبة منه.",
    "Project %(project)s opened for this job: a cycle plans onto a project, "
    "and this order had none.":
        "فُتح المشروع %(project)s لهذه الوظيفة: الدورة تخطّط على مشروع، وهذا "
        "الأمر لم يكن له مشروع.",
    "Purchase orders are visible to the purchasing team. The ordered and "
    "received quantities on this request are shown above.":
        "أوامر الشراء ظاهرة لفريق المشتريات. والكميات المطلوبة والمستلمة على "
        "هذا الطلب معروضة أعلاه.",
    "Raise material requests from site. No approval rights.":
        "رفع طلبات المواد من الموقع. بلا صلاحيات اعتماد.",
    "Re-inspection %s raised for the same quantity.":
        "رُفعت إعادة الفحص %s للكمية نفسها.",
    "Reaching this stage raises a payment certificate.":
        "بلوغ هذه المرحلة يرفع شهادة دفع.",
    "Recognising %(amt)s would take total revenue above the contract value of "
    "%(val)s.":
        "الاعتراف بـ%(amt)s يرفع إجمالي الإيراد فوق قيمة العقد %(val)s.",
    "Record the consultant's comments on %s before approving with comments.":
        "سجّل ملاحظات الاستشاري على %s قبل الاعتماد مع ملاحظات.",
    "Recording a customer's acceptance needs a salesperson's right.":
        "تسجيل قبول العميل يحتاج صلاحية مندوب البيع.",
    "Recovering an advance on a certificate debits this account, closing the "
    "liability.":
        "استرداد الدفعة المقدمة على شهادة يُقيّد هذا الحساب مديناً، فيُقفل "
        "الالتزام.",
    "Reopening a closed project needs the project closure right.":
        "إعادة فتح مشروع مغلق تحتاج صلاحية الإغلاق.",
    "Reopening a closed project says why, on the record.":
        "إعادة فتح مشروع مغلق تذكر السبب، في السجل.",
    "Retention / المحتجزات\n                                            (":
        "المحتبس\n                                            (",
    "Retention withheld from subcontractors. A liability: it is still owed to "
    "them.":
        "محتبس محتجز من مقاولي الباطن. التزام: ما زال مستحقاً لهم.",
    "Revenue earned to date less revenue already recognised.":
        "الإيراد المستحق حتى تاريخه ناقص المعترف به.",
    "Revenue recognised but not yet certified to the customer.":
        "إيراد معترف به ولم يُشهد به للعميل بعد.",
    "Say how the customer accepted: signed, in writing, or verbally and "
    "recorded.":
        "قل كيف قبِل العميل: بالتوقيع، أو كتابةً، أو شفهياً ومثبّتاً.",
    "Say where a contract item's cost is collected":
        "قل أين تُجمع تكلفة بند العقد",
    "Carry what each item was estimated to cost into the contract":
        "انقل ما قُدّرت به تكلفة كل بند إلى العقد",
    "Certify a subcontractor against what his trade was priced at":
        "اعتمد لمقاول الباطن على ما سُعّرت به مهنته",
    "Say which client owns the material before making the store: stock with "
    "no owner is the company's own.":
        "حدّد مالك المواد قبل إنشاء المخزن: المخزون بلا مالك هو ملك الشركة.",
    "Say why this quotation was chosen. The file has to answer that question "
    "later without the person who decided.":
        "قل لماذا اختير هذا العرض. الملف يجب أن يجيب لاحقاً بدون صاحب القرار.",
    "Set when the defect belongs to a subcontractor's work, so the cost of "
    "putting it right is theirs to carry.":
        "يُحدّد عندما يكون العيب من أعمال مقاول باطن، فتكون تكلفة إصلاحه عليه.",
    "Share of each certificate applied against the advance. Left at zero it "
    "follows the advance percentage.":
        "نسبة من كل شهادة تُطبّق على الدفعة المقدمة. إن تُركت صفراً تتبع نسبة "
        "الدفعة المقدمة.",
    "Share of each certificate's gross value applied against the advance. "
    "Left at zero it defaults to the advance percentage.":
        "نسبة من إجمالي كل شهادة تُطبّق على الدفعة المقدمة. إن تُركت صفراً "
        "فالافتراضي نسبة الدفعة المقدمة.",
    "Short code used in drawing numbers, e.g. ARC.":
        "رمز قصير يُستخدم في أرقام المخططات، مثل ARC.",
    "Site spending is normally charged to work in progress.":
        "مصروف الموقع يُحمّل عادةً على الأعمال تحت التنفيذ.",
    "Status based on activities\nOverdue: Due date is already passed\nToday: "
    "Activity date is today\nPlanned: Future activities.":
        "الحالة بحسب الأنشطة\nمتأخر: تاريخ الاستحقاق مضى\nاليوم: تاريخ النشاط "
        "اليوم\nمخطط: أنشطة مستقبلية.",
    "Subcontractor Payment Certificates (شهادات الدفع المرحلية لمقاولي "
    "الباطن)":
        "شهادات الدفع المرحلية لمقاولي الباطن",
    "Subcontracts with a bill of quantities, monthly interim payment "
    "certificates, retention, advance recovery and materials on site":
        "عقود باطن بجدول كميات، وشهادات دفع مرحلية شهرية، ومحتبس، واسترداد "
        "دفعة مقدمة، ومواد بالموقع",
    "That account already has a budget line on this node in this version.":
        "هذا الحساب له سطر ميزانية على هذه العقدة في هذا الإصدار.",
    "That cost node code is already used on this project.":
        "رمز عقدة التكلفة مستخدم على هذا المشروع.",
    "That drawing number is already used on this project.":
        "رقم المخطط مستخدم على هذا المشروع.",
    "That revision already exists for this drawing.":
        "هذا الإصدار موجود لهذا المخطط.",
    "The Buildings & Zones analytic plan is missing. Reinstall the module or "
    "recreate the plan.":
        "خطة المباني والمحاور التحليلية مفقودة. أعد تثبيت الوحدة أو أنشئ الخطة.",
    "The change in quantity. Negative removes work from the contract, which "
    "is an omission and just as much a variation.":
        "التغيير في الكمية. السالب يحذف عملاً من العقد، وهو حذف وأمر تغيير "
        "بالقدر نفسه.",
    "The client who owns the free-issued material. Stock carrying an owner is "
    "excluded from the company's valuation.":
        "العميل المالك للمواد المسلّمة مجاناً. المخزون الذي يحمل مالكاً "
        "مستثنى من تقييم الشركة.",
    "The consultant or client receiving the drawings.":
        "الاستشاري أو العميل المستلم للمخططات.",
    "The customer accepting is not the same as a colleague pressing Confirm. "
    "This says the customer did.":
        "قبول العميل ليس كضغط زميل على «تأكيد». هذا يقول إن العميل فعل.",
    "The cycle %s has no stages, so confirming would plan nothing.":
        "الدورة %s بلا مراحل، فالتأكيد لا يخطّط شيئاً.",
    "The defects period ended on %(date)s and %(amount)s of retention is "
    "still held":
        "انتهت فترة الضمان في %(date)s وما زال محتبس بقيمة %(amount)s محتجزاً",
    "The delivery cycle stage this milestone pays for.":
        "مرحلة دورة التنفيذ التي تدفع هذه المرحلة مقابلها.",
    "The delivery cycle stage this task carries out.":
        "مرحلة دورة التنفيذ التي تنفّذها هذه المهمة.",
    "The delivery stage this drawing lets the site build. A stage with no "
    "drawing against it is not held by any.":
        "مرحلة التنفيذ التي يفرج هذا المخطط عن تنفيذها. والمرحلة التي لا مخطط "
        "عليها لا يحجزها شيء.",
    "The delivery stage this line is paid on. Reaching that stage bills the "
    "line.":
        "مرحلة التنفيذ التي يُدفع عليها هذا السطر. وبلوغها يفوتر السطر.",
    "The drawing number as it appears on the sheet.":
        "رقم المخطط كما يظهر على الورقة.",
    "The expense accounts whose balance in the period makes up this pool.":
        "حسابات المصروف التي يشكّل رصيدها في الفترة هذا المجمع.",
    "The headcount driver needs timesheets installed.":
        "محرّك عدد العاملين يحتاج الجداول الزمنية مثبّتة.",
    "The inspection request, test report or consultant's letter this finding "
    "came on.":
        "طلب الفحص أو تقرير الاختبار أو خطاب الاستشاري الذي جاءت عليه الملاحظة.",
    "The letter, email or order number the customer accepted with.":
        "الخطاب أو البريد أو رقم الأمر الذي قبِل به العميل.",
    "The letter, site instruction or variation order number this change came "
    "on.":
        "الخطاب أو توجيه الموقع أو رقم أمر التغيير الذي جاء عليه هذا التغيير.",
    "The order whose confirmation wrote this contract and its plan.":
        "الأمر الذي كتب تأكيده هذا العقد وخطته.",
    "The photo, test result or letter behind the tick.":
        "الصورة أو نتيجة الاختبار أو الخطاب وراء التأشير.",
    "The positive side of the same analytic account. Kept separate because a "
    "project's cost and its revenue both live there.":
        "الجانب الموجب من الحساب التحليلي نفسه. يُفصل لأن تكلفة المشروع "
        "وإيراده يسكنان فيه معاً.",
    "The posted certificate whose measure was wrong.":
        "الشهادة المرحّلة التي كان قياسها خطأً.",
    "The pour, delivery or batch the quantity belongs to.":
        "الصبّة أو التسليمة أو الدفعة التي تتبعها الكمية.",
    "The quotation made from this opportunity inherits it, and confirming "
    "that quotation writes the plan.":
        "عرض السعر المصنوع من هذه الفرصة يرثها، وتأكيده يكتب الخطة.",
    "The task this item is built under. Opening it shows who measured the "
    "quantity and what was checked.":
        "المهمة التي يُنفَّذ هذا البند تحتها. فتحها يُظهر من قاس الكمية وما "
        "فُحص.",
    "The works of this stage, one per line. They are copied onto the stage's "
    "task so the site reads them where the work is logged.":
        "أعمال هذه المرحلة، عملاً في كل سطر. تُنسخ على مهمة المرحلة فيقرأها "
        "الموقع حيث يُسجّل العمل.",
    "The works were never taken over provisionally, so there is no defects "
    "period to end. Raise the provisional handover first.":
        "الأعمال لم تُتسلَّم أولياً، فلا فترة ضمان تنتهي. ارفع التسليم الأولي "
        "أولاً.",
    "The xlsxwriter library is not available on this server, so the Excel "
    "register cannot be produced. The PDF register still works.":
        "مكتبة xlsxwriter غير متاحة على هذا الخادم، فلا يمكن إنتاج سجل "
        "الإكسل. وسجل PDF ما زال يعمل.",
    "The xlsxwriter library is not available on this server, so the audit "
    "pack cannot be produced.":
        "مكتبة xlsxwriter غير متاحة على هذا الخادم، فلا يمكن إنتاج حزمة "
        "التدقيق.",
    "There are no posted entries between %(start)s and %(end)s, so there is "
    "nothing to hand the auditor.":
        "لا قيود مرحّلة بين %(start)s و%(end)s، فلا شيء يُسلَّم للمدقق.",
    "There is nothing to recognise: revenue already recognised equals revenue "
    "earned at %(pct).2f%% completion.":
        "لا شيء للاعتراف به: الإيراد المعترف به يساوي المستحق عند إنجاز "
        "%(pct).2f%%.",
    "These budget lines belong to an approved version and cannot be changed. "
    "Approve a new version instead.":
        "سطور الميزانية هذه تتبع إصداراً معتمداً ولا تُغيَّر. اعتمد إصداراً "
        "جديداً.",
    "These budget lines belong to an approved version and cannot be deleted.":
        "سطور الميزانية هذه تتبع إصداراً معتمداً ولا تُحذف.",
    "These lines are paid on a stage but are not invoiced on milestones, so "
    "reaching the stage would bill nothing:\n%(lines)s":
        "هذه السطور تُدفع على مرحلة ولا تُفوتر على المراحل، فبلوغ المرحلة لا "
        "يفوتر شيئاً:\n%(lines)s",
    "This certificate certifies nothing. Measure a quantity for this period, "
    "or record material delivered to site.":
        "هذه الشهادة لا تشهد بشيء. اقس كمية لهذه الفترة، أو سجّل مواد وصلت "
        "الموقع.",
    "This cycle has no quotation template, so the quotation\n"
    "                    opens empty and its items are entered by hand.":
        "هذه الدورة بلا قالب عرض سعر، فيُفتح العرض\n"
        "                    فارغاً وتُدخل بنوده يدوياً.",
    "This period's work is negative: cumulative quantities cannot fall below "
    "what was already certified.":
        "أعمال هذه الفترة سالبة: الكميات التراكمية لا تنزل تحت ما شُهد به.",
    "This transfer touches a project's free-issued client material, so it "
    "carries no cost into the company's books.":
        "هذا التحويل يمس مواد مالك مسلّمة مجاناً لمشروع، فلا يحمل تكلفة إلى "
        "دفاتر الشركة.",
    "This work is not released to be built until these\n"
    "                        come back approved.":
        "هذه الأعمال غير مُفرج عنها للتنفيذ حتى تعود هذه\n"
        "                        معتمدة.",
}

TERMS.update(HELPS)


# ----------------------------------------------------------------------
# Sixth pass: the long helps - the ones that carry a reason rather than a
# definition. These are where the system explains itself, so they are
# translated as the argument they make, not phrase by phrase.
# ----------------------------------------------------------------------
REASONS = {
    "Total certified value of the contract, excluding variations.":
        "إجمالي القيمة المشهودة للعقد، دون أوامر التغيير.",
    "Used when the completion method is Milestones.":
        "يُستخدم عندما تكون طريقة الإنجاز بالمراحل.",
    "Used when the pool is split by manual weights.":
        "يُستخدم عندما يُقسّم المجمع بأوزان يدوية.",
    "Variations, handover, defects liability and financial closure":
        "أوامر التغيير، والتسليم، وفترة الضمان، والإغلاق المالي",
    "Two villa quotation templates, their items, and a cubic metre":
        "قالبا عروض لفلل سكنية، وبنودهما، ووحدة المتر المكعب",
    "Why a vendor's quotation was chosen, who chose it, and when":
        "لماذا اختير عرض المورّد، ومن اختاره، ومتى",
    "Shop, issued-for-construction and as-built drawings with revisions, "
    "submittal approval, transmittals, overdue alerts and register reports":
        "المخططات التصنيعية والمُفرج عنها للتنفيذ وكما نُفّذت، بإصداراتها، "
        "واعتماد الإرسالات، ومحاضر التسليم، وتنبيهات التأخير، وتقارير السجل",
    "Site material requests with engineer, project manager and procurement "
    "approval, converted into linked purchase orders with quantity tracking":
        "طلبات مواد الموقع باعتماد المهندس ومدير المشروع والمشتريات، تُحوّل "
        "إلى أوامر شراء مرتبطة بتتبّع الكميات",
    "What changed and why the contract has to move.":
        "ما تغيّر ولماذا يجب أن تتحرك قيمة العقد.",
    "What changed, and why the contract has to move":
        "ما تغيّر، ولماذا يجب أن تتحرك قيمة العقد",
    "What was found, where it differs from the check.":
        "ما وُجد، حيث يختلف عن الفحص.",
    "Who inspected the works and signed the certificate.":
        "من فحص الأعمال ووقّع الشهادة.",
    "Where on the project the materials are needed.":
        "أين تُطلب المواد في المشروع.",
    "Work certified to subcontractors is charged here.":
        "الأعمال المشهودة لمقاولي الباطن تُحمّل هنا.",
    "You are not allowed to approve at the %s level.":
        "لا يحق لك الاعتماد على مستوى %s.",
    "Type of the exception activity on record.":
        "نوع النشاط الاستثنائي المسجّل.",
    "What the customer agreed to pay for on this item, from the accepted "
    "quotation. Not typed here.":
        "ما وافق العميل على دفعه مقابل هذا البند، من عرض السعر المقبول. لا "
        "يُكتب هنا.",
    "What the books carry as this project's cost, from its analytic lines. "
    "Not the same as what has been invoiced.":
        "ما تحمله الدفاتر كتكلفة لهذا المشروع، من سطوره التحليلية. وهو ليس ما "
        "فُوتر.",
    "Which part of the works this item belongs to. It records where the cost "
    "is collected; it does not create cost.":
        "أي جزء من الأعمال يتبعه هذا البند. يسجّل أين تُجمع التكلفة، ولا ينشئ "
        "تكلفة.",
    "Where this project's free-issued client material is held. One per "
    "project, because ownership alone cannot tell two of the same client's "
    "jobs apart.":
        "أين تُحفظ مواد المالك المسلّمة مجاناً لهذا المشروع. واحد لكل مشروع، "
        "لأن الملكية وحدها لا تفرّق بين وظيفتين للعميل نفسه.",
    "Approving a budget fixes what the project is agreed to cost, so it needs "
    "the budget approver right. Editing the project is not the same "
    "permission.":
        "اعتماد الميزانية يثبّت ما اتُّفق أن يكلّفه المشروع، فيحتاج صلاحية "
        "معتمد الميزانيات. وتعديل المشروع ليس الصلاحية نفسها.",
    "Approving a budget fixes what a project is\n"
    "                agreed to cost. Preparing one is a different job from\n"
    "                committing the company to it.":
        "اعتماد الميزانية يثبّت ما اتُّفق\n"
        "                أن يكلّفه المشروع. وإعدادها عمل مختلف عن\n"
        "                إلزام الشركة به.",
    "Days from the job starting by which this should be with the consultant. "
    "It sets the planned submission date, which is what the register "
    "measures lateness against.":
        "عدد الأيام من بدء الوظيفة التي يجب أن يكون فيها هذا عند الاستشاري. "
        "وهو يحدّد تاريخ الإرسال المخطط، وعليه يقيس السجل التأخير.",
    "Everything certified to the customer is credited here. Billing never "
    "touches revenue, which is what prevents revenue being recognised twice.":
        "كل ما يُشهد به للعميل يُقيّد هنا دائناً. والفوترة لا تمس الإيراد "
        "أبداً، وهذا ما يمنع الاعتراف بالإيراد مرتين.",
    "How much of this item is already on a posted certificate. Work rejected "
    "after it was paid for is a claim to settle, not an edit to make.":
        "كم من هذا البند على شهادة مرحّلة بالفعل. والعمل المرفوض بعد دفعه "
        "مطالبة تُسوّى، لا تعديل يُجرى.",
    "How reaching a payment stage bills the customer. A contractor certifies "
    "value against a contract; a fit-out invoices the order line the stage "
    "pays for.":
        "كيف يفوتر بلوغ مرحلة الدفع العميل. المقاول يشهد بقيمة على عقد؛ "
        "والتجهيز الداخلي يفوتر سطر الأمر الذي تدفع المرحلة مقابله.",
    "Linked partner (optional). Usually created when converting the lead. You "
    "can find a partner by its Name, TIN, Email or Internal Reference.":
        "الشريك المرتبط (اختياري). يُنشأ عادةً عند تحويل الفرصة. ويمكن إيجاد "
        "الشريك بالاسم أو الرقم الضريبي أو البريد أو المرجع الداخلي.",
    "Material the client free-issues is held here under\n"
    "                        their ownership: it stays out of the company's "
    "stock\n                        valuation, and it cannot be moved onto "
    "another job\n                        without an authorised transfer. "
    "Creating the store\n                        moves nothing and changes "
    "nobody's ownership.":
        "المواد التي يسلّمها العميل مجاناً تُحفظ هنا\n"
        "                        تحت ملكيته: تبقى خارج تقييم مخزون "
        "الشركة،\n                        ولا يمكن نقلها إلى وظيفة "
        "أخرى\n                        دون تحويل مصرّح. وإنشاء "
        "المخزن\n                        لا ينقل شيئاً ولا يغيّر ملكية أحد.",
    "Movement schedule read from posted entries. Classification between "
    "operating, investing and financing is the accountant's judgement.":
        "جدول حركة مقروء من القيود المرحّلة. والتصنيف بين التشغيلي "
        "والاستثماري والتمويلي اجتهاد المحاسب.",
    "The Cash Movement sheet is a movement schedule read from the ledger. "
    "Classifying cash flows between operating, investing and financing "
    "remains the accountant's judgement.":
        "ورقة الحركة النقدية جدول حركة مقروء من دفتر الأستاذ. وتصنيف "
        "التدفقات بين التشغيلي والاستثماري والتمويلي يبقى اجتهاد المحاسب.",
    "No task on %(project)s carries an item reference and an agreed quantity, "
    "so there is nothing to measure. A board planned from an accepted "
    "quotation does.":
        "لا مهمة على %(project)s تحمل مرجع بند وكمية متفق عليها، فلا شيء "
        "يُقاس. واللوح المخطط من عرض سعر مقبول يحملهما.",
    "One bilingual workbook for the external auditor: statements,\n"
    "                    trial balance, ledger, ageing, assets and the audit "
    "trail —\n                    all read from posted entries.":
        "ملف واحد ثنائي اللغة للمدقق الخارجي: القوائم،\n"
        "                    وميزان المراجعة، ودفتر الأستاذ، والأعمار، "
        "والأصول، ومسار التدقيق —\n                    كلها مقروءة من القيود "
        "المرحّلة.",
    "One per line. Every task card in this stage is raised\n"
    "                        carrying them, and refuses to close while any "
    "is\n                        unticked - so the checklist is a record of "
    "what was\n                        checked, by whom, not a note in a "
    "description.":
        "واحد في كل سطر. كل بطاقة مهمة في هذه المرحلة تُرفع\n"
        "                        حاملةً لها، وترفض الإغلاق وأي منها\n"
        "                        غير مؤشّر - فتكون القائمة سجلاً لما\n"
        "                        فُحص، وبمن فحصه، لا ملاحظة في وصف.",
    "Confirming a quotation on this cycle raises these as\n"
    "                    drafts on the job. Each mandatory one holds this "
    "stage's\n                    work until it comes back approved - a "
    "drawing nobody\n                    remembered to raise is a drawing "
    "that never blocked\n                    anything.":
        "تأكيد عرض سعر على هذه الدورة يرفع هذه\n"
        "                    مسوّدات على الوظيفة. وكل إلزامي منها يحجز أعمال "
        "هذه\n                    المرحلة حتى يعود معتمداً - والمخطط الذي لم "
        "يتذكره\n                    أحد مخطط لم يحجز\n                    "
        "شيئاً أبداً.",
    "Pool %(pool)s uses %(driver)s, but every project measures zero on it in "
    "this period, so there is no defensible way to split %(amount)s.":
        "المجمع %(pool)s يستخدم %(driver)s، وكل المشاريع تقيس صفراً عليه في "
        "هذه الفترة، فلا طريقة يمكن الدفاع عنها لتقسيم %(amount)s.",
    "Revenue recognised less value certified. Positive is a contract asset "
    "(work done but not yet billed); negative is a contract liability (billed "
    "ahead of the work).":
        "الإيراد المعترف به ناقص القيمة المشهودة. الموجب أصل عقد (عمل أُنجز "
        "ولم يُفوتر)؛ والسالب التزام عقد (فوترة سبقت العمل).",
    "Share of the pool to spread. Below 100 leaves the rest at head office, "
    "which is normal when part of the cost is genuinely corporate.":
        "نسبة المجمع التي تُوزّع. وما دون ١٠٠ يترك الباقي في المركز الرئيسي، "
        "وهو طبيعي عندما يكون جزء من التكلفة مركزياً فعلاً.",
    "Signed, as Odoo accrues it: positive is goods awaiting a bill, negative "
    "is billed ahead of receipt - an adjustment owed, not a zero.":
        "بالإشارة كما يستحقها أودو: الموجب مواد تنتظر فاتورة، والسالب فوترة "
        "سبقت الاستلام - تسوية واجبة، لا صفر.",
    "Take each item's quantity from the task the site                        "
    "       updates, instead of typing the same measurement                  "
    "             a second time.":
        "خذ كمية كل بند من المهمة التي يحدّثها                               "
        "الموقع، بدل كتابة القياس نفسه                               مرة "
        "ثانية.",
    "The approved version this line belongs to. Lines carrying no version are "
    "the budget as it stood before versions existed; they are counted, and no "
    "approval has been invented for them.":
        "الإصدار المعتمد الذي يتبعه هذا السطر. والسطور بلا إصدار هي الميزانية "
        "كما كانت قبل وجود الإصدارات؛ تُحسب، ولم يُختلق لها اعتماد.",
    "The bill of quantities a job of this kind is priced from. A quotation "
    "raised from an opportunity carrying this cycle opens with it already "
    "loaded, so the estimator prices the items instead of typing them.":
        "جدول الكميات الذي تُسعّر منه وظيفة من هذا النوع. وعرض السعر المرفوع "
        "من فرصة تحمل هذه الدورة يُفتح وهو محمّل، فيسعّر المقدِّر البنود بدل "
        "كتابتها.",
    "The bill of quantities of %(name)s totals %(boq)s against a contract "
    "value of %(value)s. On a lump sum contract the schedule of values must "
    "equal the contract.":
        "جدول كميات %(name)s مجموعه %(boq)s مقابل قيمة عقد %(value)s. وفي "
        "العقد المقطوع يجب أن يساوي جدول القيم العقد.",
    "The bill of quantities reference the customer sees, such as A1 or 2.3. "
    "The quantity, unit, rate and amount are the order line's own: there is "
    "no second price table to disagree with the total.":
        "مرجع جدول الكميات الذي يراه العميل، مثل A1 أو 2.3. والكمية والوحدة "
        "والسعر والقيمة من سطر الأمر نفسه: فلا جدول أسعار ثانٍ يخالف الإجمالي.",
    "The ceiling for this custody. Funding is refused while it is zero: that "
    "control stopped an unlimited custody being funded in testing.":
        "سقف هذه الأمانة. ويُرفض التمويل وهو صفر: هذا الضبط أوقف تمويل أمانة "
        "بلا حد في الاختبار.",
    "The cost structure and budget were not copied: you do not have the right "
    "to keep a cost hierarchy. Ask someone who does to copy them onto this "
    "project.":
        "لم يُنسخ هيكل التكلفة ولا الميزانية: لا تملك صلاحية إدارة تسلسل "
        "تكلفي. اطلب من يملكها أن ينسخهما على هذا المشروع.",
    "The cycle a new opportunity and a new quotation start with. A contractor "
    "builds the same kind of job most of the time, so picking it by hand on "
    "every one is a step that only ever gets forgotten.":
        "الدورة التي تبدأ بها كل فرصة وكل عرض سعر جديد. المقاول ينفّذ النوع "
        "نفسه من الوظائف في معظم وقته، فاختيارها يدوياً في كل واحدة خطوة لا "
        "تُنسى إلا دائماً.",
    "The defects liability period on %(name)s runs until %(until)s. A final "
    "handover before it ends releases the company from defects it still "
    "carries.":
        "فترة الضمان على %(name)s تمتد إلى %(until)s. والتسليم النهائي قبل "
        "انتهائها يُعفي الشركة من عيوب ما زالت تحملها.",
    "The defects liability period runs until %(until)s. Releasing the "
    "retention before then gives up the only security the company holds over "
    "the defects.":
        "فترة الضمان تمتد إلى %(until)s. وفك المحتبس قبلها تخلٍّ عن الضمانة "
        "الوحيدة التي تحملها الشركة على العيوب.",
    "The payment stages of %(name)s add up to %(total).2f%%. They must add up "
    "to 100%%, or the contract is either left part-certified or over-billed.":
        "مراحل الدفع في %(name)s مجموعها %(total).2f%%. ويجب أن تساوي "
        "١٠٠%%، وإلا بقي العقد مشهوداً جزئياً أو مفوتراً بالزيادة.",
    "The reason this quotation was chosen over the alternatives compared with "
    "it - price, delivery, terms, or a condition the others could not meet.":
        "سبب اختيار هذا العرض على البدائل المقارنة به - السعر أو التسليم أو "
        "الشروط أو شرط لم تستطع غيره الوفاء به.",
    "The reference this drawing carries on every job, such as STR-101. The "
    "job's own prefix is not added: a register is read across jobs as well as "
    "within one.":
        "المرجع الذي يحمله هذا المخطط في كل وظيفة، مثل STR-101. ولا تُضاف "
        "بادئة الوظيفة: السجل يُقرأ عبر الوظائف كما يُقرأ داخل الواحدة.",
    "The share of the contract this stage pays for. It is what the payment "
    "schedule is built from on the quotation; from then on the line's own "
    "amount is what is billed, because that is the figure the customer "
    "agreed.":
        "نسبة العقد التي تدفع هذه المرحلة مقابلها. ومنها يُبنى جدول الدفعات "
        "على عرض السعر؛ وبعدها تكون قيمة السطر نفسها هي ما يُفوتر، لأنها "
        "الرقم الذي وافق عليه العميل.",
    "The terms this contract was agreed on, copied from the accepted "
    "quotation. Changing the company's terms template afterwards does not "
    "change an agreement already made.":
        "الشروط التي اتُّفق عليها هذا العقد، منسوخة من عرض السعر المقبول. "
        "وتغيير قالب شروط الشركة بعدها لا يغيّر اتفاقاً عُقد.",
    "The value agreed before any variation. Stamped the first time a "
    "variation is approved, and never overwritten after: the only figure "
    "worth comparing a final account against.":
        "القيمة المتفق عليها قبل أي أمر تغيير. تُثبّت أول مرة يُعتمد فيها أمر "
        "تغيير، ولا تُكتب فوقها بعدها: وهي الرقم الوحيد الذي يستحق أن يُقارن "
        "به الحساب الختامي.",
    "These three are deliberately separate. Adding the\n"
    "                        remaining commitment to the goods received and "
    "not\n                        invoiced would count the same money twice: "
    "ordered\n                        less <b>received</b> is the commitment, "
    "and what has\n                        been received but not billed "
    "stands on its own. A\n                        negative figure means "
    "billed ahead of receipt - an\n                        adjustment owed, "
    "shown rather than hidden.":
        "الثلاثة مفصولة بقصد. فإضافة\n"
        "                        الالتزام المتبقي إلى المواد المستلمة "
        "وغير\n                        المفوترة تحسب المال نفسه مرتين: "
        "المطلوب\n                        ناقص <b>المستلم</b> هو الالتزام، "
        "وما\n                        استُلم ولم يُفوتر يقف وحده. "
        "والرقم\n                        السالب يعني فوترة سبقت الاستلام "
        "-\n                        تسوية واجبة، تُعرض ولا تُخفى.",
    "This period's value is negative. An ordinary certificate cannot reduce "
    "what was certified: raise a correction, which credits the difference and "
    "leaves the posted certificate untouched.":
        "قيمة هذه الفترة سالبة. والشهادة العادية لا تخفّض ما شُهد به: ارفع "
        "تصحيحاً، يُقيّد الفرق دائناً ويترك الشهادة المرحّلة كما هي.",
    "Total value of work executed from the start of the contract to the end "
    "of this period. Measured from the bill of quantities where the contract "
    "has one; typed where it has not.":
        "إجمالي قيمة الأعمال المنفَّذة من بداية العقد إلى نهاية هذه الفترة. "
        "تُقاس من جدول الكميات حيث يملك العقد جدولاً؛ وتُكتب حيث لا يملك.",
    "A certificate that corrects an over-measure on an earlier one. It may "
    "reduce the cumulative figure, and it is billed as a credit note. The "
    "certificate it corrects is left untouched.":
        "شهادة تصحّح قياساً زائداً على شهادة سابقة. يمكنها أن تخفّض الرقم "
        "التراكمي، وتُفوتر كإشعار دائن. والشهادة التي تصحّحها تُترك كما هي.",
    "checks are not ticked. The task will not close until\n"
    "                        they are: a task finished with blank checks says "
    "a\n                        supervisor accepted work nobody looked at.":
        "فحصاً غير مؤشّر. والمهمة لا تُغلق حتى\n"
        "                        تُؤشّر: مهمة تُنهى بفحوص فارغة تقول "
        "إن\n                        مشرفاً قبِل عملاً لم ينظر إليه أحد.",
    "%(label)s (%(code)s) is of receivable type. Odoo allows only the "
    "payment-term line to be receivable on a customer invoice, so this "
    "account must be another current asset.":
        "%(label)s (%(code)s) من نوع مدين. وأودو لا يسمح إلا لسطر شرط الدفع "
        "أن يكون مديناً على فاتورة العميل، فيجب أن يكون هذا الحساب أصلاً "
        "متداولاً آخر.",
    "%(names)s %(verb)s already confirmed. Choosing this quotation would not "
    "undo that, and nothing here will cancel a committed order: settle it "
    "with the vendor first.":
        "%(names)s مؤكدة بالفعل. واختيار هذا العرض لا يعكس ذلك، ولا شيء هنا "
        "يلغي أمراً مُلتزماً به: سوّه مع المورّد أولاً.",
    "%(names)s already carries the customer's recorded acceptance. It is the "
    "evidence and is not edited: if it was recorded wrongly, say so in the "
    "chatter and raise a revision.":
        "%(names)s يحمل قبول العميل المسجّل. وهو الإثبات ولا يُعدّل: إن سُجّل "
        "خطأً فقل ذلك في المحادثة وارفع تعديلاً.",
    "%(pools)s was already allocated for an overlapping period by %(run)s "
    "(%(start)s to %(end)s). Allocating again would double the charge to the "
    "projects.":
        "%(pools)s وُزّع لفترة متقاطعة بالدورة %(run)s (من %(start)s إلى "
        "%(end)s). والتوزيع ثانيةً يضاعف التحميل على المشاريع.",
    "<p>%(count)s drawing(s) raised as drafts, from what a job on %(cycle)s "
    "is required to produce. Each one holds its stage's work until it comes "
    "back approved.</p>":
        "<p>رُفع %(count)s مخطط كمسوّدات، من المطلوب إنتاجه في وظيفة على "
        "%(cycle)s. وكل واحد يحجز أعمال مرحلته حتى يعود معتمداً.</p>",
    "<p>%(loc)s created for %(owner)s. Receive the free-issued material into "
    "it with the Owner set, and it stays out of the company's valuation.</p>":
        "<p>أُنشئ %(loc)s لـ%(owner)s. استلم المواد المسلّمة مجاناً فيه مع "
        "تحديد المالك، فتبقى خارج تقييم الشركة.</p>",
    "<p>%(loc)s created for %(owner)s.</p><p><b>The Consignment setting is "
    "not switched on.</b> Until it is, the Owner field does not appear and "
    "the material cannot be marked as the client's - it would be valued as "
    "ours. Enable it in Inventory settings.</p>":
        "<p>أُنشئ %(loc)s لـ%(owner)s.</p><p><b>إعداد الأمانة غير مُفعّل.</b> "
        "وحتى يُفعّل، لا يظهر حقل المالك ولا يمكن تأشير المواد كملك للعميل - "
        "وستُقيَّم كملكنا. فعّله في إعدادات المخزون.</p>",
    "<p><b>Rejected work has already been certified.</b></p><p>%(ref)s "
    "rejects %(qty)s of %(item)s, and %(certified)s of that item is on a "
    "posted certificate. The posted certificate is unchanged and will not be "
    "edited.</p><p>Finding: %(finding)s</p><p>This needs a decision: raise a "
    "correction certificate to reduce the measure, recover it against the "
    "next one, or waive the rejection with a reason.</p>":
        "<p><b>العمل المرفوض مشهود به بالفعل.</b></p><p>%(ref)s يرفض %(qty)s "
        "من %(item)s، و%(certified)s من هذا البند على شهادة مرحّلة. والشهادة "
        "المرحّلة لم تتغيّر ولن تُعدّل.</p><p>الملاحظة: "
        "%(finding)s</p><p>وهذا يحتاج قراراً: ارفع شهادة تصحيح لتخفيض القياس، "
        "أو استرده على التالية، أو تجاوز الرفض بسبب مكتوب.</p>",
    "<p>Chosen over %(count)s alternative(s) by %(user)s.</p><p>Reason: "
    "%(reason)s</p><p>This records the choice. The order is not confirmed by "
    "it.</p>":
        "<p>اختاره %(user)s على %(count)s عرضاً بديلاً.</p><p>السبب: "
        "%(reason)s</p><p>وهذا يسجّل الاختيار. ولا يُؤكَّد الأمر به.</p>",
    "<p>Payment schedule set on the bill of quantities. Nothing was added or "
    "removed: each item now says which stage it is paid on.</p><ul>%s</ul>":
        "<p>ضُبط جدول الدفعات على جدول الكميات. ولم يُضف شيء ولم يُحذف: كل "
        "بند يقول الآن على أي مرحلة يُدفع.</p><ul>%s</ul>",
    "<p>Project closed by %(user)s.</p><p>Original %(orig)s + variations "
    "%(var)s = %(final)s. Certified %(cert)s, cost %(cost)s, margin "
    "%(margin)s (%(pct).1f%%).</p>":
        "<p>أغلق %(user)s المشروع.</p><p>الأصلي %(orig)s + أوامر التغيير "
        "%(var)s = %(final)s. المشهود %(cert)s، التكلفة %(cost)s، الهامش "
        "%(margin)s (%(pct).1f%%).</p>",
    "<p>Variation %(name)s approved: %(amount)s.</p><p>Contract value "
    "%(before)s &rarr; %(after)s. Original agreed value %(orig)s is "
    "unchanged.</p><p>%(reason)s</p>":
        "<p>اعتُمد أمر التغيير %(name)s: %(amount)s.</p><p>قيمة العقد "
        "%(before)s &rarr; %(after)s. والقيمة الأصلية المتفق عليها %(orig)s "
        "لم تتغيّر.</p><p>%(reason)s</p>",
    "Use these keywords in the title to set new tasks:\n\n"
    "        30h Allocate 30 hours to the task\n"
    "        #tags Set tags on the task\n"
    "        @user Assign the task to a user\n"
    "        ! Set the task a medium priority\n"
    "        !! Set the task a high priority\n"
    "        !!! Set the task a urgent priority\n\n"
    "        Make sure to use the right format and order e.g. Improve the "
    "configuration screen 5h #feature #v16 @Mitchell !":
        "استخدم هذه الكلمات في العنوان لتحديد المهام الجديدة:\n\n"
        "        30h تخصيص ٣٠ ساعة للمهمة\n"
        "        #tags وضع وسوم على المهمة\n"
        "        @user تعيين المهمة لمستخدم\n"
        "        ! أولوية متوسطة\n"
        "        !! أولوية عالية\n"
        "        !!! أولوية عاجلة\n\n"
        "        التزم بالصيغة والترتيب الصحيحين، مثل: تحسين شاشة الإعدادات "
        "5h #feature #v16 @Mitchell !",
}

TERMS.update(REASONS)


# ----------------------------------------------------------------------
# Field service. Its catalogue was missed because the module is installed
# on the aluminium and kitchens companies and not on contracting, which
# is the database the templates were exported from: a module that is not
# installed exports nothing. The lesson is in the README.
# ----------------------------------------------------------------------
FIELD_SERVICE = {
    "Field Service": "الخدمة الميدانية",
    "Field Service on Project & Maintenance (الخدمة الميدانية)":
        "الخدمة الميدانية على المشاريع والصيانة",
    "Site visits run as project tasks: scheduling and dispatch, worksheets, "
    "materials, time, customer signature and a service report":
        "زيارات الموقع تُدار كمهام مشروع: الجدولة والإرسال، وأوراق العمل، "
        "والمواد، والوقت، وتوقيع العميل، وتقرير خدمة",
    "Field Service Material": "مواد الخدمة الميدانية",
    "Field Service Worksheet Line": "سطر ورقة عمل الخدمة الميدانية",
    "Field Service Worksheet Template": "قالب ورقة عمل الخدمة الميدانية",
    "Service Visits": "زيارات الخدمة",
    "Service Visit": "زيارة خدمة",
    "Service Report": "تقرير الخدمة",
    "My Visits": "زياراتي",
    "Visit": "الزيارة",
    "Visit Status": "حالة الزيارة",
    "Visit Type": "نوع الزيارة",
    "Visit for %s": "زيارة لـ%s",
    "From visit %s": "من الزيارة %s",
    "Raise Service Visit": "رفع زيارة خدمة",
    "Raise Maintenance Request": "رفع طلب صيانة",
    "Worksheet": "ورقة العمل",
    "Worksheet — ورقة العمل": "ورقة العمل",
    "Worksheet Template Line": "سطر قالب ورقة العمل",
    "Worksheet Templates": "قوالب أوراق العمل",
    "Default Worksheet": "ورقة العمل الافتراضية",
    "Template": "القالب",
    "Instructions": "التعليمات",
    "Technician": "الفني",
    "Equipment": "المعدة",
    "Route": "المسار",
    "Schedule": "الجدولة",
    "Scheduled": "مجدولة",
    "Scheduled Start": "بداية الجدولة",
    "Scheduled Today": "مجدولة اليوم",
    "Planned Duration (h)": "المدة المخططة (ساعة)",
    "Time on Site (h)": "مدة الزيارة (ساعة)",
    "Dispatch": "إرسال",
    "Dispatched": "مُرسلة",
    "Dispatched by": "أرسلها",
    "Arrived": "وصل",
    "Arrived on Site": "وصل الموقع",
    "On Site": "بالموقع",
    "Left": "غادر",
    "Complete Visit": "إتمام الزيارة",
    "Cancel Visit": "إلغاء الزيارة",
    "Completed": "مكتملة",
    "Customer Signature": "توقيع العميل",
    "Record Signature": "تسجيل التوقيع",
    "Signed by": "وقّعها",
    "Site Address": "عنوان الموقع",
    "Materials Used": "المواد المستخدمة",
    "Source Order": "أمر المصدر",
    "Subtotal": "المجموع الجزئي",
    "Unit Cost": "تكلفة الوحدة",
    "Analytic Line": "سطر تحليلي",
    "Answer Check": "إجابة: تأشير",
    "Answer Done": "إجابة: منجز",
    "Answer Measure": "إجابة: قياس",
    "Answer Text": "إجابة: نص",
    "Answer Type": "نوع الإجابة",
    "Text": "نص",
    "Pass / fail": "ناجح / راسب",
    "Fail": "راسب",
    "Required": "إلزامي",
    "Inspection": "فحص",
    "Installation": "تركيب",
    "Installation — التركيب": "التركيب",
    "Repair": "إصلاح",
    "Preventive Maintenance": "صيانة وقائية",
    "Warranty Call": "زيارة ضمان",
    "Service call — زيارة صيانة": "زيارة صيانة",
    "Fault reported by customer — العطل كما وصفه العميل":
        "العطل كما وصفه العميل",
    "Fault confirmed on site — تأكيد العطل بالموقع": "تأكيد العطل بالموقع",
    "Measurements verified against drawing — التحقق من المقاسات مقابل "
    "المخطط": "التحقق من المقاسات مقابل المخطط",
    "Fixings and anchors torqued — ربط المثبتات والمراسي":
        "ربط المثبتات والمراسي",
    "Sealant and finishing complete — إتمام العزل والتشطيب":
        "إتمام العزل والتشطيب",
    "Site ready and access granted — الموقع جاهز والدخول متاح":
        "الموقع جاهز والدخول متاح",
    "Site cleared and handed over — تنظيف الموقع والتسليم":
        "تنظيف الموقع والتسليم",
    "Tested and working — الاختبار والتشغيل": "الاختبار والتشغيل",
    "Check / البند": "البند",
    "Material / المادة": "المادة",
    "<strong>Arrived / الوصول</strong>": "<strong>الوصول</strong>",
    "<strong>Customer / العميل</strong>": "<strong>العميل</strong>",
    "<strong>Left / المغادرة</strong>": "<strong>المغادرة</strong>",
    "<strong>Reference / المرجع</strong>": "<strong>المرجع</strong>",
    "<strong>Site / الموقع</strong>": "<strong>الموقع</strong>",
    "<strong>Technician / الفني</strong>": "<strong>الفني</strong>",
    "<strong>Technicians / الفنيون</strong>": "<strong>الفنيون</strong>",
    "<strong>Time on site / مدة الزيارة</strong>":
        "<strong>مدة الزيارة</strong>",
    "'Service Report - %s' % object.name": "'تقرير خدمة - %s' % object.name",
    "Fsm Dispatched On": "تاريخ الإرسال",
    "Fsm Material": "مادة الخدمة الميدانية",
    "Fsm Material Cost": "تكلفة المواد",
    "Fsm Signed On": "تاريخ التوقيع",
    "Fsm Task Count": "عدد الزيارات",
    "Fsm Worksheet Done": "ورقة العمل منجزة",
    "Fsm Worksheet Line": "سطر ورقة العمل",
    "Tasks in this project are site visits.":
        "مهام هذا المشروع زيارات موقع.",
    "Where the technician goes. Defaults to the customer.":
        "إلى أين يذهب الفني. والافتراضي عنوان العميل.",
    "Copied onto a visit when it is scheduled, unless the visit names its "
    "own.":
        "تُنسخ على الزيارة عند جدولتها، إلا إذا سمّت الزيارة قالبها.",
    "Equipment this visit touches. A fault can be escalated to a maintenance "
    "request from here.":
        "المعدة التي تمسها هذه الزيارة. ويمكن تصعيد العطل إلى طلب صيانة من هنا.",
    "The order this visit was raised from. Kept separately because "
    "project.task.sale_order_id only fills in on billable projects.":
        "الأمر الذي رُفعت منه هذه الزيارة. ويُحفظ منفصلاً لأن "
        "project.task.sale_order_id لا يُملأ إلا في المشاريع القابلة للفوترة.",
    "A material quantity must be positive.": "كمية المادة يجب أن تكون موجبة.",
    "A visit cannot be completed while this is blank.":
        "الزيارة لا تُتم وهذا فارغ.",
    "Capture the customer's signature first.": "خذ توقيع العميل أولاً.",
    "Complete every check before asking the customer to sign.":
        "أكمل كل بند قبل أن تطلب توقيع العميل.",
    "Assign a technician to %s before dispatching it.":
        "عيّن فنياً لـ%s قبل إرسالها.",
    "Confirm %s before raising a service visit.":
        "أكّد %s قبل رفع زيارة خدمة.",
    "Name the equipment on %s before raising a maintenance request.":
        "سمِّ المعدة على %s قبل رفع طلب صيانة.",
    "No address on the site contact, so there is nothing to map.":
        "لا عنوان على جهة اتصال الموقع، فلا شيء يُعرض على الخريطة.",
    "No field service project is set up. Tick Field Service on the project "
    "the visits should live in.":
        "لا مشروع خدمة ميدانية مُهيّأ. أشّر «الخدمة الميدانية» على المشروع "
        "الذي تسكنه الزيارات.",
    "%(task)s - %(material)s": "%(task)s - %(material)s",
    "%(task)s still has %(count)s worksheet check(s) outstanding: %(items)s":
        "%(task)s ما زال عليها %(count)s بنداً في ورقة العمل: %(items)s",
    "%s has no scheduled start, so it cannot be scheduled.":
        "%s بلا بداية مجدولة، فلا يمكن جدولتها.",
    "%s has not been dispatched.": "%s لم تُرسل.",
    "%s has not been signed by the customer. The signature is the evidence "
    "the visit happened.":
        "%s لم يوقّعها العميل. والتوقيع هو إثبات أن الزيارة حدثت.",
    "%s is not in progress.": "%s ليست جارية.",
    "%s is not waiting to be dispatched.": "%s لا تنتظر الإرسال.",
    "<strong>Type / النوع</strong>": "<strong>النوع</strong>",
    "Record the name of the person signing.": "سجّل اسم الموقِّع.",
}

TERMS.update(FIELD_SERVICE)


# ----------------------------------------------------------------------
# The customer's payment certificate, which had no printed form until
# now. Most of its labels were already in the dictionary; these are the
# ones the new template adds.
# ----------------------------------------------------------------------
CERTIFICATE = {
    "<strong>Certificate No.</strong>": "<strong>رقم الشهادة</strong>",
    "<strong>Employer</strong>": "<strong>صاحب العمل</strong>",
    "<strong>Period</strong>": "<strong>الفترة</strong>",
    "<strong>Contract Value</strong>": "<strong>قيمة العقد</strong>",
    "<strong>This Period</strong>": "<strong>هذه الفترة</strong>",
    "<strong>Net Payable</strong>": "<strong>صافي المستحق</strong>",
    "<strong>Prepared by</strong>": "<strong>أعدّها</strong>",
    "<strong>Approved by</strong>": "<strong>اعتمدها</strong>",
    "<strong>Correction Certificate</strong>\n"
    "                            <span>— corrects </span>":
        "<strong>شهادة تصحيح</strong>\n"
        "                            <span>— تصحّح </span>",
    "Retention\n                                            (":
        "المحتبس\n                                            (",
    "<span>Amounts are in </span>": "<span>القيم بـ</span>",
    ".\n                            <span>Retention is held against the "
    "contract and\n                                  released when the "
    "defects period\n                                  ends.</span>":
        ".\n                            <span>المحتبس محتجز على العقد "
        "ويُفك\n                                  عند انتهاء فترة "
        "الضمان.</span>",
    "object.name": "object.name",
}

TERMS.update(CERTIFICATE)


# ----------------------------------------------------------------------
# التقدير: وحدة كُتبت بالعربية أصلاً، فلم يبق منها إلا ما يولّده أودو
# (أسماء الحقول المحسوبة) واسم الوحدة ووصفها القصير.
# ----------------------------------------------------------------------
ESTIMATING = {
    "Construction - Estimating": "التقدير",
    "Build the price from the cost, before the contract exists":
        "ابنِ السعر من التكلفة، قبل أن يوجد العقد",
    "Estimate": "التقدير",
    "Display Description": "الوصف المعروض",
    "Item Count": "عدد البنود",
    "Line Count": "عدد سطور التكلفة",
    "<span class=\"o_stat_text\">عرض السعر</span>":
        "<span class=\"o_stat_text\">عرض السعر</span>",
}

TERMS.update(ESTIMATING)

# The refusal and chatter messages the full .pot re-export
# surfaced on 2026-12-12. They were written in English source
# and their modules' templates were stale, so the sentences the
# blocker pattern exists to put in front of a person were being
# read in English on an ar_001 system.
BLOCKER_MESSAGES = {
    "%(amount)s of retention is still held and not released.":
        "لم يُفرَج بعد عن %(amount)s من محجوز الضمان.",
    "%(amount)s of retention is still held by the customer.":
        "ما زال العميل محتجزاً %(amount)s من محجوز الضمان.",
    "%(amount)s of the advance is still unrecovered.":
        "ما زال %(amount)s من الدفعة المقدمة غير مُسترد.",
    "%(count)s certificate(s) are still awaiting approval: %(names)s. Post or cancel them first - closing would leave a measure waiting for an approval nobody is looking for.":
        "%(count)s شهادة ما زالت تنتظر الاعتماد: %(names)s. رحّلها أو ألغِها أولاً — الإقفال يترك مقايسة تنتظر اعتماداً لا أحد ينظر إليه.",
    "%(count)s certificate(s) are still in the approval chain: %(names)s. Post or cancel them first - closing would leave a measure waiting for an approval nobody is looking for.":
        "%(count)s شهادة ما زالت في مسار الاعتماد: %(names)s. رحّلها أو ألغِها أولاً — الإقفال يترك مقايسة تنتظر اعتماداً لا أحد ينظر إليه.",
    "%(count)s certificate(s) have been certified against this bill of quantities (%(names)s). Draft would make its quantities and rates editable again, behind money already paid.":
        "%(count)s شهادة شُهد بها على جدول الكميات هذا (%(names)s). إعادته مسوّدة تجعل كمياته وأسعاره قابلة للتعديل، وخلفها مالٌ دُفع.",
    "%(count)s certificate(s) have been certified to the customer (%(names)s), and invoiced. Draft would make the schedule of values editable again, behind money already billed.":
        "%(count)s شهادة شُهد بها للعميل (%(names)s) وفُوترت. إعادته مسوّدة تجعل جدول القيم قابلاً للتعديل، وخلفه مالٌ فُوتر.",
    "%(count)s revision(s) on this note have been answered by %(partner)s: %(names)s. The answer is the proof they were issued, so the note cannot be withdrawn.":
        "%(count)s مراجعة في هذا الخطاب أجاب عنها %(partner)s: %(names)s. والإجابة هي الدليل على أنها صدرت، فلا يُسحب الخطاب.",
    "%(count)s revision(s) remain submitted: %(names)s.":
        "%(count)s مراجعة ما زالت مُقدَّمة: %(names)s.",
    "%(count)s task(s) in %(stage)s have already been closed on the strength of this approval: %(names)s. Reopening it would say that finished work was never released to be built. Raise the next revision instead.":
        "%(count)s مهمة في %(stage)s أُقفلت بناءً على هذا الإقرار: %(names)s. وإعادة فتحه تقول إن عملاً مُنجزاً لم يُفرَج عنه للتنفيذ. أصدر المراجعة التالية بدلاً من ذلك.",
    "%(item)s: the contract quantity cannot be cut to %(qty)s when %(certified)s has already been certified to the customer. Raise a variation instead.":
        "%(item)s: لا تُخفَّض كمية العقد إلى %(qty)s وقد شُهد للعميل بـ%(certified)s. أصدر أمر تغيير بدلاً من ذلك.",
    "%(item)s: the contract quantity cannot be cut to %(qty)s when %(certified)s has already been certified. Raise a variation instead.":
        "%(item)s: لا تُخفَّض كمية العقد إلى %(qty)s وقد شُهد بـ%(certified)s. أصدر أمر تغيير بدلاً من ذلك.",
    "%(item)s: the rate cannot be changed once %(certified)s has been certified against it. Raise a variation, which keeps what was already paid at the rate it was paid at.":
        "%(item)s: لا يُغيَّر السعر بعد أن شُهد بـ%(certified)s عليه. أصدر أمر تغيير، فهو يُبقي ما دُفع على السعر الذي دُفع به.",
    "%(item)s: the rate cannot be changed once %(certified)s has been certified to the customer. Raise a variation, which keeps what was billed at the rate it was billed at.":
        "%(item)s: لا يُغيَّر السعر بعد أن شُهد للعميل بـ%(certified)s. أصدر أمر تغيير، فهو يُبقي ما فُوتر على السعر الذي فُوتر به.",
    "%(name)s cannot be closed yet:\n\n%(blockers)s":
        "%(name)s لا يُقفل بعد:\n\n%(blockers)s",
    "%(name)s cannot be withdrawn:\n\n%(blockers)s":
        "%(name)s لا يُسحب:\n\n%(blockers)s",
    "%(name)s cannot go back to draft:\n\n%(blockers)s":
        "%(name)s لا يعود مسوّدة:\n\n%(blockers)s",
    "%(name)s is fully approved. Withdrawing approvals that have already been given needs the procurement approval right.":
        "%(name)s مُعتمد بالكامل. وسحب اعتمادات أُعطيت يحتاج صلاحية اعتماد المشتريات.",
    "%(name)s is on %(orders)s. A request that has been ordered is not sent back to draft: cancel the order first, or raise a new request.":
        "%(name)s على %(orders)s. والطلب الذي صدر به أمر شراء لا يُعاد مسوّدة: ألغِ الأمر أولاً، أو أصدر طلباً جديداً.",
    "%(name)s is posted: %(move)s carries the allocated cost in the ledger. Cancel the run, which reverses the entry first - a draft run with a posted entry behind it can be allocated again and charge every project twice.":
        "%(name)s مُرحَّل: %(move)s يحمل التكلفة الموزَّعة في الدفاتر. ألغِ الدفعة — فالإلغاء يعكس القيد أولاً — لأن دفعة مسوّدة خلفها قيد مُرحَّل تُوزَّع مرة أخرى فتُحمّل كل مشروع مرتين.",
    "<p>Closed with money still open:</p><ul>%s</ul>":
        "<p>أُقفل ومالٌ ما زال مفتوحاً:</p><ul>%s</ul>",
    "Bill of quantities locked": "جدول الكميات مُقفل",
    "Cancelled from %(state)s. %(count)s revision(s) remain submitted and are not withdrawn by this: %(names)s.":
        "أُلغي من %(state)s. و%(count)s مراجعة ما زالت مُقدَّمة ولا يسحبها هذا: %(names)s.",
    "Cancelled from %s.": "أُلغي من %s.",
    "Certificates certified": "شهادات مشهود بها",
    "Certificates in approval": "شهادات تحت الاعتماد",
    "Certificates in flight": "شهادات جارية",
    "Closing is refused:": "الإقفال مرفوض:",
    "Closing would leave this behind:": "الإقفال يترك خلفه:",
    "Money has been certified against this bill of quantities, so its quantities and rates are no longer the company's to edit.":
        "شُهد بمال على جدول الكميات هذا، فلم تبقَ كمياته وأسعاره ملكاً للشركة لتعديلها.",
    "Reopened from %(state)s. The answer recorded on %(date)s is cleared.":
        "أُعيد فتحه من %(state)s. والإجابة المسجَّلة في %(date)s أُلغيت.",
    "Reopening is refused:": "إعادة الفتح مرفوضة:",
    "Returned to draft from %(state)s. The bill of quantities is editable again.":
        "أُعيد مسوّدة من %(state)s. وجدول الكميات قابل للتعديل من جديد.",
    "Returned to draft from %(state)s. The schedule of values is editable again.":
        "أُعيد مسوّدة من %(state)s. وجدول القيم قابل للتعديل من جديد.",
    "Returned to draft from %s.": "أُعيد مسوّدة من %s.",
    "Returned to draft.": "أُعيد مسوّدة.",
    "Returned to draft. The review by %s is cleared and must be given again.":
        "أُعيد مسوّدة. ومراجعة %s أُلغيت ويجب أن تُعطى من جديد.",
    "Sent back to draft by %(user)s.": "أعاده %(user)s مسوّدة.",
    "Sent back to draft by %(user)s. Approvals cleared: %(stamps)s. They must be given again.":
        "أعاده %(user)s مسوّدة. والاعتمادات المُلغاة: %(stamps)s. يجب أن تُعطى من جديد.",
    "The acknowledgement by %(who)s on %(when)s is cleared: a draft note has not been received.":
        "إقرار الاستلام من %(who)s في %(when)s أُلغي: الخطاب المسوّدة لم يُستلم.",
    "What cancelling or redrafting this note will refuse, read from the same helper the refusal raises from.":
        "ما يرفضه إلغاء هذا الخطاب أو إعادته مسوّدة، مقروءاً من المصدر نفسه الذي يرفع منه الرفض.",
    "What closing or re-opening this subcontract will refuse, and what it would leave behind.":
        "ما يرفضه إقفال هذا العقد من الباطن أو إعادة فتحه، وما يتركه خلفه.",
    "What closing or reopening this contract will refuse, and what it would leave behind.":
        "ما يرفضه إقفال هذا العقد أو إعادة فتحه، وما يتركه خلفه.",
    "What reopening this revision will refuse, read from the same helper the refusal raises from.":
        "ما ترفضه إعادة فتح هذه المراجعة، مقروءاً من المصدر نفسه الذي يرفع منه الرفض.",
    "engineer": "مهندس",
    "no date": "بلا تاريخ",
    "procurement": "مشتريات",
    "project manager": "مدير مشروع",
    "the recipient": "المستلم",
}

TERMS.update(BLOCKER_MESSAGES)
