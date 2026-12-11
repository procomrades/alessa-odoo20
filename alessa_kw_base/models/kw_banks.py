"""The Kuwaiti banks, in one place.

Payroll needs them for the wage protection file and the bonds register
needs them for the bank that issued a letter of guarantee. Two lists would
drift: the codes are what the WPS file is keyed on, so a bank added to one
list and not the other produces a file a bank refuses.

The codes are stable and must not be renamed - live rows hold them.
"""

KUWAIT_BANKS = [
    ('KFH', "بيت التمويل الكويتي"),
    ('NBK', "بنك الكويت الوطني"),
    ('BOUBYAN', "بنك بوبيان"),
    ('CBK', "البنك التجاري الكويتي"),
    ('GULF', "بنك الخليج"),
    ('ABK', "البنك الأهلي الكويتي"),
    ('BURGAN', "بنك برقان"),
    ('WARBA', "بنك وربة"),
    ('KIB', "بنك الكويت الدولي"),
]
