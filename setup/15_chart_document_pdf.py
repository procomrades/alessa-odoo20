#!/usr/bin/env python3
"""Render the updated chart of accounts as a Pro Comrades letterhead PDF.

Reuses the approach already used for other Arabic deliverables: reportlab for
the content, arabic_reshaper + bidi for correct Arabic shaping and ordering,
then each page merged onto the company letterhead.

The chart itself is read from alessa_kw_base, so the document cannot drift from
the system in use.

Run:  python3 15_chart_document_pdf.py
"""
import csv
import datetime
import io
import os
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
CHART = ROOT / 'alessa_kw_base' / 'data' / 'template' / 'account.account-kw_contracting.csv'
LETTERHEAD = Path('/Users/loaielbon/Odoo/V19/V19-addons/Empty Letter Head.pdf')
# the addressee is supplied at run time, so the client is not named in the
# source: CHART_DOC_CLIENT="<company>" python3 15_chart_document_pdf.py
CLIENT = os.environ.get('CHART_DOC_CLIENT', 'إدارة الشركة')
OUT = Path.home() / 'Downloads' / f'دليل الحسابات المحدّث - {CLIENT}.pdf'
FONT_DIR = Path.home() / 'Library' / 'Fonts'

NAVY = HexColor('#1F4E66')
ORANGE = HexColor('#E8792B')
ALT = HexColor('#F2F6F8')
HILITE = HexColor('#FFF2CC')
GREY = HexColor('#555555')

TOP_MARGIN, BOTTOM_MARGIN = 40 * mm, 32 * mm
SIDE_MARGIN = 18 * mm

CLASSIFICATION_AR = {
    'asset_cash': 'نقدية', 'asset_receivable': 'ذمم مدينة',
    'asset_current': 'أصل متداول', 'asset_prepayments': 'مصروف مقدم',
    'asset_fixed': 'أصل ثابت', 'asset_non_current': 'أصل غير متداول',
    'liability_payable': 'ذمم دائنة', 'liability_current': 'خصم متداول',
    'liability_non_current': 'خصم غير متداول', 'equity': 'حقوق ملكية',
    'equity_unaffected': 'أرباح غير مخصصة', 'income': 'إيراد',
    'income_other': 'إيراد آخر', 'expense_direct_cost': 'تكلفة مباشرة',
    'expense': 'مصروف', 'expense_depreciation': 'إهلاك',
}
SECTIONS = {
    '1': 'الأصول', '2': 'الخصوم', '3': 'حقوق الملكية', '4': 'الإيرادات',
    '5': 'تكاليف المشاريع (المباشرة)', '6': 'المصروفات الإدارية والعمومية',
    '7': 'مصروفات وإيرادات أخرى',
}
EFFECTS = [
    "تبقى المحتجزات أصلاً مستحقاً على العميل، ولا تُخصم من الإيراد — وهو جوهر الملاحظة المحاسبية الأصلية.",
    "تُعرض ضمن «أصول متداولة أخرى» في قائمة المركز المالي بدلاً من «ذمم مدينة تجارية».",
    "تخرج من تقرير أعمار الذمم المدينة، وهو الأنسب: المحتجزات ليست مستحقة الدفع بعد، ولا ينبغي أن تزاحم الفواتير الجارية في متابعة التحصيل.",
    "تصدر شهادة الدفع المرحلية كفاتورة عميل نظامية تظهر في قائمة فواتير العملاء وتُسوّى مع المدفوعات.",
    "يبقى الحساب قابلاً للتسوية (Reconcile) كما كان، ويحتفظ برمزه 110303 واسمه.",
]
MAPPING = [
    ("موديول المشاريع — الحساب الإيرادي الافتراضي", "410101"),
    ("موديول المشاريع — الحساب المصروفي الافتراضي", "510101"),
    ("إثبات الإيراد — أصل العقد", "110304"),
    ("إثبات الإيراد — التزام العقد", "210202"),
    ("إثبات الإيراد — حساب الإيراد", "410101"),
    ("المحتجزات — حساب المحتجزات المدينة", "110303"),
    ("الدفعات المقدمة من العملاء", "210201"),
    ("مقاولو الباطن — تكلفة مقاولات الباطن", "510207"),
    ("مقاولو الباطن — المحتجزات الدائنة", "210203"),
    ("مقاولو الباطن — الدفعات المقدمة", "110502"),
    ("مقاولو الباطن — المواد بالموقع", "110402"),
    ("توزيع المصاريف غير المباشرة — حساب التحميل", "510209"),
    ("عهدة النثرية — حساب النثرية", "110102"),
    ("يومية البنك — الحساب الوسيط", "110701"),
    ("يومية البنك — المقبوضات المعلّقة", "110703"),
    ("يومية البنك — المدفوعات المعلّقة", "210401"),
    ("التحويلات بين اليوميات", "110702"),
    ("إعداد الاستلام — حساب التقييم", "110401"),
    ("إعداد الاستلام — الحساب الوسيط (GR/IR)", "110405"),
    ("فروق العملة — ربح / خسارة", "410202 / 710101"),
]
NOTES = [
    "هذا التحديث يعدّل سطراً واحداً من الدليل المعتمد سابقاً؛ وبقية الحسابات دون تغيير.",
    "لا يتطلب التحديث أي قيود تسوية: الحساب نفسه وأرصدته كما هي، والمتغيّر هو تصنيفه فقط.",
    "أُعدّ هذا المستند آلياً من دليل الحسابات المطبّق فعلياً في النظام، لضمان تطابق المستند مع التطبيق.",
]

INTRO = (
    "عند إصدار شهادة الدفع المرحلية كفاتورة عميل نظامية في أودو، لا يسمح "
    "النظام بأن يكون أي سطر في الفاتورة على حساب من نوع «ذمم مدينة» عدا سطر "
    "شروط الدفع نفسه. ولمّا كان حساب المحتجزات المدينة مصنَّفاً ضمن الذمم "
    "المدينة، تعذّر إصدار الشهادة كفاتورة. وعليه أُعيد تصنيف الحساب إلى "
    "«أصل متداول» مع بقائه أصلاً مستحقاً على العميل."
)
CHANGE = {
    'code': '110303',
    'name': 'المحتجزات المدينة (لدى العملاء)',
    'was': 'ذمم مدينة (asset_receivable)',
    'now': 'أصل متداول (asset_current)',
    'reason': 'قيد فني في أودو: لا يُسمح بسطر فاتورة على حساب ذمم مدينة',
}
META = [
    ("تاريخ التحديث", str(datetime.date.today())),
    ("النشاط", "مقاولات إنشائية"),
    ("العملة", "دينار كويتي"),
    ("نطاق التحديث", "حساب واحد — 110303 المحتجزات المدينة"),
]
CLOSING = [
    "مع خالص التقدير،",
    "الاستشاري المكلَّف — بروكومرادس لأنشطة البرمجة الحاسوبية",
]
CHANGE_COLUMNS = ["السبب", "أصبح", "كان", "اسم الحساب", "الحساب"]
CHART_COLUMNS = ["تسوية", "النوع الفني (Odoo)", "التصنيف", "اسم الحساب", "الرمز"]
MAPPING_COLUMNS = ["الحساب", "إعداد النظام"]
SECTION_TITLES = ["١. التغيير", "٢. الأثر", "٣. دليل الحسابات الكامل",
                  "٤. ربط الحسابات بإعدادات النظام", "٥. ملاحظات"]
DOC_TITLE = "تحديث دليل الحسابات"
DOC_SUBTITLE = f"مقدَّم إلى {CLIENT}"


def meta_rows(count):
    """The document's header facts, with the account count filled in."""
    rows = list(META)
    rows.insert(3, ("عدد الحسابات", f"{count} حساباً"))
    return rows


def ar(text):
    """Reshape and reorder a single line of Arabic."""
    return get_display(arabic_reshaper.reshape(str(text)))


def ar_wrap(text, max_width, font='Amiri', size=10.5):
    """Reshape, wrap, then order each line right-to-left.

    Applying the bidi algorithm to a whole paragraph and letting reportlab wrap
    it afterwards puts the resulting lines in reverse order: the last line of
    the sentence appears first. Lines therefore have to be broken to width
    *before* the visual reordering, and joined with explicit breaks.
    """
    reshaped = arabic_reshaper.reshape(str(text))
    words, lines, current = reshaped.split(' '), [], []
    for word in words:
        trial = ' '.join(current + [word])
        if current and pdfmetrics.stringWidth(trial, font, size) > max_width:
            lines.append(' '.join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        lines.append(' '.join(current))
    return '<br/>'.join(get_display(line) for line in lines)


def register_fonts():
    pdfmetrics.registerFont(TTFont('Amiri', str(FONT_DIR / 'Amiri-Regular.ttf')))
    pdfmetrics.registerFont(TTFont('Amiri-Bold', str(FONT_DIR / 'Amiri-Bold.ttf')))


def styles():
    base = dict(fontName='Amiri', alignment=TA_RIGHT, wordWrap='RTL')
    return {
        'title': ParagraphStyle('t', fontName='Amiri-Bold', fontSize=19,
                                textColor=NAVY, alignment=TA_CENTER,
                                spaceAfter=4, leading=26),
        'subtitle': ParagraphStyle('s', fontName='Amiri', fontSize=11,
                                   textColor=GREY, alignment=TA_CENTER,
                                   spaceAfter=14, leading=16),
        'h': ParagraphStyle('h', fontName='Amiri-Bold', fontSize=13,
                            textColor=colors.white, alignment=TA_RIGHT,
                            leading=19, spaceBefore=2, spaceAfter=2,
                            rightIndent=4),
        'body': ParagraphStyle('b', fontSize=10.5, leading=18,
                               spaceAfter=6, **base),
        'bullet': ParagraphStyle('bu', fontSize=10.5, leading=17,
                                 spaceAfter=4, rightIndent=10, **base),
        'cell': ParagraphStyle('c', fontSize=9.5, leading=14, **base),
        'cellb': ParagraphStyle('cb', fontName='Amiri-Bold', fontSize=9.5,
                                leading=14, alignment=TA_RIGHT, wordWrap='RTL'),
        'code': ParagraphStyle('co', fontName='Amiri', fontSize=9.5,
                               leading=14, alignment=TA_CENTER),
    }


def section(title, st):
    """A navy section bar, as in the delivered documents."""
    table = Table([[Paragraph(ar(title), st['h'])]],
                  colWidths=[A4[0] - 2 * SIDE_MARGIN])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), NAVY),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    return [Spacer(1, 10), table, Spacer(1, 8)]


def header_row(labels, st):
    return [Paragraph(ar(label), ParagraphStyle(
        'hh', fontName='Amiri-Bold', fontSize=9.5, leading=13,
        textColor=colors.white, alignment=TA_CENTER)) for label in labels]


def build(st):
    rows = list(csv.DictReader(CHART.read_text().splitlines()))
    flow = []
    width = A4[0] - 2 * SIDE_MARGIN

    flow.append(Paragraph(ar(DOC_TITLE), st['title']))
    flow.append(Paragraph(ar(DOC_SUBTITLE), st['subtitle']))

    meta = Table([[Paragraph(ar(v), st['cell']), Paragraph(ar(k), st['cellb'])]
                  for k, v in meta_rows(len(rows))],
                 colWidths=[width * 0.62, width * 0.38])
    meta.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#CCCCCC')),
        ('BACKGROUND', (1, 0), (1, -1), ALT),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    flow.append(meta)

    # 1 - the change
    flow += section(SECTION_TITLES[0], st)
    flow.append(Paragraph(ar_wrap(INTRO, width - 8), st['body']))

    change = [header_row(CHANGE_COLUMNS, st),
              [Paragraph(ar_wrap(CHANGE['reason'], width * .32, size=9.5), st['cell']),
               Paragraph(ar(CHANGE['now']), st['cellb']),
               Paragraph(ar(CHANGE['was']), st['cell']),
               Paragraph(ar_wrap(CHANGE['name'], width * .20, size=9.5), st['cell']),
               Paragraph(CHANGE['code'], st['code'])]]
    t = Table(change, colWidths=[width * .32, width * .19, width * .19,
                                 width * .18, width * .12], repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY),
        ('BACKGROUND', (1, 1), (1, 1), HILITE),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#CCCCCC')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    flow.append(t)

    # 2 - effect
    flow += section(SECTION_TITLES[1], st)
    for item in EFFECTS:
        flow.append(Paragraph(ar_wrap("•  " + item, width - 24), st['bullet']))

    # 3 - full chart
    flow += section(SECTION_TITLES[2], st)
    data = [header_row(CHART_COLUMNS, st)]
    spans, hilites = [], []
    current = None
    for entry in rows:
        head = entry['code'][0]
        if head != current:
            current = head
            data.append([Paragraph(ar(f"{head} — {SECTIONS.get(head, '')}"),
                                   st['cellb']), '', '', '', ''])
            spans.append(len(data) - 1)
        if entry['code'] == '110303':
            hilites.append(len(data))
        data.append([
            Paragraph(ar("نعم") if entry.get('reconcile') == 'True' else "", st['code']),
            Paragraph(entry['account_type'], st['code']),
            Paragraph(ar(CLASSIFICATION_AR.get(entry['account_type'], '')), st['cell']),
            Paragraph(ar_wrap(entry.get('name@ar', ''), width * .42, size=9.5), st['cell']),
            Paragraph(entry['code'], st['code']),
        ])
    chart = Table(data, colWidths=[width * .07, width * .22, width * .15,
                                   width * .44, width * .12], repeatRows=1)
    style = [
        ('BACKGROUND', (0, 0), (-1, 0), NAVY),
        ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#D5D5D5')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]
    for r in spans:
        style += [('SPAN', (0, r), (-1, r)),
                  ('BACKGROUND', (0, r), (-1, r), ALT)]
    for r in hilites:
        style.append(('BACKGROUND', (0, r), (-1, r), HILITE))
    chart.setStyle(TableStyle(style))
    flow.append(chart)

    # 4 - mapping
    flow += section(SECTION_TITLES[3], st)
    mapping = [header_row(MAPPING_COLUMNS, st)]
    mark = []
    for label, code in MAPPING:
        if code == '110303':
            mark.append(len(mapping))
        mapping.append([Paragraph(code, st['code']),
                        Paragraph(ar_wrap(label, width * .74, size=9.5), st['cell'])])
    mt = Table(mapping, colWidths=[width * .22, width * .78], repeatRows=1)
    ms = [('BACKGROUND', (0, 0), (-1, 0), NAVY),
          ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#D5D5D5')),
          ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
          ('TOPPADDING', (0, 0), (-1, -1), 4),
          ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]
    for r in mark:
        ms.append(('BACKGROUND', (0, r), (-1, r), HILITE))
    mt.setStyle(TableStyle(ms))
    flow.append(mt)

    # 5 - notes
    flow += section(SECTION_TITLES[4], st)
    for note in NOTES:
        flow.append(Paragraph(ar_wrap("•  " + note, width - 24), st['bullet']))
    flow.append(Spacer(1, 16))
    for line in CLOSING:
        flow.append(Paragraph(ar(line), st['body']))
    return flow


def generate():
    register_fonts()
    st = styles()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=TOP_MARGIN,
                            bottomMargin=BOTTOM_MARGIN,
                            leftMargin=SIDE_MARGIN, rightMargin=SIDE_MARGIN,
                            title='تحديث دليل الحسابات')
    doc.build(build(st))
    buffer.seek(0)

    content = PdfReader(buffer)
    writer = PdfWriter()
    for page in content.pages:
        background = PdfReader(str(LETTERHEAD)).pages[0]
        background.merge_page(page)
        writer.add_page(background)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, 'wb') as handle:
        writer.write(handle)
    print(f"written: {OUT}")
    print(f"  pages: {len(content.pages)}")


if __name__ == '__main__':
    generate()
