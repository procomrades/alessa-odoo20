{
    'name': "Construction - Estimating",
    'summary': "Build the price from the cost, before the contract exists",
    'description': """
التقدير: السعر يُبنى من التكلفة
===============================
المقاول الكويتي يبني سعره من تحت: لكل بند سطور تكلفة بعناصرها التسعة،
ومورّد ونسبة هدر لكل سطر، ونسبة ربح للبند، وكميات تُشتق من مسطح البناء
لا تُكتب يدوياً.

وهذه الوحدة تحفظ ذلك البناء، فيُعرف بعد سنة لماذا سُعّر الطابوق بـ٢٢
ديناراً وكم كان هامش البند يوم وُقّع العقد. ومنها يخرج عرض السعر،
فيكون السعر نتيجةً للتكلفة لا رقماً بجانبها.

والقالب هو الربح: الفيلا الثانية تُسعَّر بإدخال مسطح البناء وحده.
    """,
    'version': '20.0.1.1.1',
    'author': "Pro Comrades",
    'category': 'Services/Project',
    'license': 'LGPL-3',
    'depends': ['pc_construction_delivery_cycle', 'sale_management', 'crm', 'uom'],
    'data': [
        'security/estimating_groups.xml',
        'security/ir.access.csv',
        'data/sequences.xml',
        'views/estimate_views.xml',
        'views/template_views.xml',
        'views/menus.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
}
