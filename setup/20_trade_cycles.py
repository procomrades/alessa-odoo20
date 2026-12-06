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
    'ألمنيوم': ("دورة تنفيذ واجهات الألمنيوم", [
        ("رفع المقاسات والمخططات التنفيذية", 0, """رفع المقاسات بالموقع
إعداد مخططات التصنيع
اعتماد العينات مع الاستشاري
اعتماد لون البودرة والزجاج"""),
        ("توريد القطاعات والزجاج", 30, """توريد قطاعات الألمنيوم
توريد الزجاج المزدوج
فحص المواد عند الاستلام
التخزين بالموقع"""),
        ("التصنيع بالورشة", 30, """قص القطاعات
تجميع الإطارات
تركيب الإكسسوارات والمفصلات
فحص التجميع قبل النقل"""),
        ("التركيب بالموقع", 30, """تثبيت الإطارات
تركيب الزجاج
أعمال السيليكون والعزل
ضبط الفتحات والأقفال"""),
        ("الاختبار والتسليم", 10, """اختبار تسريب المياه
تنظيف الواجهة
تسليم الضمان وكتيب الصيانة"""),
    ]),
    'مطابخ': ("دورة تنفيذ المطابخ", [
        ("المعاينة والتصميم", 0, """رفع مقاسات الموقع
التصميم ثلاثي الأبعاد
اعتماد التصميم مع العميل
اعتماد الخامات والألوان"""),
        ("التصنيع", 40, """قص الألواح
تجميع الوحدات
تركيب المفصلات والمجاري
فحص الوحدات قبل النقل"""),
        ("التركيب", 40, """تركيب الوحدات السفلية
تركيب الوحدات العلوية
تركيب أسطح الكوريان
تركيب حوض الجلي والخلاط"""),
        ("التشغيل والتسليم", 20, """تركيب الأجهزة
ضبط الأبواب والأدراج
التنظيف النهائي
تسليم الضمان"""),
    ]),
}

Cycle = env['construction.cycle']
trade = next((k for k in CYCLES if k in env.company.name), None)
if not trade:
    print(f"{env.company.name}: no trade cycle defined for this company")
else:
    title, stages = CYCLES[trade]
    cycle = Cycle.search([('name', '=', title)], limit=1)
    if not cycle:
        cycle = Cycle.create({'name': title})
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

env.cr.commit()
