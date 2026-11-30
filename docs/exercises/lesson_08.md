# Lesson 08: Workflow and Document Lifecycle

> ระยะเวลาโดยประมาณ: 1 วัน
> ก่อนเริ่มบทนี้ควรผ่าน Lesson 03 (Controller lifecycle hooks), Lesson 06 (Roles) และ Lesson 07 (Service layer)

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ ผู้เรียนจะสามารถ:

1. อธิบายส่วนประกอบของ **Frappe Workflow**: Workflow State, Workflow Action, Transition, Allowed Role, Allow Self Approval, Only Allow Edit For
2. แยกให้ออกระหว่าง **status ทางธุรกิจ** (`status` field) กับ **`docstatus`** ของ Frappe (0 Draft / 1 Submitted / 2 Cancelled) และอธิบายว่าทำไมต้องมีทั้งสองอย่าง
3. อธิบายกลไก **Submit / Cancel / Amend** และ field ประเภท `allow_on_submit`
4. อธิบายว่า Workflow บังคับอะไรบน server และ **ไม่** บังคับอะไร (`allow_edit` บังคับแค่ใน UI)
5. อ่าน controller invariants (`ALLOWED_TRANSITIONS`, `STATUS_DOCSTATUS`) และอธิบายว่ามันปิดช่องโหว่อะไรที่ Workflow ปิดไม่ได้
6. ใช้งาน Workflow ทั้งสองตัวของระบบผ่าน Desk ในนามผู้ใช้ฝึกหัด และตรวจสอบผลใน database

---

## 2. แนวคิด (Concepts)

### 2.1 Workflow คืออะไร

**Workflow** ใน Frappe คือ *เอกสารตั้งค่า* (DocType `Workflow`) ที่บอกว่า

- เอกสารประเภทหนึ่งมี **สถานะ (state)** อะไรบ้าง และแต่ละสถานะตรงกับ `docstatus` ไหน
- จากสถานะหนึ่งไปอีกสถานะ ต้องกด **action** อะไร และ **role ไหน** มีสิทธิ์กด
- ใครแก้เอกสารได้ในแต่ละสถานะ (`allow_edit` — มีข้อจำกัด ดูข้อ 2.5)

เมื่อ Workflow active Frappe จะ:

- แสดงปุ่ม **Actions** บนฟอร์มแทนปุ่ม Submit/Cancel ปกติ
- เมื่อกด action จะเรียก `frappe.model.workflow.apply_workflow(doc, action)` ซึ่งตรวจว่า transition นี้มีอยู่จริง ผู้ใช้มี role ที่อนุญาต และ (ถ้าตั้งไว้) ไม่ใช่การอนุมัติงานของตัวเอง จากนั้นจะ `save()` / `submit()` / `cancel()` ตาม `docstatus` ของสถานะปลายทาง และบันทึก Comment ประเภท Workflow
- เมื่อใครก็ตาม save เอกสาร (รวมทั้งผ่าน REST API) Frappe เรียก `validate_workflow()` ตรวจว่าการเปลี่ยนค่า state field เป็น transition ที่ role ของผู้ใช้ทำได้

ในระบบนี้ Workflow ทั้งสองตัวเก็บเป็น **fixtures** ใน [`factory_training/fixtures/workflow.json`](../../factory_training/fixtures/workflow.json) และใช้ field `status` ของเราเป็น `workflow_state_field`

> **Fixtures ถูก import ใหม่ทุกครั้งที่ `bench migrate`** (ลบแล้วสร้างใหม่) ถ้าคุณแก้ Workflow ใน Desk แล้วไม่ export กลับเป็นไฟล์ การแก้นั้นจะหายในการ migrate ครั้งถัดไป ให้แก้แล้ว export ด้วย `bench --site <site> export-fixtures --app factory_training`

### 2.2 `docstatus` — สถานะการ "ยืนยัน" เอกสารของ Frappe

| `docstatus` | ชื่อ | ความหมาย | แก้ไขได้ไหม |
|---|---|---|---|
| 0 | Draft | ยังไม่ยืนยัน | ได้ (ตามสิทธิ์) |
| 1 | Submitted | ยืนยันแล้ว — เป็น "หลักฐาน" | ไม่ได้ ยกเว้น field ที่ตั้ง `allow_on_submit` |
| 2 | Cancelled | ยกเลิกแล้ว — เก็บไว้เพื่อ audit | ไม่ได้ (ทำได้แค่ Amend เป็นเอกสารใหม่) |

`docstatus` มีเฉพาะ DocType ที่ตั้ง `is_submittable: 1` (Maintenance Request และ Maintenance Work Order ในระบบนี้) ข้อดีคือ Frappe **ล็อกเอกสารให้เอง** หลัง submit — ไม่ต้องเขียนโค้ดกันแก้ไข

### 2.3 Status ทางธุรกิจ ≠ docstatus

ธุรกิจต้องการสถานะมากกว่า 3 แบบ เช่น ใบสั่งงานมี Draft, Open, In Progress ซึ่งทั้งหมด **ยังแก้ไขได้** (docstatus 0) ความสัมพันธ์จึงเป็น "หลายสถานะต่อหนึ่ง docstatus"

```mermaid
stateDiagram-v2
    direction LR
    state "docstatus 0 (แก้ไขได้)" as D0 {
        Draft --> Open: Send for Review<br/>(Maintenance User / Manager)
    }
    state "docstatus 1 (ล็อก)" as D1 {
        Approved
        Rejected
    }
    state "docstatus 2" as D2 {
        Cancelled
    }
    Open --> Approved: Approve<br/>(Manager, ห้ามอนุมัติของตัวเอง)
    Open --> Rejected: Reject<br/>(Manager, ต้องมี Review Comment)
    Approved --> Cancelled: Cancel<br/>(Manager, ต้องไม่มี Work Order ค้าง)
```

*Maintenance Request Workflow*

```mermaid
stateDiagram-v2
    direction LR
    state "docstatus 0 (แก้ไขได้)" as W0 {
        Draft --> Open: Release<br/>(Manager, ต้องมีช่าง)
        Open --> InProgress: Start<br/>(Technician / Manager)
    }
    state "docstatus 1 (ล็อก)" as W1 {
        Completed
    }
    state "docstatus 2" as W2 {
        Cancelled
    }
    InProgress --> Completed: Complete<br/>(ต้องมี Findings, Solution, Labor Hours)
    Completed --> Cancelled: Cancel<br/>(Manager, ต้องมี Cancellation Reason)
    state "In Progress" as InProgress
```

*Maintenance Work Order Workflow*

| เอกสาร | status | docstatus | เกิดอะไรขึ้นในโค้ด |
|---|---|---|---|
| Maintenance Request | Draft | 0 | `before_insert`: บังคับเป็น Draft และตั้ง `requested_by` |
| | Open | 0 | รอผู้จัดการ |
| | Approved / Rejected | 1 | `before_submit`: ตั้ง `reviewed_by`, `reviewed_date`; `on_submit`: แจ้งผู้ขอ (enqueue after commit) |
| | Cancelled | 2 | `before_cancel`: ห้ามถ้ามี Work Order ค้าง |
| Maintenance Work Order | Draft / Open / In Progress | 0 | `on_update`: เริ่มงาน → Machine เป็น "Under Maintenance"; Release → แจ้งช่าง |
| | Completed | 1 | `before_submit`: ตรวจข้อมูลครบ; `on_submit`: อัปเดตวันบำรุงรักษาของ Machine |
| | Cancelled | 2 | `before_cancel`: ต้องมีเหตุผล; `on_cancel`: คำนวณวันบำรุงรักษาใหม่ |

### 2.4 Submit, Cancel, Amend ทำงานอย่างไร

- **Submit**: `doc.submit()` ตั้ง `docstatus = 1` แล้ว save ลำดับ hooks: `validate` → `before_submit` → [บันทึก] → `on_update` → `on_submit`
- **Update after submit**: แก้ field ที่ `allow_on_submit: 1` บนเอกสารที่ submit แล้ว (เช่น `cancellation_reason` ของ Work Order) → ปุ่ม **Update** ใน Desk; hooks: `before_update_after_submit` / `on_update_after_submit` (ไม่เรียก `validate`)
- **Cancel**: `doc.cancel()` ตั้ง `docstatus = 2`; hooks: `before_cancel` → [บันทึก] → `on_cancel` สังเกตว่า **`validate()` ไม่ถูกเรียกตอน cancel** — กฎที่ต้องใช้ตอน cancel จึงอยู่ใน `before_cancel`
- **Amend**: สร้างเอกสาร **ใหม่** จากเอกสารที่ cancel แล้ว โดยตั้ง `amended_from` ชื่อจะเป็น `MWO-2026-00001-1` Desk คัดลอกค่าทุกอย่าง **ยกเว้น** field ที่ `no_copy: 1` และตั้ง docstatus เป็น 0

นี่คือเหตุผลที่ `before_insert()` ของทั้งสอง controller **บังคับ status เป็น Draft เสมอ**:

```python
	def before_insert(self):
		# Amendments and API clients may send any status; a new work order is always Draft.
		self.status = WorkOrderStatus.DRAFT
```

ถ้าไม่มีบรรทัดนี้ เอกสาร Amend จะติด status "Cancelled" มาจากใบเดิม (ใน test, `frappe.copy_doc()` ยังคัดลอก docstatus และ field `no_copy` มาด้วย — ดู `test_amended_work_order_starts_as_draft`)

### 2.5 สิ่งที่ Workflow บังคับ และไม่บังคับ บน server

| ความสามารถ | บังคับบน server? | หมายเหตุ |
|---|---|---|
| Transition ต้องมีอยู่จริง และ role ของผู้ใช้อนุญาต | ใช่ (`apply_workflow`, `validate_workflow`) | REST API ก็ถูกตรวจ |
| Allow Self Approval = 0 | ใช่ แต่เฉพาะตอนกด action ผ่าน `apply_workflow` | เทียบกับ `owner` ของเอกสาร |
| **Only Allow Edit For** (`allow_edit`) | **ไม่** — บังคับแค่ใน Desk UI (ฟอร์มเป็น read-only) | ต้องใช้ permlevel / controller แทน |
| ความสอดคล้อง status ↔ docstatus เมื่อ save ตรง ๆ | **ไม่ครบ** | เช่น save `status = "Completed"` โดยไม่ submit |

ข้อสุดท้ายสำคัญมาก ลองดูการโจมตีสองแบบที่ Workflow อย่างเดียวกันไม่ได้:

1. **Save status ปลายทางโดยไม่ submit** — ช่างส่ง `{"status": "Completed"}` ผ่าน REST `validate_workflow()` เห็นว่า "In Progress → Completed" เป็น transition ที่ช่างทำได้ จึงปล่อยผ่าน แต่เอกสารยังเป็น docstatus 0 (ยังแก้ได้ และ `on_submit` ไม่เคยทำงาน — Machine ไม่ถูกอัปเดต)
2. **Submit ข้ามขั้น** — ช่างเรียก `submit()` บนใบที่ยัง Open status ไม่เปลี่ยน จึงไม่มี "transition" ให้ตรวจ แล้ว Frappe ตั้ง state เป็นสถานะ docstatus 1 ให้เอง → ข้าม "In Progress" ไปเลย

Controller ของเราปิดทั้งสองช่องด้วยตารางสองตาราง ([`maintenance_work_order.py`](../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py)):

```python
ALLOWED_TRANSITIONS = {
	WorkOrderStatus.DRAFT: {WorkOrderStatus.OPEN},
	WorkOrderStatus.OPEN: {WorkOrderStatus.IN_PROGRESS},
	WorkOrderStatus.IN_PROGRESS: {WorkOrderStatus.COMPLETED},
	WorkOrderStatus.COMPLETED: {WorkOrderStatus.CANCELLED},
	WorkOrderStatus.CANCELLED: set(),
}

STATUS_DOCSTATUS = {
	WorkOrderStatus.DRAFT: 0,
	WorkOrderStatus.OPEN: 0,
	WorkOrderStatus.IN_PROGRESS: 0,
	WorkOrderStatus.COMPLETED: 1,
	WorkOrderStatus.CANCELLED: 2,
}
```

และใน `validate_status_change()`:

```python
		# Blocks shortcuts such as saving {"status": "Completed"} without submitting, or
		# calling submit() on an Open work order (which would skip "In Progress").
		expected_docstatus = STATUS_DOCSTATUS[self.status]
		if self.docstatus != expected_docstatus:
			frappe.throw(...)
```

**ทำไมไม่ใช้ Workflow อย่างเดียว?** เพราะ Workflow คือ *ข้อมูลตั้งค่า* ที่ admin แก้ใน UI ได้ ส่วนตารางใน controller คือ *กฎทางธุรกิจ* ที่โค้ดส่วนอื่น (machine dates, cost, reports) พึ่งพา แบ่งหน้าที่ดังนี้:

- **Workflow** ตอบว่า *ใคร* กดปุ่มไหนได้ และสร้างปุ่มใน UI
- **Controller** ตอบว่า *อะไรเป็นไปได้* และสถานะสอดคล้องกับ docstatus เสมอ

> ถ้าคุณเพิ่ม transition ใหม่ใน Workflow (เช่น EX11 "Request More Info") ต้องเพิ่มใน `ALLOWED_TRANSITIONS` ด้วย ไม่อย่างนั้น controller จะปฏิเสธ — นี่คือ "สองที่ที่ต้องแก้คู่กัน" โดยตั้งใจ

### 2.6 Self approval และ segregation of duties

ใน fixture transition `Approve` และ `Reject` ตั้ง `allow_self_approval: 0` → `apply_workflow` จะปฏิเสธถ้าผู้กดเป็น `owner` ของเอกสาร (ข้อความ "Self approval is not allowed") นอกจากนี้ controller ยังตรวจ `requested_by` ใน `validate_review_decision()` อีกชั้น (กรณีที่ owner กับ requested_by ต่างกัน):

```python
		if frappe.session.user == self.requested_by and frappe.session.user != "Administrator":
			frappe.throw(
				_("You cannot review a maintenance request that you requested yourself."),
				frappe.PermissionError,
				...
```

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

| ไฟล์ | บทบาท |
|---|---|
| [`factory_training/fixtures/workflow.json`](../../factory_training/fixtures/workflow.json) | Workflow ทั้งสองตัว (states, transitions, roles) |
| [`factory_training/fixtures/workflow_state.json`](../../factory_training/fixtures/workflow_state.json), [`workflow_action_master.json`](../../factory_training/fixtures/workflow_action_master.json) | ชื่อสถานะและชื่อ action |
| [`factory_training/hooks.py`](../../factory_training/hooks.py) | `fixtures = [...]` สำหรับ export |
| [`.../doctype/maintenance_request/maintenance_request.py`](../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py) | invariants ของคำขอ, `before_submit`, `before_cancel` |
| [`.../doctype/maintenance_work_order/maintenance_work_order.py`](../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) | invariants ของใบสั่งงาน, lifecycle ครบทุก hook |
| [`.../doctype/machine/machine.py`](../../factory_training/maintenance_management/doctype/machine/machine.py) | `mark_under_maintenance`, `record_completed_maintenance`, `recalculate_maintenance_dates` |
| [`.../constants.py`](../../factory_training/maintenance_management/constants.py) | `RequestStatus`, `RequestAction`, `WorkOrderStatus`, `WorkOrderAction` |
| [`.../tests/test_workflow.py`](../../factory_training/maintenance_management/tests/test_workflow.py) | ทดสอบทุก transition, การปฏิเสธ, cancel, amend |
| Frappe: `apps/frappe/frappe/model/workflow.py` | `apply_workflow`, `validate_workflow`, `has_approval_access` |

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

> ใช้ site `factory-training.localhost` เปิด browser สองหน้าต่าง (หรือหน้าต่าง private) เพื่อ login เป็นผู้ใช้ต่างคนกัน รหัสผ่านผู้ใช้ฝึกหัดทุกคน: `Train#Factory2026`

### Step 1 — อ่าน Workflow ใน Desk

1. Login เป็น `Administrator` เปิด `/app/workflow/Maintenance Request Workflow`
2. ดูตาราง **States**: แต่ละสถานะมี Doc Status และ Only Allow Edit For อะไร (สังเกตว่า Draft มีสองแถวสำหรับสอง role)
3. ดูตาราง **Transitions**: แถว Approve มี Allow Self Approval = 0
4. เปิด `/app/workflow/Maintenance Work Order Workflow` แล้ววาด state diagram ลงกระดาษเอง เทียบกับข้อ 2.3

### Step 2 — Maintenance Request ตั้งแต่ Draft ถึง Approved

1. Login เป็น `ft.operator1@example.com` → `/app/maintenance-request/new`
2. เลือก Machine (เช่น `CNV-001`) Priority = High, Problem Description = "สายพานลื่นที่สถานี 2 ทำให้ชิ้นงานติด"
3. **Save** — สังเกตชื่อ `MR-2026-000xx`, status = Draft, `Requested By` ถูกตั้งเป็นตัวคุณเอง
4. กด **Actions → Send for Review** — status = Open
5. ลอง Machine เดิมอีกใบ — ควรเจอ "Duplicate Request" (ดูกฎใน `validate_duplicate_request`)
6. Login เป็น `ft.manager@example.com` เปิดคำขอเดียวกัน → **Actions → Approve**
7. สังเกต: ฟอร์มกลายเป็น read-only (docstatus 1), `Reviewed By` / `Reviewed Date` ถูกตั้ง, timeline มี Comment "Approved"

### Step 3 — ดู status กับ docstatus ใน database

```bash
bench --site factory-training.localhost mariadb
```

```sql
SELECT name, status, docstatus, requested_by, reviewed_by
FROM `tabMaintenance Request`
ORDER BY creation DESC LIMIT 5;
```

ผลลัพธ์ที่คาดหวัง (ตัวอย่าง):

```
+---------------+----------+-----------+--------------------------+------------------------+
| name          | status   | docstatus | requested_by             | reviewed_by            |
+---------------+----------+-----------+--------------------------+------------------------+
| MR-2026-00009 | Approved |         1 | ft.operator1@example.com | ft.manager@example.com |
| MR-2026-00008 | Draft    |         0 | ft.operator2@example.com | NULL                   |
| MR-2026-00007 | Open     |         0 | ft.operator1@example.com | NULL                   |
...
```

ออกด้วย `exit`

### Step 4 — Work Order ตลอดวงจร

1. ในฐานะ `ft.manager@example.com` เปิดคำขอที่เพิ่งอนุมัติ → ปุ่ม **Create Work Order** (มาจาก `maintenance_request.js`)
2. ในใบสั่งงาน: เลือก Assigned Technician = `ft.tech1@example.com` (dropdown แสดงเฉพาะช่าง — `technician_query`), Save
3. **Actions → Release** (status = Open) — ระบบจะ enqueue การแจ้งเตือนช่าง
4. Login เป็น `ft.tech1@example.com` → เปิด `/app/maintenance-work-order` เห็นเฉพาะงานของตัวเอง (row-level permission จาก Lesson 06)
5. **Actions → Start** → status = In Progress, `Actual Start Date` ถูกตั้งอัตโนมัติ เปิด Machine ดู status = "Under Maintenance"
6. ลองกด **Actions → Complete** ทันทีโดยยังไม่กรอกอะไร → ข้อความ "The work order cannot be completed. Missing: Findings, Solution, Labor Hours (greater than zero)"
7. กรอก Findings, Solution, Labor Hours = 1.5 เพิ่มอะไหล่ 1 แถว แล้ว Save → สังเกตว่าลองแก้ Labor Rate ไม่ได้ (permlevel 1)
8. **Actions → Complete** → docstatus 1, ต้นทุนรวมคำนวณแล้ว เปิด Machine: status = Active, `Last Maintenance Date` = วันนี้, `Next Maintenance Date` = วันนี้ + interval ของ Machine Category

### Step 5 — Cancel และ Amend

1. Login เป็น `ft.manager@example.com` เปิดใบสั่งงานที่ Completed
2. กด **Actions → Cancel** ทันที → error "Cancellation Reason Required"
3. ขยายส่วน **Cancellation** กรอกเหตุผล แล้วกด **Update** (นี่คือ update after submit — `cancellation_reason` มี `allow_on_submit`)
4. **Actions → Cancel** อีกครั้ง → status = Cancelled, docstatus 2 เปิด Machine ดูว่า `Last Maintenance Date` ถูกคำนวณใหม่จากใบที่ยังนับอยู่ (`on_cancel` → `recalculate_maintenance_dates`)
5. กด **Amend** → เอกสารใหม่ชื่อ `...-1` status = Draft, Findings ว่าง (no_copy)

### Step 6 — ลอง transition ที่ "ห้าม" แล้วอ่าน error

เปิด `bench --site factory-training.localhost console`:

```python
from frappe.model.workflow import apply_workflow

# (ก) ผู้ใช้ทั่วไปพยายามอนุมัติ
frappe.set_user("ft.operator1@example.com")
doc = frappe.get_doc("Maintenance Request", "MR-2026-00007")   # คำขอที่ Open
apply_workflow(doc, "Approve")
```

คาดหวัง: `WorkflowTransitionError: Not a valid Workflow Action` (operator ไม่มี transition นี้)

```python
# (ข) ผู้จัดการอนุมัติคำขอที่ตัวเองสร้าง
frappe.set_user("ft.manager@example.com")
from factory_training.maintenance_management.services import maintenance_service as service
mine = service.create_maintenance_request(machine="CMP-002", problem_description="มีเสียงลมรั่วที่ข้อต่อท่อ")
apply_workflow(mine, "Approve")
```

คาดหวัง: `ValidationError: Self approval is not allowed`

```python
# (ค) ตั้ง status เป็น Approved ตรง ๆ โดยไม่ submit
doc = frappe.get_doc("Maintenance Request", "MR-2026-00007")
doc.status = "Approved"
doc.save()
```

คาดหวัง: `InvalidStatusTransitionError: Status Approved requires document status 1. Use the workflow actions to change status.`

```python
# (ง) submit คำขอที่ยัง Open (ยังไม่มีการตัดสินใจ)
doc.reload()
doc.submit()
```

คาดหวัง: `InvalidStatusTransitionError` (status Open ต้องเป็น docstatus 0)

ปิดท้าย: `frappe.db.rollback()` เพื่อทิ้งทุกการเปลี่ยนแปลงในการทดลอง

### Step 7 — รัน test ของ Workflow

```bash
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_workflow
```

คาดหวัง: `Ran 21 tests ... OK` เปิดไฟล์แล้วหา test ที่ตรงกับ Step 6 แต่ละข้อ

---

## 5. แบบฝึกหัด (Practical Exercises)

### แบบฝึกสั้นในบทเรียน

1. **ตาราง mapping** — เขียนตาราง status ↔ docstatus ↔ hook ที่ทำงาน ↔ ใครกดได้ ของทั้งสอง Workflow โดยไม่ดูเอกสารนี้ แล้วตรวจกับ fixture
2. **ทดลอง allow_edit** — Login เป็น `ft.operator1@example.com` เปิดคำขอที่ Open ของตัวเอง ใน Desk แก้ไม่ได้ (allow_edit = Manager) แต่ลองใน console:
   ```python
   frappe.set_user("ft.operator1@example.com")
   d = frappe.get_doc("Maintenance Request", "<ชื่อคำขอ Open ของ operator1>")
   d.priority = "Low"; d.save(); d.priority
   ```
   บันทึกผลและอธิบายว่าทำไมบันทึกได้ (gotcha: allow_edit บังคับแค่ UI) แล้วเสนอว่าถ้าธุรกิจต้องการห้ามจริง ควรเขียนกฎไว้ที่ไหน (แล้ว `frappe.db.rollback()`)
3. **Fixtures** — แก้ข้อความ Message ของ state Open ใน Desk แล้วรัน `bench --site factory-training.localhost migrate` เปิดดูอีกครั้ง ข้อความกลับเป็นค่าเดิมเพราะอะไร?

### แบบฝึกหัดหลัก

| ID | ระดับ | หัวข้อ | ไฟล์ |
|---|---|---|---|
| EX11 | Intermediate | เพิ่ม transition "Request More Info" (Open → Draft) ทั้งใน Workflow fixture และ `ALLOWED_TRANSITIONS` พร้อมบังคับ Review Comment | [ex11-request-more-info-workflow.md](practice/ex11-request-more-info-workflow.md) |

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- Step 2–5: คุณทำวงจรเต็มของคำขอและใบสั่งงานได้ด้วยตัวเอง ทั้ง Cancel และ Amend
- Step 3: เห็นด้วยตาว่า Approved/Rejected เป็น docstatus 1 ส่วน Draft/Open เป็น 0
- Step 4.8: Machine ถูกอัปเดตอัตโนมัติจาก `on_submit` ของ Work Order
- Step 6: ได้ error 4 แบบตามที่ระบุ และอธิบายได้ว่าแต่ละ error มาจาก Workflow หรือจาก Controller
- Step 7: `Ran 21 tests ... OK`

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ผลที่เกิด | วิธีที่ถูก |
|---|---|---|
| ใช้ `status` แทน `docstatus` (หรือกลับกัน) ในเงื่อนไขโค้ด | เช่น นับ "งานที่เสร็จ" จาก `docstatus = 1` แต่ลืมว่า Cancelled = 2 หรือกลับกัน | เลือกให้ถูกตามความหมาย; ระบบนี้รับประกันความสอดคล้องด้วย `STATUS_DOCSTATUS` |
| เชื่อว่า "Only Allow Edit For" ป้องกันการแก้ไขบน server | REST API / console แก้ได้ | ใช้ permlevel และกฎใน controller |
| เพิ่ม transition ใน Workflow แต่ลืม `ALLOWED_TRANSITIONS` | ปุ่มใหม่กดแล้ว error "cannot change from ... to ..." | แก้สองที่คู่กัน + เพิ่ม test |
| ใส่ transition จาก docstatus 0 ไป 2 | Workflow บันทึกไม่ได้: "Cannot cancel before submitting" | Cancel ได้เฉพาะเอกสารที่ submit แล้ว; ใบ Draft/Open ให้ลบ |
| ใส่กฎตอน cancel ไว้ใน `validate()` | ไม่ทำงาน เพราะ cancel ไม่เรียก `validate()` | ใช้ `before_cancel()` |
| แก้ Workflow ใน Desk แล้วไม่ export fixtures | การแก้หายหลัง `migrate` | `bench export-fixtures --app factory_training` แล้ว commit ไฟล์ |
| ไม่รีเซ็ต status ใน `before_insert` | เอกสาร Amend ติดสถานะเดิม หรือ API สร้างเอกสาร "Approved" ได้ | บังคับ Draft ใน `before_insert` |
| เรียก `apply_workflow("MR-...", ...)` ด้วยชื่อ | `JSONDecodeError` | ส่ง Document |
| ทดสอบทุกอย่างเป็น Administrator | ไม่เห็นปัญหา role/self-approval เพราะ Administrator ผ่านเกือบทุกอย่าง | ทดสอบในนามผู้ใช้จริง (`self.set_user`) |

---

## 8. คำถามทบทวน (Knowledge Check)

1. ทำไมระบบนี้ไม่ใช้ `docstatus` อย่างเดียวเป็นสถานะของใบสั่งงาน? ยกตัวอย่างสถานะทางธุรกิจที่ docstatus แยกไม่ได้
2. สถานะ Rejected ของ Maintenance Request ตั้ง docstatus เป็น 1 ข้อดีของการให้คำขอที่ถูกปฏิเสธ "ล็อก" คืออะไร?
3. "Only Allow Edit For" บังคับบน server หรือไม่? ถ้าไม่ เราป้องกัน field สำคัญของใบสั่งงานจากช่างได้อย่างไร?
4. อธิบายการโจมตี "save status = Completed โดยไม่ submit" ว่าทำไม `validate_workflow()` ของ Frappe ไม่จับ และโค้ดบรรทัดไหนของเราจับ
5. เมื่อ Workflow มี transition ที่เปลี่ยน docstatus 0 → 1 Frappe เรียก method อะไรของเอกสาร และ controller hooks ทำงานตามลำดับใด?
6. ทำไมกฎ "ต้องมี Cancellation Reason" จึงอยู่ใน `before_cancel()` ไม่ใช่ `validate()`? และทำไม field นี้ต้องเป็น `allow_on_submit`?
7. Amend ต่างจาก "แก้เอกสารเดิม" อย่างไร? ทำไม `before_insert()` ต้องบังคับ status เป็น Draft?
8. Allow Self Approval = 0 เปรียบเทียบผู้กดกับ field ไหนของเอกสาร? controller ของเราตรวจเพิ่มอีกชั้นด้วย field ไหน และทำไม?
9. Workflow fixtures ถูกจัดการอย่างไรตอน `bench migrate`? ถ้าทีมแก้ Workflow บน production ผ่าน Desk จะเกิดอะไรขึ้นในการ deploy ครั้งถัดไป?
10. ถ้าต้องเพิ่มสถานะ "On Hold" (พักงานรออะไหล่) ให้ใบสั่งงาน ต้องแก้ไฟล์อะไรบ้าง? ระบุ docstatus ที่เหมาะสมและเหตุผล

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] ทำ Step 2–6 ครบในนามผู้ใช้ที่ถูกต้อง และแสดงผล SQL ของ Step 3 ให้ผู้สอนดู
- [ ] วาด state diagram ของทั้งสอง Workflow พร้อม docstatus และ role ได้จากความจำ
- [ ] อธิบายความต่างของ "Workflow บังคับใคร" กับ "Controller บังคับอะไร" ได้ด้วยตัวอย่างการโจมตีหนึ่งแบบ
- [ ] ทำ EX11 ผ่าน exercise test และ baseline suite ยัง `OK`
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 8 จาก 10 ข้อ
