"""Arabic in the mail templates: what a customer receives.

Most of Odoo's templates arrive translated. What did not: the follow-up
letters a contractor chases a late client with, the cancellation notice,
the product recall - and, on several templates whose name is already
Arabic, the subject line, which still said "Order", "Request for
Quotation", "Payment Reminder". The subject is the one line a client
sees before opening anything.

A subject is not plain text: it carries `{{ ... }}` expressions that the
mail engine evaluates. Those are left exactly as they are - only the
words between them are translated - because translating inside an
expression would not mistranslate the mail, it would break it.

Bodies that are still entirely English are translated phrase by phrase
inside their HTML, so the markup, the links and the placeholders survive.

    odoo shell -d <database> < setup/i18n/translate_mail.py
"""

import re

# Whole names, as they appear in Settings ‣ Email Templates.
NAMES = {
    "Calendar: Event Canceled": "التقويم: إلغاء حدث",
    "Kind Reminder": "تذكير ودّي",
    "Second Reminder": "تذكير ثانٍ",
    "Last Reminder": "تذكير أخير",
    "Payment Reminder before due date": "تذكير بالسداد قبل الاستحقاق",
    "Transfer: Product Recall": "التحويل: سحب منتج",
}

# Phrases inside a subject or a body. Longest first when applied, so one
# is never replaced inside another.
PHRASES = {
    "Payment Reminder before due date": "تذكير بالسداد قبل الاستحقاق",
    "Product recall for Delivery": "سحب منتج من أمر التسليم",
    "Request for Quotation": "طلب عرض سعر",
    "Payment Reminder": "تذكير بالسداد",
    "Second Reminder": "تذكير ثانٍ",
    "Kind Reminder": "تذكير ودّي",
    "Last Reminder": "تذكير أخير",
    "Canceled event": "حدث ملغى",
    "Event canceled": "أُلغي الحدث",
    "Invoices": "الفواتير",
    "Statement": "كشف حساب",
    "(Ref ": "(المرجع ",
    "Order": "أمر",
    "Hello,": "مرحباً،",
    "This is to inform you that the event": "نفيدكم بأن الحدث",
    "organized by": "الذي نظّمه",
    "has been canceled and removed from your calendar":
        "قد أُلغي وحُذف من تقويمكم",
    "We would like to issue a product recall regarding the following items "
    "from your delivery": "نود سحب الأصناف التالية من أمر التسليم",
    "Product(s)": "الأصناف",
    "Thank you for your understanding": "شكراً لتفهمكم",
    "Dear": "عزيزنا",
    "Someone is trying to log in into your account with a new device":
        "هناك محاولة دخول إلى حسابك من جهاز جديد",
    "Location": "الموقع",
    "Device": "الجهاز",
    "Browser": "المتصفح",
    "IP address": "عنوان الـIP",
    "If this is you, please enter the following code":
        "إن كنت أنت، فأدخل الرمز التالي",
    "This link is valid for": "هذا الرابط صالح لمدة",
    "uses Odoo to run its business": "تدير أعمالها على أودو",
    "You have been invited by": "دعاك",
    "to connect": "للاتصال",

    # What a customer actually reads: the quotation, the order, the
    # invoice and the delivery. These four are the mail this business
    # sends; the rest of Odoo's templates are calendar invitations,
    # two-factor codes and portal sign-ups, which a contractor's demo
    # never sends and which are listed at the end instead.
    "Your Pro forma invoice for quotation": "فاتورتكم الشكلية لعرض السعر",
    "Your Pro forma invoice for order": "فاتورتكم الشكلية للأمر",
    "Here is your self-billing invoice": "تفضلوا فاتورتكم الذاتية",
    "Here is your invoice": "تفضلوا فاتورتكم",
    "Your quotation": "عرض سعركم",
    "Your order": "أمركم",
    "self-billing invoice": "فاتورة ذاتية",
    "with reference": "بالمرجع",
    "amounting in": "بقيمة",
    "is ready for review": "جاهز للمراجعة",
    "is available": "متاح",
    "Do not hesitate to contact us if you have any questions":
        "لا تتردد في التواصل معنا لأي استفسار",
    "has been confirmed and will be ready on": "تم تأكيده وسيكون جاهزاً في",
    "has been confirmed and will be ready soon":
        "تم تأكيده وسيكون جاهزاً قريباً",
    "has been confirmed": "تم تأكيده",
    "Thank you for your trust": "شكراً لثقتكم",
    "is pending. It will be confirmed when the payment is received":
        "قيد الانتظار، ويُؤكَّد عند استلام الدفعة",
    "Your payment reference is": "مرجع دفعتكم هو",
    "Here are some additional documents that may interest you":
        "وهذه مستندات إضافية قد تهمّكم",
    "This invoice is already paid": "هذه الفاتورة مدفوعة",
    "Please remit payment at your earliest convenience":
        "نرجو السداد في أقرب وقت",
    "Please use the following communication for your payment":
        "نرجو استخدام المرجع التالي عند السداد",
    "CUSTOMER REF": "مرجع العميل",
    "We apologize for the inconvenience caused": "نعتذر عن الإزعاج",
    "Best regards": "مع التحيات",
    "Best wishes": "مع التحيات",
    "Hello": "مرحباً",

    # Odoo breaks a sentence across tags - "Here is your" in one node,
    # "invoice" in the next - so the whole phrase never matches. These
    # are the pieces as they actually sit in the markup.
    "Here is your": "تفضلوا",
    "invoice": "فاتورة",
    "quotation": "عرض السعر",
    "from": "من",
    "for": "لـ",
    "to": "إلى",
}

# Words that live inside an expression as a quoted string - the subject
# of a sale order is `{{ ... and "Quotation" or "Order" }}`. The quotes
# make them text the customer reads, not code, so these are translated
# where a bare word in an expression never would be.
LITERALS = {
    "Quotation": "عرض سعر",
    "Order": "أمر",
    "Pro forma invoice": "فاتورة شكلية",
    "Invoices": "الفواتير",
    "Credit Note": "إشعار دائن",
}

EXPRESSION = re.compile(r'(\{\{.*?\}\}|\{%.*?%\})', re.S)


def visible(text):
    """What a reader actually sees: no expressions, no tags.

    Judging a subject with its expressions still in it calls
    "{{ object.company_id.name }} فاتورة" English, because the Latin
    inside the braces outnumbers the Arabic outside - and the reader
    never sees a letter of it. That false alarm hid the one subject that
    really was still English behind thirty-three that were not.
    """
    without = EXPRESSION.sub(' ', text or '')
    return re.sub(r'<[^>]+>', ' ', without)


def is_english(text):
    shown = visible(text)
    latin = sum(ch.isascii() and ch.isalpha() for ch in shown)
    arabic = sum('؀' <= ch <= 'ۿ' for ch in shown)
    return latin > arabic and latin > 3


def replace_words(text):
    """Replace whole words only.

    The first version used a plain substring replace, and the moment the
    list grew short words - "to", "for", "from" - it started cutting
    English words in half: Customer became Cusإلىmer and California
    became Caliلـnia. A phrase is replaced only where a Latin letter does
    not run straight into it.
    """
    for english in sorted(PHRASES, key=len, reverse=True):
        text = re.sub(r'(?<![A-Za-z])%s(?![A-Za-z])' % re.escape(english),
                      PHRASES[english].replace('\\', ''), text)
    return text


def repair(text):
    """Undo the damage the substring version did before it was caught."""
    for arabic, english in (('إلى', 'to'), ('لـ', 'for'), ('من', 'from'),
                            ('فاتورة', 'invoice'), ('عرض السعر', 'quotation')):
        text = re.sub(r'(?<=[A-Za-z])%s(?=[A-Za-z])' % arabic, english, text)
    return text


def translate_literals(expression):
    """Translate only the quoted words inside an expression."""
    for english in sorted(LITERALS, key=len, reverse=True):
        for quote in ('"', "'"):
            expression = expression.replace(
                f'{quote}{english}{quote}',
                f'{quote}{LITERALS[english]}{quote}')
    return expression


def translate_text(text):
    """Translate the words, never what is inside {{ }} or {% %}."""
    pieces = EXPRESSION.split(text or '')
    for index, piece in enumerate(pieces):
        if EXPRESSION.fullmatch(piece):
            pieces[index] = translate_literals(piece)
            continue
        pieces[index] = replace_words(piece)
    return ''.join(pieces)


def translate_html(html):
    """Same, but tags are left alone as well as expressions."""
    parts = re.split(r'(<[^>]+>|\{\{.*?\}\}|\{%.*?%\})', html or '', flags=re.S)
    for index, part in enumerate(parts):
        if part.startswith('<'):
            continue
        if part.startswith('{'):
            parts[index] = translate_literals(part)
            continue
        parts[index] = replace_words(repair(part))
    return ''.join(parts)


SUBTYPES = {
    "Transfer Status": "حالة التحويل",
    "Notes": "ملاحظات",
    "Discussions": "المحادثات",
}


def run(env):
    templates = env['mail.template'].with_context(lang='ar_001').search([])
    names, subjects, bodies = 0, 0, 0
    for template in templates:
        arabic_name = NAMES.get(template.name or '')
        if arabic_name:
            template.with_context(lang='ar_001').name = arabic_name
            names += 1
        if template.subject:
            new = translate_text(template.subject)
            if new != template.subject:
                template.with_context(lang='ar_001').subject = new
                subjects += 1
        body = str(template.body_html or '')
        # Every body is offered to the phrase pass, not only the ones
        # that read English overall: the invoice and the sale order are
        # Arabic apart from one English sentence in the middle, and
        # counting letters hides exactly that case.
        if body:
            new = translate_html(body)
            if new != body:
                template.with_context(lang='ar_001').body_html = new
                bodies += 1

    subtypes = 0
    for subtype in env['mail.message.subtype'].search([]):
        current = subtype.with_context(lang='ar_001').name or ''
        if not is_english(current):
            continue
        arabic = SUBTYPES.get(subtype.with_context(lang='en_US').name or '')
        if arabic:
            subtype.with_context(lang='ar_001').name = arabic
            subtypes += 1

    print(f"{env.cr.dbname}: {names} template name(s), {subjects} subject(s), "
          f"{bodies} body(ies) and {subtypes} message type(s) now Arabic")

    left = [t.name for t in env['mail.template'].with_context(
        lang='ar_001').search([])
        if is_english(t.name or '') or is_english(t.subject or '')]
    if left:
        print(f"  still English ({len(left)}): {left[:8]}")
    env.cr.commit()


run(env)  # noqa: F821  - env is the shell's
