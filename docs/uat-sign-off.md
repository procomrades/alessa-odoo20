# اختبار قبول المستخدم — ورقة التوقيع
# User Acceptance Testing — Sign-off Sheet

**v20.0.1.0-kw-baseline** · 34 وحدة · ١٩٥٤ اختباراً آلياً ناجحاً
**v20.0.1.0-kw-baseline** · 34 modules · 1,954 automated tests passing

| | |
|---|---|
| المقاولات / Contracting | http://127.0.0.1:8210 |
| الألمنيوم / Aluminium | http://127.0.0.1:8211 |
| المطابخ / Kitchens | http://127.0.0.1:8212 |

**قبل البدء / Before you start.** الخوادم مربوطة بهذا الجهاز فقط
(`127.0.0.1`)، فلا تُفتح من جهاز آخر. ولا يوجد قيد محاسبي حقيقي في أي من
القواعد الثلاث؛ وهذا هو الغرض من هذه الجولة.
The servers are bound to this machine only — they will not open from
another desk. No real accounting entry exists in any of the three
databases; that is what this round is for.

**كيف تُقرأ هذه الورقة / How to read this sheet.** كل سطر فيه ما يُفعل،
والرقم المتوقَّع بالضبط، وخانة توقيع. والرقم المتوقَّع مكتوب لأن «تحقّق
من أن النظام يحسب صحيحاً» ليست خطوة اختبار: الخطوة أن تُقارن برقم كُتب
مقدَّماً.
Each row gives the action, the **exact expected figure**, and a box to
initial. The figure is written down because "verify the system calculates
correctly" is not a test step — the step is to compare against a number
written in advance.

---

## ١ — المناقصات والكفالة الابتدائية / Tendering and the Tender Bond
**القسم / Department: المناقصات — Tendering**
الوحدات / Modules: `pc_construction_tender`, `pc_construction_bonds`,
`pc_construction_tender_bonds_link`

| # | الخطوة / Step | المتوقَّع / Expected | ✔ |
|---|---|---|---|
| 1.1 | أنشئ مناقصة بمدة سريان ٩٠ يوماً.<br>Create a tender, bid validity 90 days. | «انتهاء سريان العطاء» يُحسب = تاريخ الإغلاق + ٩٠، ولا يُكتب بيد.<br>Validity expiry computes to deadline + 90; it is not typed. | ☐ |
| 1.2 | اضغط «شراء الوثائق».<br>Press Purchase Documents. | ستة مستندات إلزامية تُزرع، و«المستندات جاهزة» = لا.<br>Six mandatory documents appear; Documents Ready = No. | ☐ |
| 1.3 | حاول التقديم الآن.<br>Attempt submission now. | يُرفض، والشريط الأصفر فوق النموذج يسمّي كل مستند ناقص **قبل** الضغط.<br>Refused, and the banner above the form names every missing document **before** you press. | ☐ |
| 1.4 | أنشئ كفالة ابتدائية **مسوّدة** واربطها بالمناقصة.<br>Create a **draft** tender guarantee and attach it. | تُقبل بلا عقد — الكفالة الابتدائية تصدر قبل وجود العقد.<br>Accepted with no contract: a tender bond precedes any contract. | ☐ |
| 1.5 | علّم المستندات جاهزة، واكتب قيمة العطاء، وحاول التقديم.<br>Mark the documents ready, enter the bid, attempt submission. | يُرفض: «ليست سارية — حالتها مسوّدة». الكفالة المسوّدة ليست كفالة عند البنك.<br>Refused: a draft guarantee is not a guarantee at the bank. | ☐ |
| 1.6 | اضبط انتهاء الكفالة **قبل** انتهاء سريان العطاء، وأقرّ سريانها، وحاول التقديم.<br>Set the guarantee to expire **before** the bid validity, activate it, attempt submission. | يُرفض، ويُسمّى التاريخان. **هذا هو الفحص الذي يوفّر مالاً**: كفالة تنتهي والمناقصة تحت التقييم تُعاد بعمولة ثانية.<br>Refused, naming both dates. **This is the check that saves money**: a bond lapsing mid-evaluation is re-issued at a second commission. | ☐ |
| 1.7 | مدّد الكفالة إلى ما بعد سريان العطاء، ثم قدّم.<br>Extend the guarantee beyond the bid validity, then submit. | يُقبل. والتاريخ الذي يقرأه النظام هو «الانتهاء الفعلي» — التمديد إن وُجد.<br>Accepted. The date everything reads is the *effective* expiry. | ☐ |
| 1.8 | اكتب محضر فتح المظاريف: ثلاثة منافسين، أحدهم أقل منّا.<br>Enter the bid opening: three rivals, one below us. | «ترتيبنا» = ٢، و«الفرق عن أقل عطاء» محسوب. وعطاؤنا داخل السلّم لا بجانبه.<br>Our Rank = 2, gap computed. Our own bid is **in** the ladder. | ☐ |
| 1.9 | صحّح قيمة المنافس الأقل لتصبح أعلى منّا.<br>Correct the lowest rival's figure to above ours. | الترتيب يتبع الأرقام فوراً = ١. الترتيب محسوب لا مكتوب.<br>The rank follows the figures at once. | ☐ |
| 1.10 | **أولاً** أنشئ العقد واضبط خانة «المناقصة» فيه، **ثم** علّم المناقصة «فُزنا بها».<br>**First** create the contract and set its Tender field, **then** mark the tender Awarded. | الكفالة تنتقل إلى العقد وتظهر في «الكفالات الصادرة السارية».<br>The guarantee moves onto the contract and appears in its outstanding total. | ☐ |

> **تصحيح لخطة الاختبار / Correction to the test plan.** الترسية **لا
> تُنشئ** العقد: إنشاء عقد قرارٌ له قيمة وجدول دفعات، وزرُّ ترسية ليس
> مكانه. فإن رُسيت المناقصة بلا عقد بقيت الكفالة عليها وقال النظام ذلك،
> وتنتقل عند ربط العقد.
> Awarding does **not** create the contract. Raising a contract is a
> decision with a value and a payment schedule on it, and an award button
> is not where that gets made. Award with no contract and the bond stays on
> the tender, said out loud, and transfers when the contract is linked.

---

## ٢ — جدول الكميات وشجرة التكاليف والفعلي / BoQ, Cost Hierarchy, Site Actuals
**القسم / Department: هندسة الموقع والمشتريات — Site Engineering & Procurement**
الوحدات / Modules: `pc_construction_estimating`, `pc_construction_cost_hierarchy`,
`pc_construction_labour`, `pc_construction_equipment`, `pc_kw_cost_elements`

> **تصحيحان قبل البدء / Two corrections first.**
> **(أ)** عقد التكلفة **مكانية** لا تخصّصية: مبنى، محور، دور، قسم، مرحلة.
> فلا تُنشئ عقداً باسم «إنشائي / كهروميكانيكي / تشطيبات» — تلك عناصر
> تكلفة وتُقرأ تلقائياً من الحسابات. أنشئ «المبنى أ ← الدور الأرضي».
> Cost nodes are **spatial**, not by discipline: Building, Zone, Floor,
> Section, Phase. Do not create nodes named Structural / MEP / Finishes —
> those are cost *elements* and are read automatically from the accounts.
> Create "Building A → Ground Floor" instead.
> **(ب)** لا يوجد زرّ يحوّل تقديراً إلى عقد. التقدير يصير عرض سعر
> (`sale.order`)؛ والعقد يُنشأ ثم يُربط جدول كمياته بالتقدير للمقارنة.
> There is no action that turns an estimate into a contract. An estimate
> becomes a quotation; the contract is created, then its BoQ is linked back
> to the estimate for comparison.

| # | الخطوة / Step | المتوقَّع / Expected | ✔ |
|---|---|---|---|
| 2.1 | المحاسبة ▸ شجرة التكاليف ▸ حسابات عناصر التكلفة.<br>Accounting ▸ Cost Hierarchy ▸ Cost Element Accounts. | تسعة أسطر مزروعة من الدليل: مواد ← ٥١٠٢٠١ … غير مباشرة ← ٥١٠٢٠٩.<br>Nine rows seeded from the chart: material → 510201 … indirect → 510209. | ☐ |
| 2.2 | أنشئ عقدة «المبنى أ» وتحتها «الدور الأرضي».<br>Create node Building A with Ground Floor beneath it. | لكل عقدة حساب تحليلي خاص، والأب يجمع أبناءه.<br>Each node gets its own analytic account; the parent totals its children. | ☐ |
| 2.3 | رحّل فاتورة مورّد مواد ٤٦٥٠٠٫١٢٥ د.ك على حساب ٥١٠٢٠١ وعلى العقدة.<br>Post a supplier material bill of 46,500.125 KWD to account 510201 on the node. | «فعلي المواد» = ٤٦٥٠٠٫١٢٥ بثلاث خانات عشرية.<br>Actual Material = 46,500.125, to three decimals. | ☐ |
| 2.4 | اكتب كشف عمالة يومياً، ٨ ساعات عادية و٢ إضافية، **بتاريخ جمعة**.<br>Enter a daily crew sheet, 8 normal + 2 overtime hours, dated a **Friday**. | الشريط يقول إن الجمعة يوم راحة والمعامل ١٫٥٠، والساعة الإضافية تُحمَّل ١٫٥٠× لا ١٫٠٠×.<br>The banner says Friday is a rest day at 1.50, and the overtime hour costs 1.50×, not 1.00×. | ☐ |
| 2.5 | **شرط مسبق**: تأكّد أن تقويم العامل لا يعمل الجمعة.<br>**Precondition**: check the employee's calendar does not work Friday. | إن كان تقويمه بلا أيام عمل مضبوطة خرج المعامل ١٫٢٥ لا ١٫٥٠ — ونوع اليوم يُقرأ من تقويمه هو.<br>With no attendances configured the multiplier comes out 1.25, not 1.50: the day kind is read from **his own** calendar. | ☐ |
| 2.6 | اكتب كشف تشغيل معدات: معدة مملوكة ومعدة مستأجرة.<br>Enter an equipment deployment sheet: one owned, one hired. | «فعلي المعدات» مقسوماً مملوك/مستأجر. والمستأجر هو الرقم الذي تُطابَق به فاتورة المورّد.<br>Actual Equipment split owned vs hired. The hired figure is what a supplier invoice is checked against. | ☐ |
| 2.7 | جرّب تسجيل المعدة المحسوبة **باليوم** في كشفين عن اليوم نفسه.<br>Try booking a **daily** machine on two sheets for one day. | يُرفض. الساعات تُجزَّأ بين الأجزاء، واليوم لا يُجزَّأ.<br>Refused. Hours divide across zones; a day does not. | ☐ |
| 2.8 | افتح العقدة واقرأ التفصيل.<br>Open the node and read the breakdown. | مواد + عمالة + معدات + مقاولو الباطن + غير مصنَّف = **الفعلي الكلي بالضبط**. كل سطر تحليلي في خانة واحدة.<br>Material + Labour + Equipment + Subcontract + Unclassified = **exactly** Actual Own. Every line in exactly one bucket. | ☐ |
| 2.9 | رحّل تكلفة على حساب غير مربوط بعنصر.<br>Post a cost to an account mapped to no element. | تظهر تحت «فعلي غير مصنَّف» ولا تُسقَط — تفصيلٌ لا تُجمع أجزاؤه إلى إجماليه لا يُصدَّق.<br>It appears under Unclassified rather than being dropped. | ☐ |

---

## ٣ — المستخلصات والمحجوز وإقفال المشروع / Certificates, Retention, Closure
**القسم / Department: المالية — Finance**
الوحدات / Modules: `pc_construction_billing`, `pc_construction_subcontract`,
`pc_construction_lifecycle`, `pc_construction_bonds_closure`

| # | الخطوة / Step | المتوقَّع / Expected | ✔ |
|---|---|---|---|
| 3.1 | عقد بقيمة ١٠٠٠٠٠٠ د.ك، محجوز ضمان ١٠٪، دفعة مقدمة ١٠٪.<br>Contract 1,000,000 KWD, retention 10%, advance 10%. | — | ☐ |
| 3.2 | أصدر مستخلصاً جارياً رقم ١ عند ٣٥٪.<br>Issue Progress Certificate #1 at 35%. | الإجمالي ٣٥٠٠٠٠٫٠٠٠؛ المحجوز ٣٥٠٠٠٫٠٠٠؛ استرداد المقدَّم محسوب بنسبة الاسترداد؛ والصافي = الإجمالي − المحجوز − الاسترداد.<br>Gross 350,000.000; retention 35,000.000; advance recovery per the recovery %; net = gross − retention − recovery. | ☐ |
| 3.3 | حاول تعديل سعر بند في جدول الكميات بعد الشهادة.<br>Try changing a BoQ rate after certification. | يُرفض على **النموذج** لا على الشاشة فقط: البند المشهود عليه يُقفل كميته وسعره.<br>Refused at the **model**, not only on screen. | ☐ |
| 3.4 | أصدر مستخلص مقاول باطن واحجز ضمانه.<br>Issue a subcontractor IPC with retention withheld. | المحجوز يُحسب ويُظهَر، والشهادة لا تُرحَّل مرتين.<br>Retention computed and shown; the certificate does not post twice. | ☐ |
| 3.5 | اقرأ «فعلي مقاولي الباطن» على العقدة.<br>Read Actual Subcontract on the node. | يظهر إن كان قيد الشهادة على حساب ٥١٠٢٠٧ وعلى العقدة.<br>It appears when the certificate's entry hits 510207 **and** carries the node. | ☐ |
| 3.6 | كفالة حسن تنفيذ سارية، ثم حاول إقفال المشروع.<br>With a performance guarantee active, attempt project closure. | يُرفض، وتُسمّى الكفالة بقيمتها. والشريط يقوله قبل الضغط.<br>Refused, naming the guarantee and its amount — on the banner before you press. | ☐ |
| 3.7 | اترك الكفالة تنتهي دون إفراج ثم حاول الإقفال.<br>Let the guarantee expire unreleased, then attempt closure. | يُرفض أيضاً: «انتهت ولم تُقفل». المنتهية ليست مُسوَّاة — لم يُبلَّغ البنك بشيء.<br>Also refused: expired is not settled; nobody told the bank either way. | ☐ |
| 3.8 | سجّل الإفراج عن الكفالة ثم أقفل.<br>Record the bank release, then close. | يُقبل، ويُقال في القيد ما عاد من الهامش النقدي إلى السيولة.<br>Accepted, and the chatter says what cash margin returned to liquidity. | ☐ |

---

## ٤ — الرواتب ونهاية الخدمة وحماية الأجور / Payroll, Indemnity, WPS
**القسم / Department: الموارد البشرية — Human Resources**
الوحدة / Module: `pc_kw_payroll`

| # | الخطوة / Step | المتوقَّع / Expected | ✔ |
|---|---|---|---|
| 4.1 | موظف برقم مدني من ١٢ رقماً وآيبان كويتي من ٣٠ خانة.<br>Employee with a 12-digit Civil ID and a 30-character Kuwaiti IBAN. | يُقبل. ويمكن استخدام `KW81CBKU0000000000001234560101` — رقم تحقّقه صحيح.<br>Accepted. `KW81CBKU0000000000001234560101` is arithmetically valid. | ☐ |
| 4.2 | غيّر رقماً واحداً في وسط الآيبان.<br>Change a single digit in the middle of the IBAN. | يُرفض، **وتُذكر الخانتان الصحيحتان** بعد KW. فالموظف المُبلَّغ بالخطأ فقط يُعيد قراءة الخطاب ويكتب الخطأ نفسه.<br>Refused, **naming the two digits that should be there**. Told only "wrong", a clerk re-reads the letter and types the same thing back. | ☐ |
| 4.3 | اعكس رقمين متجاورين.<br>Transpose two adjacent digits. | يُرفض. MOD-97 يكتشف العكس، وجمع الأرقام لا يكتشفه.<br>Refused. MOD-97 catches a swap; a digit-sum would not. | ☐ |
| 4.4 | شغّل دفعة رواتب شهرية.<br>Run a monthly payslip batch. | — | ☐ |
| 4.5 | تسوية نهاية خدمة: **استقالة بعد ٤ سنوات**، راتب ١٠٠٠ د.ك.<br>Indemnity: **resignation after 4 years**, salary 1,000 KWD. | ٠٫٥ شهر لكل سنة = ٢٫٠ شهر، ثم شريحة الاستقالة. والمقسوم ليس ٢٦ — ٢٦ أجرٌ يومي بالمادة ٦٧ ومكانه بدل الإجازة.<br>0.5 month per year = 2.0 months, then the resignation tier. The divisor is **not** 26: that is Article 67's daily wage and belongs to the leave cash-out. | ☐ |
| 4.6 | تسوية نهاية خدمة: **إنهاء بعد ٧ سنوات**.<br>Indemnity: **termination after 7 years**. | ٠٫٥ شهر × ٥ سنوات + ١٫٠ شهر × سنتين = ٤٫٥ شهر، بسقف ١٨ **شهراً** لا ١٨ سنة.<br>0.5 × 5 + 1.0 × 2 = 4.5 months, capped at 18 **months**, not 18 years. | ☐ |
| 4.7 | رحّل التسوية.<br>Post the settlement. | المخصّص أولاً ثم المصروف بالزائد، والطرف الدائن مستحقٌّ للموظف.<br>Provision first, the excess to expense, the credit to the employee payable. | ☐ |
| 4.8 | أنشئ ملف حماية الأجور لموظف بلا آيبان.<br>Generate a WPS file with one employee lacking an IBAN. | يُسمّى الموظف **قبل** إنشاء الملف لا بعد رفضه من البنك.<br>He is named **before** the file is built, not after the bank bounces it. | ☐ |
| 4.9 | أنشئ الملف لـKFH واقرأه.<br>Generate for KFH and read it. | ثلاث خانات عشرية، وسطر TOTAL يطابق مجموع الأسطر، وUTF-8 بعلامة BOM.<br>Three decimals, a TOTAL line that foots, UTF-8 with BOM. | ☐ |
| 4.10 | **أرسل `docs/wps-specimens/` إلى مدير العلاقات في البنك**.<br>**Send `docs/wps-specimens/` to your bank relationship manager.** | ثمانية بنود للتأكيد في ملف README، أوّلها الثلاث خانات العشرية — وهي الأرجح اختلافاً والأثقل أثراً. **لا تُشغَّل رواتب حقيقية قبل توقيع البنك.**<br>Eight items to confirm in the README, three decimals first — most likely to differ and the costliest. **Do not run live payroll before the bank signs off.** | ☐ |

---

## التوقيع / Sign-off

| القسم / Department | الاسم / Name | التاريخ / Date | التوقيع / Signature |
|---|---|---|---|
| المناقصات / Tendering | | | |
| هندسة الموقع / Site Engineering | | | |
| المشتريات / Procurement | | | |
| المالية / Finance | | | |
| الموارد البشرية / HR | | | |

**ما لم يُختبر هنا / Not covered by this sheet.** تخطيط المسؤول، تصاريح
المستخدمين لكل قسم، الأداء تحت تحميل حقيقي، وصيغ ملفات البنوك قبل
توقيعها. والنسخ الاحتياطي يعمل يومياً ٠٢:١٥ وجُرِّبت استعادته مرة
واحدة بنجاح — فليُجرَّب مرة أخرى بعد أول إدخال حقيقي.
Administrator setup, per-department user rights, performance under real
load, and the bank file formats before they are signed off. Backups run
daily at 02:15 and the restore has been tested once — test it again after
the first real data entry.
