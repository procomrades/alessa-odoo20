"""قالب أوشن هوم: فيلا مفتاح كامل، وتقدير يُعيد إنتاج ورقتهم بالفلس.

مبني على ملف تسعير حقيقي (طلال الشليمي — أوشن هوم للمقاولات): ١٦ بنداً،
١٦٣ سطراً، إجمالي تكلفة ١٣٨٬٣٥٥٫٣٧٨ د.ك وبعد ٢٥٪ ← ١٧٢٬٩٤٤٫٢٢٣ د.ك.

وهذا هو اختبار القبول للوحدة: الكميات لا تُكتب هنا، بل تُشتق من ستة
محرّكات، والسكربت يرفض أن ينجح إن لم يطابق الرقمين. تصميم يطابق ورقة
حقيقية بالتقريب لا يُصدَّق.

    odoo shell -d <database> < setup/demo/seed_ocean_home_estimate.py
"""

from odoo import Command

TEMPLATE = "فيلا سكنية مفتاح كامل — أوشن هوم"

# الرمز، الاسم، القيمة الافتراضية، الوحدة
DRIVERS = [
    ('BUILT', "مسطح البناء", 960.0, "م²"),
    ('PLOT', "مساحة الأرض", 400.0, "م²"),
    ('SURFACE', "مساحة الأسطح والواجهات", 1400.0, "م²"),
    ('SANITARY', "عدد القطع الصحية", 16.0, "قطعة"),
    ('MONTHS', "مدة المشروع", 18.0, "شهر"),
    ('LIFT', "عدد المصاعد", 1.0, "مصعد"),
]

# (العنصر، الوصف، المورّد، رمز المحرّك، المعامل، المقسوم، كمية ثابتة،
#  الوحدة، تكلفة الوحدة)
ITEMS = [
    ('BOQ-001', "أعمال تجهيز الموقع والمصاريف الإدارية",
     "تجهيز الموقع والمصاريف التشغيلية والإدارية للمشروع", False, [
         ('equipment', "توانكي مياه للموقع", "أوشن هوم", None, 1, 1, 1,
          "مقطوعية", 120.0),
         ('equipment', "مضخات مياه للموقع", "أوشن هوم", None, 1, 1, 1,
          "مقطوعية", 45.0),
         ('services', "لوحة المشروع", "أوشن هوم", None, 1, 1, 1,
          "مقطوعية", 200.0),
         ('services', "استلام حدود القسيمة", "أوشن هوم", None, 1, 1, 1,
          "مقطوعية", 25.0),
         ('general', "خيمة وتجهيزات الموقع", "أوشن هوم", None, 1, 1, 1,
          "مقطوعية", 80.0),
         ('general', "اشتراكات كهرباء ومياه", "أوشن هوم", 'MONTHS', 1, 1, 0,
          "شهر", 80.0),
         ('general', "حارس الموقع", "أوشن هوم", 'MONTHS', 1, 1, 0,
          "شهر", 150.0),
         ('general', "مصاريف مكتبية", "أوشن هوم", 'MONTHS', 1, 1, 0,
          "شهر", 250.0),
     ]),
    ('BOQ-002', "أعمال الحفر والتدعيم وسحب المياه",
     "الحفر والدفان والتدعيم وسحب المياه عند الحاجة", False, [
         ('equipment', "أعمال الحفر والدفان", "تقدير أوشن هوم", 'PLOT',
          1, 1, 0, "م²", 2.0),
         ('services', "أعمال التدعيم — تسعّر بعد تقرير التربة عند الحاجة",
          "يحدّد لاحقاً", None, 1, 1, 1, "مقطوعية", 0.0),
         ('services', "سحب المياه — تسعّر بعد معاينة منسوب المياه عند الحاجة",
          "يحدّد لاحقاً", None, 1, 1, 1, "مقطوعية", 0.0),
     ]),
    ('BOQ-003', "أعمال الخرسانة المسلحة",
     "الهيكل الخرساني والشدة والحدادة والخرسانة", False, [
         ('material', "توريد أخشاب الشدات", "تقدير أوشن هوم", 'PLOT',
          1, 1, 0, "م²", 4.0),
         ('material', "توريد حديد تسليح", "تقدير أوشن هوم", 'BUILT',
          1, 16, 0, "طن", 210.0),
         ('material', "توريد خرسانة جاهزة", "تقدير أوشن هوم", 'BUILT',
          1, 1.7, 0, "م³", 23.0),
         ('subcontract', "مصنعية نجارة وحدادة", "تقدير أوشن هوم", 'BUILT',
          1, 1, 0, "م²", 11.0),
         ('equipment', "جكات وشدات مؤقتة", "تقدير أوشن هوم", None,
          1, 1, 735, "م² مكافئ", 1.0),
         ('consumables', "مصروفات أخرى للهيكل", "تقدير أوشن هوم", 'BUILT',
          1, 1, 0, "م²", 1.7),
     ]),
    ('BOQ-004', "أعمال الطابوق والبناء", "الطابوق وأعمال المباني والقواطع",
     False, [
         ('material', "توريد طابوق أبيض", "تقدير أوشن هوم", 'BUILT',
          1, 7, 0, "م³ مكافئ", 22.0),
         ('material', "توريد طابوق أسود", "تقدير أوشن هوم", 'BUILT',
          1, 36, 0, "م³ مكافئ", 105.0),
         ('subcontract', "مصنعية أعمال المباني والقواطع", "تقدير أوشن هوم",
          'BUILT', 1, 1, 0, "م²", 4.0),
     ]),
    ('BOQ-005', "أعمال المساح والواجهة والأصباغ الخارجية",
     "المساح والواجهة والأصباغ الخارجية", False, [
         ('material', "توريد مواد المساح الداخلي والخارجي", "تقدير أوشن هوم",
          'BUILT', 1, 1, 0, "م²", 2.8),
         ('subcontract', "مصنعية المساح الداخلي والخارجي", "تقدير أوشن هوم",
          'BUILT', 1, 1, 0, "م²", 10.0),
         ('subcontract',
          "أعمال الواجهة — ضمن الألمنيوم اللاحق، تسعّر الكسوات الخاصة عند "
          "اعتمادها", "يحدّد لاحقاً", None, 1, 1, 1, "مقطوعية", 0.0),
         ('subcontract', "أصباغ خارجية وسيجما", "تقدير أوشن هوم", 'SURFACE',
          1, 1, 0, "م²", 1.5),
     ]),
    ('BOQ-006', "أعمال العازل",
     "العازل للأسطح والحمامات بعد المساح والواجهة والأصباغ الخارجية", False, [
         ('subcontract', "عزل الأسطح والحمامات", "تقدير أوشن هوم", 'SURFACE',
          1, 1, 0, "م²", 2.2),
     ]),
    ('BOQ-007', "أعمال الكهرباء", "مواد وتمديدات ومصنعية الكهرباء", False, [
        ('material', "تمديدات وتوصيلات كهربائية", "تقدير أوشن هوم", 'SURFACE',
         1, 1, 0, "م²", 4.5),
        ('subcontract', "مصنعية كهرباء", "تقدير أوشن هوم", 'SURFACE',
         1, 1, 0, "م²", 2.0),
    ]),
    ('BOQ-008', "أعمال الصحي",
     "الأدوات والمواد الصحية والتهوية الصحية والسخان المركزي", False, [
         ('material', "توريد الأدوات والمواد الصحية", "تقدير أوشن هوم",
          'SANITARY', 1, 1, 0, "قطعة", 220.0),
         ('material', "توريد وتركيب تهوية صحية", "تقدير أوشن هوم", 'SANITARY',
          1, 1, 0, "قطعة", 120.0),
         ('material', "توريد وتركيب سخان مركزي", "تقدير أوشن هوم", None,
          1, 1, 1, "مقطوعية", 800.0),
         ('subcontract', "مصنعية صحي", "تقدير أوشن هوم", 'SANITARY',
          1, 1, 0, "قطعة", 130.0),
     ]),
    ('BOQ-009', "أعمال التكييف والتهوية المركزية",
     "نظام التكييف والتهوية الميكانيكية المركزية", False, [
         ('material', "توريد وتركيب التكييف", "تقدير أوشن هوم", 'BUILT',
          1, 1, 0, "م²", 12.0),
         ('material', "توريد وتركيب التهوية الميكانيكية", "تقدير أوشن هوم",
          'SANITARY', 1, 1, 0, "قطعة", 120.0),
     ]),
    ('BOQ-010', "أعمال المصعد", "توريد وتركيب المصعد", False, [
        ('subcontract', "توريد وتركيب مصعد", "تقدير أوشن هوم", 'LIFT',
         1, 1, 0, "مصعد", 3000.0),
    ]),
    ('BOQ-011', "أعمال الأصباغ الداخلية وديكورات الأسقف",
     "الأصباغ الداخلية وديكورات الأسقف", False, [
         ('consumables', "مصروفات أخرى للتشطيب الداخلي", "تقدير أوشن هوم",
          'BUILT', 1, 1, 0, "م²", 2.5),
         ('subcontract', "أصباغ داخلية", "تقدير أوشن هوم", 'BUILT',
          1, 1, 0, "م²", 2.5),
         ('subcontract', "أعمال الديكور الداخلي", "تقدير أوشن هوم", 'BUILT',
          1, 1, 0, "م²", 3.0),
     ]),
    ('BOQ-012', "أعمال الأرضيات والحوائط", "توريد وتركيب الأرضيات والحوائط",
     False, [
         ('subcontract', "توريد وتركيب الأرضيات والحوائط", "تقدير أوشن هوم",
          'BUILT', 1, 1, 0, "م²", 8.0),
     ]),
    ('BOQ-013', "أعمال الأبواب والألمنيوم", "الأبواب والألمنيوم", False, [
        ('material', "توريد وتركيب الألمنيوم", "تقدير أوشن هوم", 'BUILT',
         1, 1, 0, "م²", 6.0),
        ('subcontract', "توريد وتركيب أبواب داخلية", "تقدير أوشن هوم", None,
         1, 1, 35, "باب", 70.0),
        ('subcontract', "توريد وتركيب أبواب خدمات", "تقدير أوشن هوم", None,
         1, 1, 5, "باب", 65.0),
        ('subcontract', "توريد وتركيب أبواب رئيسية", "تقدير أوشن هوم", None,
         1, 1, 3, "باب", 350.0),
    ]),
    ('BOQ-014', "أعمال الهيكل المعدني", "الحديد المشغول والأعمال المعدنية",
     False, [
         ('subcontract', "حديد مشغول وأعمال معدنية", "تقدير أوشن هوم",
          'BUILT', 1, 1, 0, "م²", 2.5),
     ]),
    ('BOQ-015', "الديكورات الداخلية والتأثيث",
     "فئة مستقلة غير مسعّرة ضمن نطاق التسعير الحالي", True, []),
    ('BOQ-016', "أعمال اللاند سكيب الخارجي",
     "تنسيق الموقع الخارجي في نهاية المشروع", True, [
         ('subcontract', "أعمال اللاند سكيب الخارجي — تسعّر بعد اعتماد نطاق "
          "العمل", "يحدّد لاحقاً", None, 1, 1, 1, "مقطوعية", 0.0),
     ]),
]

EXPECTED_COST = 138355.378
EXPECTED_SELL = 172944.223


def partner(env, name):
    found = env['res.partner'].search([('name', '=', name)], limit=1)
    if not found:
        found = env['res.partner'].create({
            'name': name, 'lang': 'ar_001',
            'country_id': env.ref('base.kw').id,
            'supplier_rank': 1,
        })
    return found


def build_template(env):
    template = env['construction.estimate.template'].search(
        [('name', '=', TEMPLATE)], limit=1)
    if template:
        print(f"  القالب موجود: {template.name} ({template.item_count} بنداً)")
        return template

    template = env['construction.estimate.template'].create({
        'name': TEMPLATE,
        'description': "فيلا ٣٫٥ أدوار بدون سرداب. الكميات مشتقّة من مسطح "
                       "البناء ومساحة الأرض ومساحة الأسطح، فتُسعَّر الفيلا "
                       "التالية بتغيير المحرّكات وحدها.",
        'markup_percent': 25.0,
        'driver_ids': [Command.create({
            'sequence': index * 10,
            'code': code, 'name': name, 'default_value': value,
        }) for index, (code, name, value, _unit) in enumerate(DRIVERS)],
    })

    for index, (code, name, description, provisional, lines) in \
            enumerate(ITEMS):
        item = env['construction.estimate.template.item'].create({
            'template_id': template.id,
            'sequence': (index + 1) * 10,
            'code': code, 'name': name, 'description': description,
            'quantity': 1.0, 'is_provisional': provisional,
        })
        for position, line in enumerate(lines):
            (element, label, supplier, driver_code, coefficient, divisor,
             fixed_qty, unit, unit_cost) = line
            env['construction.estimate.template.cost'].create({
                'item_id': item.id,
                'sequence': (position + 1) * 10,
                'element': element,
                'name': label,
                'partner_id': partner(env, supplier).id,
                'driver_code': driver_code or False,
                'coefficient': coefficient,
                'divisor': divisor,
                'quantity': fixed_qty,
                'uom_name': unit,
                'unit_cost': unit_cost,
            })
    print(f"  أُنشئ القالب: {template.item_count} بنداً، "
          f"{template.line_count} سطر تكلفة")
    return template


def run(env):
    print("=" * 78)
    print("أوشن هوم للمقاولات — قالب فيلا مفتاح كامل")
    print("=" * 78)
    template = build_template(env)

    customer = partner(env, "طلال الشليمي")
    customer.supplier_rank = 0
    customer.customer_rank = 1

    estimate = env['construction.estimate'].search(
        [('title', '=', "فيلا مفتاح كامل — ٩٦٠ م²")], limit=1)
    if not estimate:
        estimate = env['construction.estimate'].create({
            'title': "فيلا مفتاح كامل — ٩٦٠ م²",
            'partner_id': customer.id,
            'template_id': template.id,
        })
        estimate.action_load_template()
        print(f"  أُنشئ التقدير {estimate.name or '(مسوّدة)'}: "
              f"{len(estimate.item_ids)} بنداً")

    estimate.invalidate_recordset()
    cost = round(estimate.cost_total, 3)
    sell = round(estimate.sell_total, 3)
    print(f"\n  التكلفة : {cost:>14,.3f} د.ك   (المتوقع {EXPECTED_COST:,.3f})")
    print(f"  للعميل  : {sell:>14,.3f} د.ك   (المتوقع {EXPECTED_SELL:,.3f})")
    print(f"  الهامش من البيع: {estimate.margin_percent:.2f}%   "
          f"بنود تُسعَّر لاحقاً: {estimate.provisional_count}")

    # الورقة الحقيقية هي الحَكَم: تصميم يطابقها بالتقريب لا يُصدَّق.
    assert abs(cost - EXPECTED_COST) < 0.001, (
        f"التكلفة {cost} لا تطابق ورقة أوشن هوم {EXPECTED_COST}")
    assert abs(sell - EXPECTED_SELL) < 0.001, (
        f"الإجمالي {sell} لا يطابق ورقة أوشن هوم {EXPECTED_SELL}")
    print("\n  ✓ مطابق لورقة أوشن هوم بالفلس")

    print("\n  البنود:")
    for item in estimate.item_ids:
        mark = "يُسعَّر لاحقاً" if item.is_provisional else ""
        print(f"   {item.code}  {item.name[:40]:42} "
              f"{item.cost_subtotal:>12,.3f} → {item.sell_subtotal:>12,.3f} "
              f"{mark}")

    env.cr.commit()
    print("\nالتقدير محفوظ.")


run(env)  # noqa: F821  - env is the shell's
