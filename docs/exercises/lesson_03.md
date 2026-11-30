# Lesson 03: Python Controllers

> ระยะเวลาโดยประมาณ: 6–8 ชั่วโมง · ต้องผ่านก่อน: [Lesson 02](lesson_02.md)
> อ่านประกอบ: [FRAPPE_FUNDAMENTALS.md](../FRAPPE_FUNDAMENTALS.md), [WORKFLOW_GUIDE.md](../WORKFLOW_GUIDE.md)

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ คุณจะสามารถ:

1. อธิบายได้ว่า **Controller** คืออะไร และ Frappe หา class ของ DocType เจอได้อย่างไร
2. เรียงลำดับ **controller hooks** ใน Document Lifecycle ได้ถูกต้อง: `before_insert`, `validate`, `before_save`, `on_update`, `before_submit`, `on_submit`, `before_cancel`, `on_cancel`
3. ตัดสินใจได้ว่ากฎแต่ละข้อควรอยู่ใน hook ไหน และ **ทำไม**
4. ใช้ `frappe.throw()` กับ exception class ที่เหมาะสม, `get_doc_before_save()`, `has_value_changed()`
5. อธิบายว่าทำไมกฎธุรกิจที่ "ต้องเป็นจริงเสมอ" ต้องอยู่ใน controller ไม่ใช่ใน API หรือหน้าจอ

---

## 2. แนวคิด (Concepts)

### 2.1 Controller = class Python ของ DocType

ทุก DocType มาตรฐานมีไฟล์ `<doctype>.py` ที่มี class ชื่อเดียวกับ DocType (ตัดช่องว่าง):

| DocType | ไฟล์ | Class |
|---|---|---|
| `Machine` | `doctype/machine/machine.py` | `class Machine(Document)` |
| `Maintenance Request` | `doctype/maintenance_request/maintenance_request.py` | `class MaintenanceRequest(Document)` |

เมื่อเรียก `frappe.get_doc("Machine", "CNC-001")` Frappe จะสร้าง object ของ class `Machine`
ดังนั้น `self` ใน controller **คือ document หนึ่งรายการ** — `self.machine_name`, `self.status` คือค่าของ field

ส่วนบนของ class มีบล็อก `# begin: auto-generated types` ... `# end: auto-generated types`
ซึ่ง Frappe เขียนให้เมื่อ Save DocType ใน developer mode (เพราะ `hooks.py` ตั้ง `export_python_type_annotations = True`)
บล็อกนี้มีไว้ให้ IDE เติมคำอัตโนมัติ (`self.status` เป็น `Literal["Active", ...]`) — **ห้ามแก้ด้วยมือ**

### 2.2 Document Lifecycle

Controller ไม่ได้ถูก "เรียก" โดยโค้ดของเรา แต่ Frappe เรียก method ที่มีชื่อเฉพาะในจังหวะที่กำหนด
(ดูโค้ดจริงใน `apps/frappe/frappe/model/document.py`: `insert()`, `_save()`, `run_before_save_methods()`, `run_post_save_methods()`)

```mermaid
flowchart TB
    subgraph INSERT["doc.insert()"]
        direction TB
        I1[check_permission create] --> I2[before_insert]
        I2 --> I3[ตั้งชื่อ name<br/>before_naming / autoname]
        I3 --> I4[before_validate]
        I4 --> I5[validate]
        I5 --> I6[before_save]
        I6 --> I7[Framework checks<br/>mandatory, select, non_negative,<br/>workflow]
        I7 --> I8[(INSERT)]
        I8 --> I9[after_insert]
        I9 --> I10[on_update]
        I10 --> I11[on_change]
    end
    subgraph SAVE["doc.save()"]
        direction TB
        S1[check_permission write] --> S2[before_validate]
        S2 --> S3[validate]
        S3 --> S4[before_save]
        S4 --> S5[Framework checks]
        S5 --> S6[(UPDATE)]
        S6 --> S7[on_update]
        S7 --> S8[on_change]
    end
    subgraph SUBMIT["doc.submit()  docstatus 0 → 1"]
        direction TB
        U1[before_validate] --> U2[validate]
        U2 --> U3[before_submit]
        U3 --> U4[Framework checks]
        U4 --> U5[(UPDATE docstatus=1)]
        U5 --> U6[on_update]
        U6 --> U7[on_submit]
    end
    subgraph CANCEL["doc.cancel()  docstatus 1 → 2"]
        direction TB
        C1[before_cancel] --> C2[(UPDATE docstatus=2)]
        C2 --> C3[on_cancel]
        C3 --> C4[ตรวจว่าไม่มีเอกสาร submit<br/>ที่ link มาหา]
    end
```

สิ่งที่ต้องจำ (และมักพลาด):

| ข้อเท็จจริง | ผลที่ตามมา |
|---|---|
| `before_insert` ทำงาน **ก่อน** ตั้งชื่อ, `validate` ทำงาน **หลัง** ตั้งชื่อ | ถ้าชื่อมาจาก field (`field:machine_code`) ต้อง normalize field นั้นใน `before_insert` |
| `validate` ทำงานทั้งตอน insert, save และ submit | กฎที่ต้องจริงตลอดชีวิต document ใส่ใน `validate` |
| ตอน **cancel** ไม่มี `validate` | กฎตอนยกเลิกต้องใส่ใน `before_cancel` |
| `validate` ของเราทำงาน **ก่อน** framework checks (mandatory, non_negative, select) | ถ้าโค้ดใน validate อ่านค่า field ที่ยังว่าง ต้องรับมือกับ `None` เอง และ error ของเราอาจแสดงก่อน error ของ framework |
| `on_update` / `on_submit` ทำงานหลังเขียนลงฐานข้อมูล **แต่ยังอยู่ใน transaction เดียวกัน** | ถ้า on_submit throw ข้อมูลทั้งหมดถูก rollback |
| `before_save` ทำงานหลัง `validate` | เหมาะกับการตั้งค่าที่คำนวณได้ "ก่อนเขียน" เช่น `request_number = name` |

### 2.3 เลือก hook ให้ถูก — คำถามที่ใช้ตัดสินใจ

```mermaid
flowchart TD
    Q1{กฎนี้ทำครั้งเดียว<br/>ตอนสร้างใหม่?} -->|ใช่| Q1a{ต้องทำก่อนตั้งชื่อ?}
    Q1a -->|ใช่| BI[before_insert]
    Q1a -->|ไม่| BI2[before_insert หรือ validate + is_new]
    Q1 -->|ไม่| Q2{เป็นการตรวจที่ต้องจริงทุกครั้งที่บันทึก?}
    Q2 -->|ใช่| V[validate]
    Q2 -->|ไม่| Q3{ตรวจเฉพาะตอน submit?}
    Q3 -->|ใช่| BS[before_submit]
    Q3 -->|ไม่| Q4{เป็นผลข้างเคียงหลังบันทึกสำเร็จ<br/>เช่น แก้เอกสารอื่น / ส่งแจ้งเตือน?}
    Q4 -->|ตอนบันทึกทั่วไป| OU[on_update]
    Q4 -->|ตอน submit| OS[on_submit]
    Q4 -->|ตอน cancel| OC[on_cancel]
    Q3 -->|ตอน cancel| BC[before_cancel]
```

### 2.4 `frappe.throw()` และ exception class

`frappe.throw(message, exc=..., title=...)` = แสดงข้อความให้ผู้ใช้ + raise exception + ทำให้ transaction ถูก rollback
ค่าเริ่มต้นของ `exc` คือ `frappe.ValidationError` (HTTP 417)

แอปนี้สร้าง exception เฉพาะไว้ที่
[`maintenance_management/exceptions.py`](../../factory_training/maintenance_management/exceptions.py)
เช่น `DuplicateMaintenanceRequestError` (HTTP 409), `InvalidStatusTransitionError` (409), `IncompleteWorkOrderError`
เพื่อให้ **โค้ด** (tests, API client, frontend) แยกได้ว่ากฎข้อไหนถูกละเมิด โดยไม่ต้องอ่านข้อความภาษาคน:

```python
frappe.throw(
    _("Machine {0} already has an active maintenance request: {1}").format(
        frappe.bold(self.machine), frappe.bold(duplicate[0])
    ),
    exc=DuplicateMaintenanceRequestError,
    title=_("Duplicate Request"),
)
```

`_()` คือฟังก์ชันแปลภาษา (translation) — ห่อข้อความที่ผู้ใช้เห็นทุกครั้ง

### 2.5 ค่าก่อนบันทึก: `get_doc_before_save()` และ `has_value_changed()`

ระหว่าง save Frappe โหลดเวอร์ชันเดิมจากฐานข้อมูลไว้ให้:

- `self.get_doc_before_save()` → document เวอร์ชันในฐานข้อมูลก่อนการแก้ครั้งนี้ (`None` ถ้าเป็นเอกสารใหม่)
- `self.has_value_changed("status")` → `True` ถ้าค่าเปลี่ยน (และ `True` เสมอสำหรับเอกสารใหม่)

ใช้สองตัวนี้เพื่อ (1) ตรวจการเปลี่ยนสถานะที่ไม่อนุญาต (2) ทำงานหนักเฉพาะเมื่อจำเป็น เช่น
`Machine.validate_status_change()` query หา Work Order ค้าง **เฉพาะเมื่อ** status เปลี่ยนเป็น Inactive/Retired

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

- [`doctype/machine/machine.py`](../../factory_training/maintenance_management/doctype/machine/machine.py) — `before_insert`, `validate`, business methods
- [`doctype/spare_part/spare_part.py`](../../factory_training/maintenance_management/doctype/spare_part/spare_part.py) — ตัวอย่าง "สิ่งที่ไม่ต้องเขียน" (ประกาศใน JSON แทน)
- [`doctype/maintenance_request/maintenance_request.py`](../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py) — lifecycle ครบ: `before_insert` → `validate` → `before_save` → `before_submit` → `on_submit` → `before_cancel`
- [`doctype/maintenance_work_order/maintenance_work_order.py`](../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) — `on_update`, `on_submit`, `on_cancel` ที่ไปแก้ Machine
- [`maintenance_management/utils.py`](../../factory_training/maintenance_management/utils.py) — `normalize_code`, `validate_code`
- [`maintenance_management/exceptions.py`](../../factory_training/maintenance_management/exceptions.py)
- `apps/frappe/frappe/model/document.py` (ใน bench) — ต้นฉบับของ lifecycle

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

### ขั้นที่ 1 — อ่าน `machine.py`: ทำไม normalize ใน `before_insert`

```python
def before_insert(self):
    # The document name is taken from machine_code (autoname = "field:machine_code").
    # Frappe assigns the name *after* before_insert and *before* validate, so the code
    # must be normalised here. In validate() it would already be too late: the name
    # " cnc-001" would have been created with the wrong spelling.
    self.machine_code = normalize_code(self.machine_code)

def validate(self):
    validate_code(self.machine_code, "Machine Code")
    self.machine_name = (self.machine_name or "").strip()
    self.validate_dates()
    self.validate_status_change()
```

ทดลองใน console:

```python
m = frappe.get_doc({"doctype": "Machine", "machine_code": "  tst-l03 ", "machine_name": " Lathe for lesson 3 "})
m.insert()
m.name, m.machine_code, m.machine_name
# ('TST-L03', 'TST-L03', 'Lathe for lesson 3')
```

ถ้าย้าย `normalize_code` ไปไว้ใน `validate` จะได้ `name = "  tst-l03 "` (ตามที่ผู้ใช้พิมพ์) แต่ `machine_code = "TST-L03"`
— ชื่อกับรหัสไม่ตรงกัน และพิมพ์ `cnc-001` ซ้ำได้อีกตัว ซึ่งทำลายความหมายของ "รหัสไม่ซ้ำ"

### ขั้นที่ 2 — อ่าน `validate_dates()` แล้วลองให้มันปฏิเสธ

```python
from frappe.utils import add_days, today
m = frappe.get_doc("Machine", "TST-L03")
m.installation_date = add_days(today(), -10)
m.last_maintenance_date = add_days(today(), -20)
m.save()
# frappe.exceptions.ValidationError: Last Maintenance Date cannot be before the Installation Date.
m.reload()          # โหลดค่าจากฐานข้อมูลใหม่ (ทิ้งการแก้ในหน่วยความจำ)
```

สังเกตว่าทุกเงื่อนไขเริ่มด้วย `if installation and last and ...` — วันที่เป็น field ไม่บังคับ
และ `validate` ทำงาน **ก่อน** framework ตรวจ mandatory จึงต้องรับมือกับค่า `None` เสมอ

### ขั้นที่ 3 — อ่าน lifecycle ของ `MaintenanceRequest`

```python
def before_insert(self):
    self.status = RequestStatus.DRAFT      # เอกสารใหม่เริ่ม Draft เสมอ (แม้ client ส่ง "Approved" มา)
    self.set_requested_by()                # ใครแจ้ง — ไม่เชื่อค่าจาก client

def validate(self):                         # insert / save / submit
    self.validate_machine()
    self.validate_request_date()
    self.validate_problem_description()
    self.validate_status_change()
    self.validate_duplicate_request()

def before_save(self):
    self.request_number = self.name        # ตอนนี้มีชื่อ MR-2026-xxxxx แล้ว

def before_submit(self):                    # submit = บันทึกการตัดสินใจของ manager
    self.validate_review_decision()
    self.reviewed_by = frappe.session.user
    self.reviewed_date = now_datetime()

def on_submit(self):                        # ผลข้างเคียง: แจ้งผู้แจ้ง (หลัง commit เท่านั้น)
    frappe.enqueue("...notify_request_decision", queue="short",
                   enqueue_after_commit=True, request_name=self.name)

def before_cancel(self):                    # ไม่มี validate ตอน cancel!
    self.validate_no_active_work_order()
    self.status = RequestStatus.CANCELLED
```

ตอบคำถามระหว่างอ่าน:
- ทำไม `reviewed_by` ถูกตั้งใน `before_submit` ไม่ใช่ใน API ที่กด Approve? → เพราะการ Approve ทำได้หลายช่องทาง
  (ปุ่ม Workflow ใน Desk, API, script) ถ้าตั้งใน API ปุ่มใน Desk จะไม่ได้ค่า
- ทำไมส่ง notification ใน `on_submit` ไม่ใช่ `before_submit`? → ข้อมูลยังไม่ผ่านการตรวจทั้งหมด และ
  `enqueue_after_commit=True` ทำให้ไม่ส่งถ้า transaction ล้มเหลวภายหลัง (Lesson 10)

### ขั้นที่ 4 — `validate_status_change()`: กฎที่ Workflow อย่างเดียวไม่พอ

```python
ALLOWED_TRANSITIONS = {
    RequestStatus.DRAFT: {RequestStatus.OPEN},
    RequestStatus.OPEN: {RequestStatus.APPROVED, RequestStatus.REJECTED},
    RequestStatus.APPROVED: {RequestStatus.CANCELLED},
    RequestStatus.REJECTED: set(),
    RequestStatus.CANCELLED: set(),
}
STATUS_DOCSTATUS = {"Draft": 0, "Open": 0, "Approved": 1, "Rejected": 1, "Cancelled": 2}
```

`validate_status_change()` ใช้ `get_doc_before_save()` เอาสถานะเดิมมาเทียบ และตรวจว่า `status` สอดคล้องกับ
`docstatus` ที่กำลังจะถูกเขียน ทดลอง:

```python
mr = frappe.get_doc("Maintenance Request", frappe.get_all("Maintenance Request", {"status": "Open"}, pluck="name")[0])
mr.status = "Approved"
mr.save()
# InvalidStatusTransitionError: Status Approved requires document status 1. Use the workflow actions to change status.
frappe.db.rollback()
```

Workflow (Lesson 08) บอกว่า "ใคร" กดปุ่มไหนได้ ส่วนตารางนี้บอกว่า "อะไรเป็นไปได้" และผูก status กับ docstatus
ไว้ด้วยกัน — Workflow เป็น configuration ที่ผู้ดูแลแก้ใน UI ได้ แต่กฎนี้เป็น invariant ที่โค้ดส่วนอื่นพึ่งพา

### ขั้นที่ 5 — Controller ที่ไปแก้เอกสารอื่น: `on_submit` ของ Work Order

```python
# maintenance_work_order.py
def on_submit(self):
    frappe.get_doc(MACHINE, self.machine).record_completed_maintenance(
        self.actual_end_date, finished_work_order=self.name
    )
```

และใน `machine.py`:

```python
def _save_as_system(self):
    # The user who completes a work order (a technician) has no write permission on
    # Machine — and should not have it. ...
    self.flags.ignore_permissions = True
    self.save()
```

สองจุดที่ต้องเข้าใจ:
1. **กฎว่าวันที่ของเครื่องเปลี่ยนอย่างไรอยู่ใน `Machine`** (เจ้าของข้อมูล) Work Order แค่บอกว่า "ซ่อมเสร็จวันนี้"
2. `ignore_permissions` ใช้ **เฉพาะ** ผลข้างเคียงที่ระบบทำแทนผู้ใช้ และยังเรียก `save()` เพื่อให้ `Machine.validate()` ทำงาน
   — อย่าใช้ `frappe.db.set_value()` แทน เพราะจะข้าม validation ทั้งหมด

เก็บกวาด drill ของบทนี้:

```python
frappe.db.rollback()      # ถ้ายังไม่ได้ commit อะไร จะไม่มีอะไรค้าง
# ถ้าเผลอ commit TST-L03 ไปแล้ว:
frappe.delete_doc("Machine", "TST-L03"); frappe.db.commit()
```

---

## 5. แบบฝึกหัด (Practical Exercises)

### Drill 3.1 — ทำนายลำดับ hook
ให้ดู `maintenance_work_order.py` แล้วเขียนลำดับ method ของ controller ที่ถูกเรียก เมื่อช่างกด **Complete**
(workflow เปลี่ยน status เป็น Completed แล้วเรียก `doc.submit()`)

**ผลลัพธ์ที่คาดหวัง:** `validate` → `before_submit` → (framework checks) → (UPDATE) → `on_update` → `on_submit`
และบอกได้ว่าการ update Machine เกิดใน `on_submit`, การตรวจ findings/solution/labor_hours เกิดใน `before_submit`

### Drill 3.2 — หา bug ในโค้ดนี้ (ไม่ต้องรัน)
```python
class SparePart(Document):
    def validate(self):
        self.part_code = self.part_code.strip().upper()
```
**ผลลัพธ์ที่คาดหวัง:** ระบุปัญหาได้ 2 ข้อ: (1) normalize ช้าเกินไป เพราะ name ถูกตั้งไปแล้ว
(2) `self.part_code` อาจเป็น `None` → `AttributeError` ก่อน framework จะแจ้งว่าต้องกรอก

### Drill 3.3 — `has_value_changed`
ใน console โหลด Machine `CNC-001` แล้วเรียก `m.has_value_changed("machine_name")` **โดยยังไม่ได้แก้อะไรเลย**
ได้ผลอะไร? เพราะอะไร?

```python
m = frappe.get_doc("Machine", "CNC-001")
m.has_value_changed("machine_name")
m.get_doc_before_save()
```

**ผลลัพธ์ที่คาดหวัง:** ได้ `True` และ `None` — `has_value_changed()` คืน `True` เมื่อยังไม่มี "เวอร์ชันก่อนบันทึก"
(`_doc_before_save`) ซึ่ง Frappe จะโหลดให้ **ระหว่าง** `save()` เท่านั้น (`check_if_latest()` เรียก `load_doc_before_save()`)
ข้อสรุป: ใช้ method นี้ภายใน hook ของการ save (`validate`, `before_save`, `on_update`) เท่านั้น
ดูโค้ดจริงที่ `apps/frappe/frappe/model/document.py` เมธอด `has_value_changed`

### แบบฝึกหัดหลัก
- [EX04 — Default technician from Machine Category](practice/ex04-category-default-technician.md) (เลือก hook ให้ถูก: ค่าเริ่มต้นตอนสร้าง)
- [EX06 — Request SLA due date](practice/ex06-request-sla-due-date.md) (ค่าที่ server คำนวณ, ห้าม client แก้)

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- อธิบาย Document Lifecycle ด้วยแผนภาพของตัวเองได้ (insert / save / submit / cancel)
- อ่าน controller ของแอปแล้วบอกได้ว่าแต่ละกฎอยู่ใน hook ไหนและเพราะอะไร
- EX04 และ EX06 ผ่าน exercise tests และ baseline tests ยังผ่าน
- โค้ดของคุณใช้ `frappe.throw()` พร้อม `_()` และ exception ที่เหมาะสม ไม่ใช่ `raise Exception("...")`

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ทำไมเป็นปัญหา | ทำอย่างไรแทน |
|---|---|---|
| normalize field ที่ใช้ตั้งชื่อใน `validate` | ชื่อถูกตั้งไปแล้ว | ทำใน `before_insert` |
| ใส่กฎตอนยกเลิกไว้ใน `validate` | cancel ไม่เรียก `validate` | ใช้ `before_cancel` |
| เรียก `self.save()` ภายใน `validate`/`on_update` ของตัวเอง | recursion หรือบันทึกซ้ำ | แค่ตั้งค่า `self.x = ...` ใน `validate`/`before_save` Frappe จะบันทึกให้ |
| เรียก `frappe.db.commit()` ใน controller | ทำลายความเป็น transaction: ถ้าขั้นต่อไป fail ข้อมูลครึ่งเดียวถูก commit ไปแล้ว | ปล่อยให้ Frappe commit ตอนจบ request |
| ส่ง notification / เรียกระบบภายนอกใน `validate` | ถ้า save fail ทีหลัง ข้อความถูกส่งไปแล้ว | ใช้ `on_update`/`on_submit` + `enqueue_after_commit=True` |
| `raise Exception("...")` หรือ `raise ValueError` | ผู้ใช้ไม่เห็นข้อความดี ๆ, HTTP 500 | `frappe.throw(_("..."), exc=...)` |
| อ่านค่า field แล้วถือว่าไม่เป็น `None` | `validate` ทำงานก่อน mandatory check | ป้องกัน `None` เสมอ (`(self.x or "").strip()`) |
| ใช้ `frappe.db.set_value()` แก้เอกสารอื่นเพื่อ "ข้าม permission" | ข้าม validation ของเอกสารนั้นทั้งหมด | `doc.flags.ignore_permissions = True; doc.save()` เฉพาะผลข้างเคียงของระบบ |
| คาดว่า error ของ framework (`NonNegativeError`) จะมาก่อน error ของเรา | `validate` ของเราทำงานก่อน framework checks | เขียน test ให้ตรงกับลำดับจริง (ดู `test_negative_quantity_is_rejected`) |

---

## 8. คำถามทบทวน (Knowledge Check)

> คำตอบอยู่ที่ `instructor/answer_key/lesson_03.md`

1. Frappe รู้ได้อย่างไรว่าต้องใช้ class `MaintenanceRequest` กับ DocType `Maintenance Request`?
2. ทำไมการแปลง `machine_code` เป็นตัวพิมพ์ใหญ่ต้องอยู่ใน `before_insert` ไม่ใช่ `validate`?
3. `before_save` ของ `MaintenanceRequest` ตั้ง `request_number = self.name` — ถ้าย้ายไปไว้ใน `before_insert` จะเกิดอะไรขึ้น?
4. ทำไม `reviewed_by` และ `reviewed_date` จึงถูกตั้งใน controller (`before_submit`) แทนที่จะตั้งใน API `approve_request`?
5. ถ้าเพิ่มกฎ "ห้ามยกเลิก request ถ้ามี work order ค้าง" ไว้ใน `validate` กฎนี้จะทำงานตอนยกเลิกไหม? เพราะอะไร?
6. อธิบายความต่างระหว่าง "Workflow ตรวจ transition" กับ `ALLOWED_TRANSITIONS` + `STATUS_DOCSTATUS` ใน controller ทำไมต้องมีทั้งสองอย่าง?
7. ใน `Machine._save_as_system()` ทำไมจึงใช้ `flags.ignore_permissions = True` + `save()` แทน `frappe.db.set_value()`?
8. ถ้า `on_submit` ของ Work Order (ที่ไปแก้ Machine) เกิด exception ข้อมูลของ Work Order ที่ submit ไปแล้วจะเป็นอย่างไร?
9. Test `test_negative_quantity_is_rejected` คาดหวัง `frappe.ValidationError` ไม่ใช่ `frappe.NonNegativeError` ทั้งที่ field มี `non_negative: 1` เพราะอะไร?

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] วาด Document Lifecycle ของ insert / save / submit / cancel ได้ถูกลำดับ
- [ ] ทำขั้นที่ 1–5 และ Drill 3.1–3.3 ได้ พร้อมอธิบายผลลัพธ์
- [ ] อธิบายได้ว่ากฎแต่ละข้อใน `maintenance_request.py` อยู่ใน hook นั้นเพราะอะไร
- [ ] EX04, EX06 ผ่าน (exercise tests + baseline tests + ruff)
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 7 จาก 9 ข้อ
