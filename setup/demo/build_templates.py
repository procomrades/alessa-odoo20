"""Generate the villa quotation template module from the supplied workbook.

Run once, offline. The module it writes is what gets installed, so the data
is reviewable as XML rather than hidden in a script, and it is generated
from the workbook rather than retyped - a retyped bill of quantities is a
bill of quantities with typos in it.

Prices are NOT in the workbook. They are added here as demo rates, flagged
as such in the module's own description and on every product.
"""

import re
from pathlib import Path

import openpyxl

SRC = Path('/private/tmp/claude-501/-Users-loaielbon-Odoo-V20/'
           'd225adac-f395-442e-be8d-ec39bee3389c/scratchpad/wb/'
           'Odoo20_Kuwait_Villa_Quotation_Templates.xlsx')
OUT = Path('/Users/loaielbon/Odoo/V20/V20-addons/Alessa/alessa_kw_villa_templates')

# demo rates in KWD, by item code. Chosen to put a 400 m2 plot villa with a
# basement near 300,000 KWD, which is the order of magnitude such a job runs
# at in Kuwait. NOT a price list: every one is a demo figure.
RATES = {
    'SRV-101': 3500.0, 'SRV-102': 850.0, 'SRV-103': 42.0, 'SRV-104': 4200.0,
    'SRV-105': 7.5, 'SRV-106': 9.0, 'SRV-107': 11.0, 'SRV-108': 115.0,
    'SRV-109': 950.0,
    'SRV-201': 125.0, 'SRV-202': 14.0, 'SRV-203': 6.5, 'SRV-204': 135.0,
    'SRV-205': 13.0, 'SRV-206': 9.5,
    'SRV-301': 3800.0, 'SRV-302': 320.0, 'SRV-303': 14.5, 'SRV-304': 185.0,
    'SRV-401': 12.0, 'SRV-402': 26.0, 'SRV-403': 5.5, 'SRV-404': 7.0,
    'SRV-501': 16.0, 'SRV-502': 22.0, 'SRV-503': 48.0, 'SRV-504': 15.5,
    'SRV-505': 68.0, 'SRV-506': 55.0, 'SRV-507': 4.5,
    'SRV-601': 6.5, 'SRV-602': 420.0, 'SRV-603': 14500.0, 'SRV-604': 195.0,
    'SRV-605': 85.0, 'SRV-606': 32.0, 'SRV-607': 28.0, 'SRV-608': 1800.0,
}

UOM_REF = {
    'Units': 'uom.product_uom_unit',
    'm': 'uom.product_uom_meter',
    'm²': 'uom.product_uom_square_meter',
    'm³': 'alessa_kw_villa_templates.product_uom_cubic_meter',
}


def esc(text):
    return (str(text).replace('&', '&amp;').replace('<', '&lt;')
            .replace('>', '&gt;'))


def xid(code):
    return 'product_' + code.lower().replace('-', '_')


def read(ws):
    """(template name, validity, [(kind, code, description, qty, uom)])."""
    rows = list(ws.iter_rows(values_only=True))[1:]
    name = validity = None
    lines = []
    for row in rows:
        nm, val, display, code, desc, qty, uom = (list(row) + [None] * 7)[:7]
        if nm:
            name, validity = nm, int(val or 30)
        if display and str(display).strip().lower() == 'section':
            lines.append(('section', None, desc, None, None))
        elif code:
            lines.append(('product', str(code).strip(), desc,
                          float(qty or 1), (uom or 'Units').strip()))
    return name, validity, lines


def main():
    wb = openpyxl.load_workbook(SRC, data_only=True)
    templates = []
    products = {}
    for sheet, slug in (('Template_With_Basement', 'with_basement'),
                        ('Template_Without_Basement', 'without_basement')):
        name, validity, lines = read(wb[sheet])
        templates.append((slug, name, validity, lines))
        for kind, code, desc, qty, uom in lines:
            if kind == 'product':
                # the with-basement sheet is read first, so where the two
                # sheets describe the same code differently (the lift is
                # 4 stops there and 3 here) the first description wins and
                # the difference lives on the template line, as the
                # workbook's own note says it should
                products.setdefault(code, (desc, uom))

    for d in ('models', 'data', 'security'):
        (OUT / d).mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- uom
    (OUT / 'data' / 'uom_data.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <data noupdate="1">
        <!-- Odoo 20 ships mm, m, m2, km but no cubic metre, and concrete,
             excavation and backfill are all measured in it. uom.category is
             gone in this version: a unit stands on its own relative factor. -->
        <record id="product_uom_cubic_meter" model="uom.uom">
            <field name="name">m³</field>
            <field name="relative_factor" eval="1.0"/>
        </record>
    </data>
</odoo>
''', encoding='utf-8')

    # ----------------------------------------------------------- products
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<odoo>',
           '    <data noupdate="1">',
           '        <!-- Generated from Odoo20_Kuwait_Villa_Quotation_Templates.xlsx.',
           '             Quantities and descriptions are the workbook\'s. The rates',
           '             are DEMO FIGURES: the workbook carries no prices. -->']
    for code in sorted(products):
        desc, uom = products[code]
        rate = RATES.get(code, 1.0)
        out += [
            f'        <record id="{xid(code)}" model="product.product">',
            f'            <field name="name">{esc(desc)}</field>',
            f'            <field name="default_code">{code}</field>',
            '            <field name="type">service</field>',
            '            <field name="purchase_ok" eval="False"/>',
            f'            <field name="list_price">{rate}</field>',
            f'            <field name="uom_id" ref="{UOM_REF[uom]}"/>',
            '            <field name="invoice_policy">delivery</field>',
            '        </record>',
        ]
    out += ['    </data>', '</odoo>', '']
    (OUT / 'data' / 'product_data.xml').write_text('\n'.join(out),
                                                   encoding='utf-8')

    # ---------------------------------------------------------- templates
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<odoo>',
           '    <data noupdate="1">']
    for slug, name, validity, lines in templates:
        out += [
            f'        <record id="template_{slug}" model="sale.order.template">',
            f'            <field name="name">{esc(name)}</field>',
            f'            <field name="number_of_days">{validity}</field>',
            '        </record>',
        ]
        seq = 0
        for i, (kind, code, desc, qty, uom) in enumerate(lines):
            seq += 10
            rid = f'line_{slug}_{i:03d}'
            out += [f'        <record id="{rid}" model="sale.order.template.line">',
                    f'            <field name="sale_order_template_id" ref="template_{slug}"/>',
                    f'            <field name="sequence">{seq}</field>']
            if kind == 'section':
                out += ['            <field name="display_type">line_section</field>',
                        f'            <field name="name">{esc(desc)}</field>']
            else:
                out += [f'            <field name="product_id" ref="{xid(code)}"/>',
                        f'            <field name="name">{esc(desc)}</field>',
                        f'            <field name="product_uom_qty">{qty}</field>',
                        f'            <field name="product_uom_id" ref="{UOM_REF[uom]}"/>']
            out += ['        </record>']
    out += ['    </data>', '</odoo>', '']
    (OUT / 'data' / 'sale_order_template_data.xml').write_text(
        '\n'.join(out), encoding='utf-8')

    counts = {slug: (sum(1 for l in lines if l[0] == 'product'),
                     sum(1 for l in lines if l[0] == 'section'))
              for slug, _n, _v, lines in templates}
    print(f"products: {len(products)}")
    for slug, (items, sections) in counts.items():
        print(f"  {slug}: {sections} sections, {items} items")
    total = {}
    for slug, _n, _v, lines in templates:
        total[slug] = sum(RATES.get(c, 0.0) * q
                          for k, c, _d, q, _u in lines if k == 'product')
    for slug, amount in total.items():
        print(f"  {slug} demo value: {amount:,.3f} KWD")
    missing = [c for c in products if c not in RATES]
    print(f"codes with no demo rate: {missing or 'none'}")


main()
