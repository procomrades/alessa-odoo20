# Running a contract end to end — مقاولات دار العيسي

A full cycle on the contracting demo, quotation to closed contract, in the
order the system expects. Each step says where to click, what to enter, and
what to check before moving on.

Server: **http://127.0.0.1:8210** · login `admin` / `admin`

The four subcontractor approval levels are separate logins, because one person
may not take two steps: `engineer`, `surveyor`, `pm`, `finance`, all
`demo1234`.

---

## 1. Win the work

**Sales ▸ Orders ▸ Quotations ▸ New**

| Field | Value |
|---|---|
| Customer | عبدالعزيز راشد |
| Order line | `أعمال إنشائية — فيلا سكنية`, qty 1, price 8,125.000 |

Add a section line per BoQ item if you want the quote to read like a bill of
quantities: **Add a section**, then the lines under it.

Press **Confirm**. The product is set to `project_only`, so confirming
creates the project *and* its analytic account — that analytic account is
what every cost will later be charged to. Open the **Project** smart button
to confirm it exists before going further.

## 2. Open the contract

**Accounting ▸ Contracting ▸ Contracts ▸ New**

| Field | Value |
|---|---|
| Project | the project the quotation created |
| Customer | عبدالعزيز راشد |
| Contract value | 8,125.000 |
| Estimated cost | 6,500.000 |
| Retention % | 10 |
| Advance % | 10 |
| POC method | Cost to cost |

Press **Open**. The contract draws its number and starts tracking.

> **Completion is cost to cost.** It is `actual cost / estimated cost`, and
> actual cost means postings on the project's analytic account. Nothing you
> do on the contract moves it — only real cost does. This is deliberate:
> revenue follows the work, never the billing.

## 3. Take the advance

**Accounting ▸ Contracting ▸ Customer Advances ▸ New** — 10% of the contract,
812.500. **Post**.

The advance is a liability, not revenue. It is recovered automatically from
each payment certificate.

## 4. Buy and receive

**Purchase ▸ Orders ▸ New** — vendor `شركة الصفاة لمواد البناء`, the
materials, confirm.

**Receipt** smart button ▸ **Validate** — stock arrives at the project's
location.

**Vendor bill** ▸ set the analytic distribution to the project's analytic
account ▸ **Confirm**.

> The analytic distribution is the step people skip. Without it the cost never
> reaches the contract, completion stays at zero, and no revenue can be
> recognised. If completion is not moving, this is why.

## 5. Issue the interim payment certificate

**Accounting ▸ Contracting ▸ Payment Certificates ▸ New**

| Field | Value |
|---|---|
| Contract | the contract |
| Cumulative amount | value certified **to date**, not this period |

The system works out this period, retention at 10%, and advance recovery.
**Submit ▸ Approve ▸ Post**.

Posting creates a **customer invoice** — follow the smart button on the
certificate. Retention sits on 110303 as another current asset, so it is
never deducted from revenue and never ages as a receivable.

Register the payment on the invoice when the customer pays.

## 6. Recognise revenue

**Accounting ▸ Contracting ▸ Revenue Recognition ▸ New** — pick the contract,
**Post**. The amount is computed, not typed: it is completion × contract value
less what has already been recognised.

Check on the contract: **revenue recognised** must equal
**completion × contract value**. If it does not, something is wrong — that
single identity is the control the whole design rests on.

## 7. Subcontract a package

**Subcontractors ▸ Subcontracts ▸ New** — vendor
`مؤسسة الديرة للمقاولات العامة`, add BoQ lines, **Open**.

Then the four-eyes cycle, each as a different login:

1. `engineer` — **New** certificate ▸ **Load BoQ** ▸ enter cumulative
   quantities ▸ **Submit**
2. `surveyor` — **Approve (QS)**
3. `pm` — **Approve (PM)**
4. `finance` — **Approve (Finance)** ▸ **Post**

Posting creates the **vendor bill** — the smart button on the certificate.

> Try approving your own certificate as `engineer`. It is refused. So is
> submitting one with nothing measured, and so is certifying more than the
> contract quantity. Those refusals are the demo.

## 8. Run the site

- **Material Requests** — raise, approve, and watch it refuse to approve
  until the material is actually covered by a purchase order and received
- **Accounting ▸ Petty Cash** — fund a custody, settle vouchers, return the
  balance, close it. It will not close holding money
- **Drawings ▸ Drawing Register** — submit a revision, have the consultant
  return it approved-with-comments, issue a transmittal for construction
- **Overhead ▸ Allocations** — spread indirect cost across projects
- **Cost Hierarchy ▸ Cost by Building** — cost rolled up by building and axis

## 9. Close out

1. **Retention Releases** — release the retention held, post it
2. Final payment certificate, final revenue recognition
3. Contract: **revenue recognised = contract value**, retention outstanding
   **0.000**, contract position **0.000**
4. Press **Close** on the contract

---

## Checks worth running at any point

| Question | Where |
|---|---|
| Does the ledger balance? | Accounting ▸ Reporting ▸ Trial Balance |
| Is revenue right? | contract: recognised == completion × value |
| Is retention out of the ageing? | Partner Ledger — 110303 is not a receivable |
| What is the project costing? | Project ▸ analytic account |

## If something will not move

| Symptom | Cause |
|---|---|
| Completion stuck at 0% | vendor bills have no analytic distribution |
| "certifies nothing" | quantities loaded but none measured |
| Certificate will not post | retention account must not be a receivable |
| Cannot approve | that login already signed, or holds the wrong level |
| Requisition will not approve | raise the purchase order and receive the goods |
| Custody will not close | return the balance to the bank first |
