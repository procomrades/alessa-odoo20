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
    "Alessa Construction — One App": "العيسي للمقاولات - تطبيق واحد",
    "Alessa Construction Desk": "منصة العمل - مقاولات العيسي",
    "Alessa Project Lifecycle": "دورة حياة المشروع",
    "Alessa Work Inspection": "فحص الأعمال",
    "Alessa Drawing Cycle Gate": "بوابة مخططات المرحلة",
    "Alessa - Contracting Delivery Cycle": "دورة تنفيذ المقاولات",
    "Alessa - Delivery Cycle Billing": "فوترة دورة التنفيذ",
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
    "Built, by value": "المنفَّذ بالقيمة",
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
    "Alessa - BoQ to Cost Node": "ربط جدول الكميات بعقد التكلفة",
    "Alessa Construction Bridge": "جسر تطبيق المقاولات",
    "Alessa Kuwait Villa Quotation Templates": "قوالب عروض الفلل - الكويت",
    "Alessa Owner Materials": "مواد المالك",
    "Alessa Purchase Selection": "اختيار عروض الشراء",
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
    "New": "جديد",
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
