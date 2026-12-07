"""A delivery cycle per trade. Idempotent.

The villa cycle ships with the module because contracting is where it was
written. Aluminium and kitchens run the same idea over their own stages:
a façade is measured, fabricated, glazed and handed over; a kitchen is
surveyed, manufactured, installed and commissioned.

Percentages follow how each trade is actually paid in Kuwait - aluminium
weights fabrication heavily because the material is bought up front, a
kitchen weights manufacture for the same reason.

Run:  odoo shell -d <db> < 20_trade_cycles.py
"""
from odoo import Command

CYCLES = {
    'مقاولات': ("دورة تنفيذ فيلا سكنية", [
        ("التصميم واعتماد المخططات", 0, """اعتماد المخططات المعمارية
اعتماد المخططات الإنشائية
إصدار إجازة البناء من البلدية
تسليم الموقع للمقاول"""),
        ("الحفر والردم والأساسات", 20, """الحفر حتى منسوب التأسيس
صب القواعد
العزل تحت الأرضيات
الردم والدك على طبقات"""),
        ("الهيكل الخرساني", 30, """تسليح وصب الأعمدة
تسليح وصب السقف الأرضي
تسليح وصب السقف الأول
فحص الخرسانة واعتماد المكعبات"""),
        ("البلوك واللياسة", 20, """بناء البلوك الداخلي والخارجي
تأسيس الكهرباء والصحي داخل الجدران
اللياسة الداخلية
اللياسة الخارجية"""),
        ("الأعمال الكهربائية والصحية", 15, """تمديد الكهرباء وتأسيس اللوحات
تمديدات الصرف الصحي والتغذية
تأسيس التكييف
اختبار الضغط والتسريب"""),
        ("التشطيبات والتسليم", 15, """الأرضيات والسيراميك
الدهانات
الأبواب والنوافذ
التنظيف النهائي وتسليم المفتاح
تسليم مخططات ما بعد التنفيذ"""),
    ]),
    'ألمنيوم': ("دورة تنفيذ واجهات الألمنيوم", [
        ("رفع المقاسات والمخططات التنفيذية", 0, """رفع مقاسات الفتحات بالليزر، بثلاث نقاط لكل ضلع
قياس انحراف الواجهة عن الرأسي وتسجيله على المخطط
إعداد مخططات التصنيع والمقاطع وتفاصيل التثبيت
حساب سماكة الزجاج ومقاومته لأحمال الرياح
اعتماد العينات مع الاستشاري: القطاع والزجاج والكاوتش
اعتماد رقم لون الدهان ودرجة لمعانه
اعتماد مخططات التنفيذ قبل إصدار أمر التوريد"""),
        ("توريد القطاعات والزجاج", 30, """مطابقة القطاعات الواردة للسماكة والسبيكة المعتمدة
قياس سماكة طبقة الدهان بالميكرون
فحص الزجاج: السماكة والطبقة العازلة والمسافة البينية
فحص الزجاج بصريّاً من الكسر وتهشّم الحواف والتشويه
فحص شهادات المنشأ ومطابقة المواصفة
تسجيل الكميات المستلمة مقابل أمر الشراء
التخزين بالموقع رأسياً على حوامل، بعيداً عن الرطوبة"""),
        ("التصنيع بالورشة", 30, """قص القطاعات حسب جدول القص المعتمد
تجهيز فتحات الصرف والتهوية في الإطار
تجميع الإطارات وضبط التعامد بقياس الأقطار
تركيب الكاوتش والفواصل المطاطية بامتداد متصل
تركيب الإكسسوارات والمفصلات والأقفال
تركيب الزجاج وختم الحواف بالسيليكون الإنشائي
فحص كل وحدة ورقمها وتصويرها قبل النقل"""),
        ("التركيب بالموقع", 30, """فحص مناسيب الفتحات واستقامتها قبل التثبيت
تثبيت المراسي بعدد ومسافات المخطط، وشدّ البراغي بالعزم المحدد
تركيب الإطارات وضبط الرأسية والأفقية بالميزان
تركيب الزجاج وتثبيت الحوامل والقمط
تنفيذ السيليكون وفواصل التمدد بعرض منتظم
ضبط الفتحات والأقفال وتجربة الفتح والإغلاق
تغطية القطاعات بحماية مؤقتة حتى التسليم"""),
        ("الاختبار والتسليم", 10, """اختبار تسرب المياه برشّ الواجهة بالضغط المحدد
اختبار تسرب الهواء ومقارنة النتيجة بالمواصفة
فحص فواصل السيليكون من الفراغات والتشققات
فحص القطاعات من الخدوش وفروق اللون
تنظيف الواجهة وإزالة الحماية المؤقتة
تسليم مخططات ما بعد التنفيذ
تسليم كتيب الصيانة والضمان وتوقيع محضر التسليم"""),
    ]),
    'مطابخ': ("دورة تنفيذ المطابخ", [
        ("المعاينة والتصميم", 0, """رفع مقاسات الفتحات والجدران بثلاث نقاط لكل ضلع
تثبيت مواقع التغذية والصرف والكهرباء ومخرج الشفاط على المخطط
تأكيد منسوب سطح العمل مع العميل: 85–90 سم
تثبيت اتجاه فتح الأبواب والأدراج ومواقع الأجهزة
تسليم التصميم ثلاثي الأبعاد ومخطط التوزيع المقاس
اعتماد العميل خطيّاً على التصميم النهائي، بتاريخ وتوقيع
اعتماد عينات الواجهة وسطح العمل واللون بالتوقيع"""),
        ("التصنيع", 40, """مطابقة أمر التصنيع لمقاسات الموقع المعتمدة قبل القص
قص الألواح وشريط الحرف بالسماكة المعتمدة
ختم الحواف والمقاطع المكشوفة ضد الرطوبة
تجميع الهياكل وضبط التعامد بقياس الأقطار
تركيب المفصلات والمجاري الهيدروليك بالعدد المعتمد
قص سطح الكوارتز وتجهيز فتحة الحوض والمسطّح
فحص الوحدات ورقمها وتصويرها قبل النقل"""),
        ("التركيب", 40, """فحص استواء الأرضية والجدران قبل التثبيت
تركيب الوحدات السفلية وتسوية الأقدام بالميزان
تثبيت الوحدات العلوية على مسار حامل بالمنسوب المعتمد
تركيب سطح الكوارتز وختم اللحامات
تركيب حوض الجلي والخلاط واختبار التسريب
تمرير تمديدات الكهرباء ومخرج الشفاط حسب المخطط
تغطية الأسطح بحماية مؤقتة حتى التسليم"""),
        ("التشغيل والتسليم", 20, """توصيل الأجهزة وتجربة تشغيل كل جهاز
ضبط الأبواب والأدراج: تعامد وخلوص متساوٍ
تجربة المجاري الهيدروليك إغلاقاً بطيئاً
فحص الواجهات من الخدوش وفروق اللون
التنظيف النهائي وإزالة الحماية المؤقتة
تسليم كتيب الضمان ووثائق الأجهزة
توقيع العميل على محضر التسليم وقائمة الملاحظات"""),
    ]),
}


# the plan hangs on a project, and the project comes from a line whose product
# creates one: without this, confirming the order plans nothing
WORKS = {
    'مقاولات': ("أعمال إنشائية — عقد مقاولات", 8125.0),
    'ألمنيوم': ("توريد وتركيب واجهات ألمنيوم", 17400.0),
    'مطابخ': ("تصنيع وتركيب مطبخ", 4500.0),
}

# A stage's checklist is this file's to define, and deepening it here should
# reach a database that was seeded from an earlier version. It overwrites
# whatever text the stage carries, so set it to False before running if
# somebody has edited a checklist in the interface and wants it kept.
REFRESH_CHECKLISTS = True

Cycle = env['construction.cycle']
trade = next((k for k in CYCLES if k in env.company.name), None)
if not trade:
    print(f"{env.company.name}: no trade cycle defined for this company")
else:
    title, stages = CYCLES[trade]
    cycle = Cycle.search([('name', '=', title)], limit=1)
    if not cycle:
        cycle = Cycle.create({'name': title})
    if cycle.stage_ids and REFRESH_CHECKLISTS:
        by_name = {s.name: s for s in cycle.stage_ids}
        changed = 0
        for name, _percent, checklist in stages:
            stage = by_name.get(name)
            if stage and (stage.checklist or '') != checklist:
                stage.checklist = checklist
                changed += 1
        if changed:
            print(f"  refreshed the checklist of {changed} stage(s)")
    if not cycle.stage_ids:
        cycle.stage_ids = [Command.create({
            'sequence': (index + 1) * 10,
            'name': name,
            'checklist': checklist,
            'is_payment_stage': bool(percent),
            'payment_percent': percent,
        }) for index, (name, percent, checklist) in enumerate(stages)]
    print(f"\n{env.company.name}: {cycle.name}")
    for stage in cycle.stage_ids:
        pay = f"{stage.payment_percent:>5.0f}%" if stage.is_payment_stage else "    -"
        print(f"  {stage.name[:34]:<36}{pay}   "
              f"{len((stage.checklist or '').splitlines())} works")
    print(f"  {'payment stages total':<36}{cycle.payment_percent_total:>5.0f}%")

    name, price = WORKS[trade]
    Product = env['product.template']
    works = Product.search([('name', '=', name)], limit=1)
    values = {
        'name': name, 'type': 'service',
        'service_tracking': 'project_only',
        'list_price': price, 'invoice_policy': 'order',
    }
    if works:
        works.write(values)
    else:
        works = Product.create(values)
    print(f"  works product: {works.name} ({works.list_price:,.3f}) "
          f"creates a project: {works.service_tracking == 'project_only'}")

env.cr.commit()
