{
    'name': "Alessa Kuwait Villa Quotation Templates",
    'summary': "Two villa quotation templates, their items, and a cubic metre",
    'description': """
Kuwaiti villa quotation templates
=================================

Two quotation templates a contracting estimator can price from, built from
the client's own workbook rather than retyped:

* **سرداب و 3 أدوار** - 6 sections, 38 items, demo value 447,305.000 KWD
* **3 أدوار بدون سرداب** - 6 sections, 33 items, demo value 355,140.000 KWD

The items are coded SRV-101 to SRV-608 on their internal reference, so a
quotation line, a contract bill-of-quantities item and a measured
certificate all speak about the same thing.

Two notes on what the workbook does and does not say:

* **It carries no prices.** The rates here are DEMO FIGURES, chosen to put
  the with-basement template near 320 KWD per built square metre, which is
  the order of magnitude a good-specification Kuwaiti villa runs at. They
  are not a price list and not the company's rates.
* **Odoo 20 has no cubic metre.** It ships mm, m, m² and km, and concrete,
  excavation and backfill are all measured in m³, so this module adds it.
  `uom.category` is gone in this version: a unit stands on its own relative
  factor.

The lift, SRV-603, carries one code in both templates with the stop count
on the template line - 4 stops with a basement, 3 without - which is what
the workbook's own note asks for.
""",
    'author': 'Pro Comrades',
    'website': 'https://procomrades.com',
    'category': 'Sales/Sales',
    'version': '20.0.1.0.0',
    'depends': ['sale_management', 'uom'],
    'data': [
        'data/uom_data.xml',
        'data/product_data.xml',
        'data/sale_order_template_data.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
}
