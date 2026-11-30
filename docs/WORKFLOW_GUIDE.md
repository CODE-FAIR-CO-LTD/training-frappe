# Workflow Guide — Workflow และ Document Lifecycle

เอกสารนี้อธิบายว่า Maintenance Request และ Maintenance Work Order เปลี่ยนสถานะอย่างไร ใครเปลี่ยนได้
Frappe Workflow ทำงานอย่างไรเบื้องหลัง และ controller ของเราเพิ่มกฎอะไรบ้าง

ไฟล์ที่เกี่ยวข้อง

| ไฟล์ | หน้าที่ |
|---|---|
| [`../factory_training/fixtures/workflow.json`](../factory_training/fixtures/workflow.json) | นิยาม Workflow ทั้ง 2 ตัว (states, transitions, roles) |
| [`../factory_training/fixtures/workflow_state.json`](../factory_training/fixtures/workflow_state.json), [`workflow_action_master.json`](../factory_training/fixtures/workflow_action_master.json) | ชื่อ state และ action ที่ workflow อ้างถึง |
| [`../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py`](../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py) | `ALLOWED_TRANSITIONS`, `STATUS_DOCSTATUS`, `before_submit`, `before_cancel` ของ request |
| [`../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py`](../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) | กฎเดียวกันของ work order + ผลต่อ Machine |
| [`../factory_training/maintenance_management/services/maintenance_service.py`](../factory_training/maintenance_management/services/maintenance_service.py) | business action ที่เรียก `apply_workflow()` |
| `frappe/model/workflow.py` (ใน bench) | engine ของ Frappe Workflow |
| [`../factory_training/maintenance_management/tests/test_workflow.py`](../factory_training/maintenance_management/tests/test_workflow.py) | test ของทุก transition |

---

## 1. สองแนวคิดที่ห้ามสับสน: `status` vs `docstatus`

| | `docstatus` | `status` |
|---|---|---|
| คืออะไร | column มาตรฐานของ **ทุก** DocType ใน Frappe | field ที่ **เรา** สร้าง (Select) |
| ค่า | `0` Draft (แก้ได้) · `1` Submitted (ล็อก) · `2` Cancelled | ภาษาธุรกิจ: Draft, Open, Approved, In Progress, Completed ... |
| ตอบคำถาม | “เอกสารนี้ **แก้ไขได้** ไหม ถูกยืนยันแล้วหรือยัง?” | “งานนี้ **อยู่ขั้นไหน** ของกระบวนการ?” |
| ใครเปลี่ยน | `submit()` / `cancel()` | Workflow action (`workflow_state_field = "status"`) |

**ทำไมต้องมี 2 แนวคิด?**
`docstatus` มีแค่ 3 ค่า เพียงพอสำหรับ “ล็อกเอกสารเพื่อ audit” แต่ไม่พอสำหรับกระบวนการจริง — work order ต้องผ่าน Draft → Open → In Progress ซึ่ง **ทั้งหมดยังแก้ไขได้** (docstatus 0) แต่ความหมายทางธุรกิจต่างกันมาก (ใครรับผิดชอบ, ใครแก้อะไรได้, machine อยู่ในสถานะไหน)
กลับกัน ถ้าเราใช้แค่ `status` โดยไม่ submit ก็จะไม่มีอะไรกันคนแก้ต้นทุนของงานที่ปิดไปแล้ว — Frappe ล็อกเอกสารให้เฉพาะเมื่อ docstatus = 1

สรุป: **status บอกขั้นตอน, docstatus บอกการล็อก** และระบบนี้กำหนดความสัมพันธ์ของทั้งสองไว้ตายตัว (หัวข้อ 2–3)

---

## 2. Maintenance Request Workflow

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Draft: create (Maintenance User / Manager)
    Draft --> Open: Send for Review<br/>(Maintenance User, Manager)
    Open --> Approved: Approve<br/>(Manager, ไม่ใช่ผู้สร้างเอง)
    Open --> Rejected: Reject<br/>(Manager, ไม่ใช่ผู้สร้างเอง, ต้องมี comment)
    Approved --> Cancelled: Cancel<br/>(Manager, ต้องไม่มี work order ที่ active)
    Rejected --> [*]
    Cancelled --> [*]
    note right of Approved
        docstatus = 1 (locked)
        Manager สร้าง Work Order ได้
    end note
```

### States

| State (`status`) | `docstatus` | Only Allow Edit For (`allow_edit`) | ความหมาย |
|---|---|---|---|
| Draft | 0 | Maintenance User, Maintenance Manager | ผู้แจ้งกำลังเขียน |
| Open | 0 | Maintenance Manager | รอหัวหน้าพิจารณา |
| Approved | **1** | Maintenance Manager | อนุมัติแล้ว — ล็อกคำตัดสิน |
| Rejected | **1** | Maintenance Manager | ไม่อนุมัติ — ล็อกคำตัดสิน |
| Cancelled | **2** | Maintenance Manager | ถอนคำอนุมัติ |

### Transitions

| Action | From → To | Allowed role | Allow Self Approval | กฎเพิ่มใน controller |
|---|---|---|---|---|
| Send for Review | Draft → Open | Maintenance User | ✔ | — |
| Send for Review | Draft → Open | Maintenance Manager | ✔ | — |
| Approve | Open → Approved | Maintenance Manager | **✘** | `before_submit`: ตั้ง `reviewed_by`, `reviewed_date`; ห้าม review request ที่ตัวเองเป็น `requested_by` |
| Reject | Open → Rejected | Maintenance Manager | **✘** | `before_submit`: ต้องมี `review_comment` + กฎเดียวกับ Approve |
| Cancel | Approved → Cancelled | Maintenance Manager | ✔ | `before_cancel`: ต้องไม่มี work order ที่ `docstatus < 2` |

“Allow Self Approval = ✘” ทำให้ Manager ที่ **สร้าง** request เอง approve ไม่ได้ ต้องให้ Manager คนอื่น (segregation of duties) — ทดสอบใน `test_manager_cannot_approve_own_request`

---

## 3. Maintenance Work Order Workflow

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Draft: create (Manager)
    Draft --> Open: Release<br/>(Manager, ต้องมี technician)
    Open --> InProgress: Start<br/>(Technician ที่ได้รับมอบหมาย, Manager)
    InProgress --> Completed: Complete<br/>(Technician, Manager)
    Completed --> Cancelled: Cancel<br/>(Manager, ต้องมี Cancellation Reason)
    Cancelled --> [*]
    state "In Progress" as InProgress
    note right of InProgress
        Machine = Under Maintenance
    end note
    note right of Completed
        docstatus = 1 (locked)
        Machine.last/next_maintenance_date ถูกอัปเดต
    end note
```

### States

| State | `docstatus` | Only Allow Edit For | ใครทำงานกับเอกสาร |
|---|---|---|---|
| Draft | 0 | Maintenance Manager | Manager วางแผน |
| Open | 0 | Maintenance Manager, Maintenance Technician | ปล่อยให้ช่างแล้ว รอเริ่มงาน |
| In Progress | 0 | Maintenance Technician, Maintenance Manager | ช่างบันทึก findings / solution / ชั่วโมง / อะไหล่ |
| Completed | **1** | Maintenance Manager | ปิดงาน — ต้นทุนเป็นค่าสุดท้าย |
| Cancelled | **2** | Maintenance Manager | ยกเลิกงานที่ปิดไปแล้ว (บันทึกผิด) |

(state ที่มีหลาย role ใน allow_edit = มีหลายแถวในตาราง `states` ของ workflow ชื่อ state เดียวกันแต่ `allow_edit` ต่างกัน)

### Transitions

| Action | From → To | Allowed role | กฎเพิ่มใน controller |
|---|---|---|---|
| Release | Draft → Open | Maintenance Manager | `validate_assigned_technician`: ต้องมีช่างที่ enabled และมี role Technician |
| Start | Open → In Progress | Maintenance Technician | ตั้ง `actual_start_date` = ตอนนี้ (ถ้าว่าง); `on_update` → Machine = Under Maintenance |
| Start | Open → In Progress | Maintenance Manager | (เหมือนกัน) |
| Complete | In Progress → Completed | Maintenance Technician | `before_submit` → `validate_completion_requirements()`; `on_submit` → `Machine.record_completed_maintenance()` |
| Complete | In Progress → Completed | Maintenance Manager | (เหมือนกัน) |
| Cancel | Completed → Cancelled | Maintenance Manager | `before_cancel`: ต้องมี `cancellation_reason`; `on_cancel` → `Machine.recalculate_maintenance_dates()` |

Workflow ของ Work Order เปิด `enable_action_confirmation = 1` — Desk ถามยืนยันก่อนทำ action (กันการกดผิด)

> การ “ยกเลิก” งานที่ยังไม่เริ่ม (Draft/Open) ไม่ต้องใช้ Cancel: docstatus 0 → 2 โดยไม่ submit **เป็นไปไม่ได้** ใน Frappe (Workflow ตรวจและ throw “Cannot cancel before submitting”) ให้ Manager **ลบ** (delete) work order ที่ยังเป็น Draft/Open แทน

---

## 4. Frappe Workflow ทำงานอย่างไร (เบื้องหลัง)

Workflow คือ **ข้อมูล** (DocType `Workflow`) ไม่ใช่โค้ด — admin แก้ได้ใน Desk (`/app/workflow`) และมีได้ workflow ที่ active เพียง 1 ตัวต่อ DocType เมื่อ active แล้ว Frappe จะ:

1. ซ่อนปุ่ม Submit/Cancel มาตรฐานในฟอร์ม แล้วแสดงปุ่ม **Actions** ตาม transition ที่ user มีสิทธิ์
2. ตรวจทุกครั้งที่ save ว่าการเปลี่ยน `status` เป็น transition ที่อนุญาตสำหรับ role ของ user หรือไม่

ฟังก์ชันหลักใน `frappe/model/workflow.py` (Frappe 16.61):

| ฟังก์ชัน (บรรทัด) | ทำอะไร |
|---|---|
| `get_workflow_name(doctype)` (35) | หา workflow ที่ `is_active` ของ DocType (cache ไว้) |
| `get_transitions(doc)` (45) | ตรวจ `doc.check_permission("read")` แล้วคืน transition จาก state ปัจจุบันที่ `allowed` อยู่ใน role ของ user และ `condition` เป็นจริง |
| `apply_workflow(doc, action)` (120) | whitelisted; เรียก `run_workflow_transition()` แล้วคืนสำเนาที่ตัด field ที่ user อ่านไม่ได้ |
| `run_workflow_transition(doc, action)` (125) | `doc.load_from_db()` → หา transition ของ action → `has_approval_access()` → ตั้ง `status` = next state → **save / submit / cancel ตาม docstatus ของ next state** → เพิ่ม Comment “Workflow” |
| `validate_workflow(doc)` (252) | เรียกจาก `Document._validate()` ทุกครั้งที่ save: ถ้า state เปลี่ยน ต้องมี transition ที่ user มีสิทธิ์ ไม่งั้น `WorkflowPermissionError` |
| `has_approval_access(user, doc, transition)` (307) | `user == "Administrator" or transition.allow_self_approval or user != doc.owner` |
| `set_workflow_state_on_action()` (446) | เมื่อ submit/cancel โดยตรง (ไม่ผ่าน action) ตั้ง state เป็น state แรกที่มี docstatus ตรงกัน |

ตาราง docstatus ใน `run_workflow_transition`:

| docstatus ปัจจุบัน → ของ next state | Frappe เรียก |
|---|---|
| 0 → 0 | `doc.save()` |
| 0 → 1 | `doc.submit()` |
| 1 → 1 | `doc.save()` (update after submit) |
| 1 → 2 | `doc.cancel()` |
| อื่น ๆ | throw “Illegal Document Status” |

```mermaid
sequenceDiagram
    participant U as Manager (API / Desk)
    participant S as maintenance_service.approve_maintenance_request
    participant W as frappe.model.workflow
    participant D as MaintenanceRequest (controller)
    participant DB as Database
    U->>S: approve_request(request, review_comment)
    S->>S: check_permission("submit"), status == Open?
    S->>D: doc.review_comment = ...; doc.save()
    S->>W: apply_workflow(doc, "Approve")
    W->>DB: load_from_db()
    W->>W: get_transitions() / has_approval_access()
    W->>D: status = "Approved"; doc.submit()
    D->>D: validate() → validate_status_change()
    D->>D: before_submit() → reviewed_by, reviewed_date
    W->>W: _validate() → validate_workflow()
    D->>DB: UPDATE docstatus = 1
    D->>D: on_submit() → enqueue notification (after commit)
    W->>DB: Comment "Approved"
    W-->>S: document
    S-->>U: {"status": "Approved", "docstatus": 1, "changed": true}
```

### Gotcha 10: `apply_workflow()` โหลดเอกสารใหม่จาก DB

`run_workflow_transition()` เรียก `doc.load_from_db()` ก่อนทำงาน — **ค่าที่แก้ใน memory แต่ยังไม่ save จะหายไป**
และรับ Document หรือ dict เท่านั้น (ส่ง string ชื่อเอกสารจะได้ `orjson.JSONDecodeError` เพราะมันพยายาม `parse_json`)

```python
# ❌ ผิด: review_comment หาย
doc.review_comment = "OK"
apply_workflow(doc, "Approve")

# ❌ ผิด: ส่งชื่อ
apply_workflow("MR-2026-00001", "Approve")

# ✔ ถูก (services/maintenance_service.py → _save_field_if_given)
doc.review_comment = "OK"
doc.save()
apply_workflow(doc, "Approve")
# หรือใน test:
apply_workflow(frappe.get_doc("Maintenance Request", name), "Approve")
```

---

## 5. สิ่งที่ controller ของเราเพิ่ม (และทำไม Workflow อย่างเดียวไม่พอ)

### Gotcha 3: “Only Allow Edit For” ไม่ถูกบังคับที่ server

`allow_edit` ของแต่ละ state ทำให้ฟอร์มใน **Desk** เป็น read-only สำหรับ role อื่น — แต่ใน Frappe 16 server ไม่ตรวจค่านี้เลย (`validate_workflow()` ตรวจแค่ transition) ผู้ใช้ที่มีสิทธิ์ `write` ยังแก้ field ผ่าน REST API ได้
การป้องกัน field จริงที่ server คือ **permlevel** (ดู [PERMISSION_GUIDE.md](PERMISSION_GUIDE.md) หัวข้อ 6) และกฎใน controller

### Gotcha 4: Workflow บอกว่า “ใคร” — controller บอกว่า “อะไรเป็นไปได้”

Workflow เป็น configuration ที่ admin แก้ได้ใน UI และมีช่องให้ข้ามได้ เช่น:

- save `{"status": "Completed"}` เฉย ๆ (docstatus 0): transition In Progress → Completed มีอยู่จริงสำหรับ technician → `validate_workflow` ผ่าน! แต่เอกสารจะ Completed โดย **ไม่ถูก submit/ล็อก**
- เรียก `submit()` ตรง ๆ ตอนที่ status ยังเป็น `Open`: ไม่มีการเปลี่ยน status → `validate_workflow` ไม่ตรวจ transition แล้ว `set_workflow_state_on_action` ตั้ง status เป็น Completed ให้ → **ข้ามขั้น In Progress**
- `frappe.client.cancel` บนเอกสารที่ submit แล้ว: `_validate()` ไม่รันตอน cancel → status ค้างเป็น `Approved/Completed` ทั้งที่ docstatus = 2

controller จึงมีตารางของตัวเอง:

```python
# maintenance_work_order.py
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

`validate_status_change()` (รันใน `validate()` ก่อน `validate_workflow` ของ Frappe):

1. ถ้า status เปลี่ยน ต้องอยู่ใน `ALLOWED_TRANSITIONS[old_status]` (old status อ่านจาก `get_doc_before_save()` = ค่าใน DB)
2. `self.docstatus` ต้องเท่ากับ `STATUS_DOCSTATUS[self.status]` — ระหว่าง `submit()` Frappe ตั้ง `docstatus = 1` ไว้แล้วก่อนเรียก `validate()` จึงเทียบกับ docstatus ที่ “กำลังจะเขียน”
3. ไม่ผ่าน → `InvalidStatusTransitionError` (HTTP 409)

และ `before_cancel()` ตั้ง `self.status = "Cancelled"` เสมอ เพื่อให้ status ตรงกับ docstatus แม้ cancel ผ่านช่องทางอื่น

| ช่องโหว่ | test ที่พิสูจน์ว่าถูกกัน |
|---|---|
| save status Completed โดยไม่ submit | `test_saving_completed_status_without_submit_is_rejected` |
| submit ตอน Open (ข้าม In Progress) | `test_direct_submit_cannot_skip_in_progress` |
| Draft → In Progress | `test_status_cannot_jump_from_draft_to_in_progress` |
| Approved โดยไม่ submit / submit โดยไม่มีคำตัดสิน | `test_status_cannot_be_set_to_approved_without_submitting`, `test_open_request_cannot_be_submitted_without_a_decision` |
| action ที่ไม่มีใน state ปัจจุบัน | `test_workflow_rejects_actions_that_are_not_allowed_in_the_current_state` (`WorkflowTransitionError`) |

> “ซ้ำซ้อนกับ workflow ไหม?” — ไม่ทั้งหมด: workflow = **ใคร** กดปุ่มไหนได้ + ปุ่มใน UI, controller = **กฎที่ระบบพึ่งพา** (เช่น “Completed ต้องล็อก”) ถ้า admin แก้ workflow ผิด กฎธุรกิจก็ยังอยู่
> ข้อควรระวัง: ถ้าเพิ่ม transition ใน workflow ต้องเพิ่มใน `ALLOWED_TRANSITIONS` ด้วย (หัวข้อ 9)

### Lifecycle hooks ที่ใช้ในแต่ละ transition

```mermaid
flowchart LR
    subgraph save["save() — Draft/Open/In Progress"]
      v1[validate] --> bs[before_save] --> u1[(UPDATE)] --> ou[on_update]
    end
    subgraph submit["submit() — Approve/Reject/Complete"]
      v2[validate] --> bsub[before_submit] --> u2[(UPDATE docstatus=1)] --> ou2[on_update] --> os[on_submit]
    end
    subgraph cancel["cancel() — Cancel"]
      bc[before_cancel] --> u3[(UPDATE docstatus=2)] --> oc[on_cancel]
    end
```

| Hook | Maintenance Request | Maintenance Work Order |
|---|---|---|
| `before_insert` | status = Draft, ตั้ง `requested_by` | status = Draft, `labor_rate` จาก Settings |
| `validate` | machine ใช้งานได้, วันที่, คำอธิบาย ≥ 10 ตัว, `validate_status_change`, กัน request ซ้ำ | request ต้อง Approved, machine ตรงกัน, กัน work order ซ้ำ, `validate_status_change`, ช่าง, วันที่, อะไหล่, คำนวณต้นทุน |
| `before_save` | `request_number = name` | `work_order_number = name` |
| `on_update` | — | In Progress → Machine Under Maintenance; Open → แจ้งช่าง (enqueue after commit) |
| `before_submit` | ต้อง Approved/Rejected, Rejected ต้องมี comment, ห้าม self-review, ตั้ง reviewed_by/date | `validate_completion_requirements()` (ช่าง, findings, solution, labor_hours > 0, actual start/end) |
| `on_submit` | แจ้งผู้แจ้ง (enqueue after commit) | `Machine.record_completed_maintenance()` |
| `before_cancel` | ต้องไม่มี work order ที่ active, status = Cancelled | ต้องมี `cancellation_reason`, status = Cancelled |
| `on_cancel` | — | `Machine.recalculate_maintenance_dates()` |

---

## 6. กฎการ Cancel

### Maintenance Request

- ทำได้เฉพาะ **Approved → Cancelled** (Rejected ยกเลิกไม่ได้ — ไม่มี transition)
- เฉพาะ Maintenance Manager (มีสิทธิ์ `cancel`)
- ต้อง **ไม่มี** work order ของ request นี้ที่ `docstatus < 2` (`validate_no_active_work_order()`) — ให้ cancel/ลบ work order ก่อน
  (`test_approved_request_with_active_work_order_cannot_be_cancelled`, `test_approved_request_without_work_order_can_be_cancelled`)

### Maintenance Work Order

- ทำได้เฉพาะ **Completed → Cancelled** โดย Maintenance Manager
- ต้องกรอก **Cancellation Reason** ก่อน: field นี้ `allow_on_submit = 1` (แก้ได้หลัง submit) และ permlevel 1 (เฉพาะ Manager)
  ขั้นตอนใน Desk: เปิด work order ที่ Completed → กรอก Cancellation Reason → **Update** → Actions → **Cancel**
- `on_cancel` คำนวณวันที่บำรุงรักษาของเครื่องใหม่จาก work order ที่ Completed ที่เหลืออยู่ — งานที่ถูกยกเลิกจะไม่นับเป็น “การบำรุงรักษาครั้งล่าสุด” อีก
  (`test_cancel_requires_a_reason_and_restores_machine_dates`)
- ช่าง cancel ไม่ได้ (`test_technician_cannot_cancel`)

---

## 7. Amend (แก้ไขเอกสารที่ cancel แล้ว)

เอกสารที่ submit แล้วแก้ไม่ได้ ถ้าบันทึกผิดต้อง **Cancel → Amend**:

1. Manager cancel เอกสาร (docstatus 2)
2. Desk แสดงปุ่ม **Amend** (ต้องมีสิทธิ์ `amend`) → สร้างเอกสารใหม่ที่ `amended_from` = ฉบับเดิม ชื่อเป็น `MWO-2026-00001-1`
3. Desk คัดลอกเฉพาะ field ที่ไม่ใช่ `no_copy` และตั้ง docstatus = 0
4. `before_insert()` ของเราบังคับ `status = "Draft"` เสมอ (ไม่งั้น status “Cancelled” ที่คัดลอกมาจะทำให้ `validate_workflow` throw)

field ที่ตั้ง `no_copy` (จึงไม่ถูกคัดลอกไปฉบับแก้ไข): `status`, `work_order_number`, `actual_start_date`, `actual_end_date`, `findings`, `solution`, `labor_hours`, ยอดรวมต้นทุน, `cancellation_reason`

> ใน test: `frappe.copy_doc()` ภายใต้ `frappe.in_test` **คง docstatus และ no_copy fields ไว้** (gotcha 12) ต้องเลียนแบบ Desk เอง:
> ```python
> amended = frappe.copy_doc(original, ignore_no_copy=False)
> amended.docstatus = 0
> amended.amended_from = original.name
> amended.insert()
> ```
> (`test_amended_work_order_starts_as_draft`)

---

## 8. Workflow เป็น Fixture

Workflow, Workflow State และ Workflow Action Master ของเราอยู่ใน `factory_training/fixtures/*.json` และประกาศใน `hooks.py` → `fixtures`

- `bench --site <site> migrate` (และ `install-app`) **import fixture ใหม่ทุกครั้ง** (ลบแล้ว insert) → การแก้ workflow ใน Desk บน site จะ **ถูกเขียนทับ** ตอน migrate ครั้งถัดไป (gotcha 18)
- ถ้าต้องการเปลี่ยน workflow จริง: แก้ใน Desk บน dev site (developer mode) → `bench --site factory-training.localhost export-fixtures --app factory_training` → ตรวจ diff ของ `fixtures/workflow.json` → commit
- ไฟล์ fixture ถูก import ตามลำดับชื่อไฟล์ (`workflow.json` ก่อน `workflow_state.json`) — ใช้ได้เพราะ import ข้าม link validation

ทำไมไม่สร้าง workflow ด้วย Python ใน `after_install`? fixture อ่านง่าย diff ได้ และเป็นวิธีมาตรฐานที่ Frappe ใช้ส่ง configuration ไปพร้อม app

---

## 9. วิธีเพิ่ม transition อย่างปลอดภัย (ตัวอย่าง: Open → Draft “Request More Info”)

1. **Workflow Action Master** — เพิ่ม action ใหม่ใน `fixtures/workflow_action_master.json` (และใน filter ของ `hooks.py → fixtures`)
2. **Workflow** — เพิ่มแถวใน `transitions` ของ `Maintenance Request Workflow` ใน `fixtures/workflow.json` (state, action, next_state, allowed, allow_self_approval) แล้วเปลี่ยน `modified` ของ record
3. **Controller** — เพิ่ม `RequestStatus.DRAFT` ใน `ALLOWED_TRANSITIONS[RequestStatus.OPEN]` และกฎเพิ่ม (เช่น ต้องมี review_comment) ใน `validate()`
4. **Constants** — เพิ่มชื่อ action ใน `constants.py` (`RequestAction`)
5. **Service/API** (ถ้าต้องการเรียกจาก frontend) — service ใหม่ที่ save comment แล้ว `apply_workflow(doc, action)`
6. **Test** — happy path, role ที่ไม่มีสิทธิ์, state ที่ไม่ถูกต้อง, กฎเพิ่ม
7. `bench --site <site> migrate` แล้วรัน test ทั้งชุด

นี่คือแบบฝึกหัด [EX11](exercises/practice/ex11-request-more-info-workflow.md)

ถ้าลืมขั้นที่ 3: ปุ่มจะขึ้นใน Desk แต่กดแล้วได้ `InvalidStatusTransitionError` — ดีกว่าแบบกลับกัน (เพิ่มใน controller แต่ลืม workflow) ซึ่งทำให้ไม่มีใครกดได้เลย

---

## 10. ใช้ Workflow จากโค้ด (สรุป)

```python
from frappe.model.workflow import apply_workflow, get_transitions

doc = frappe.get_doc("Maintenance Work Order", "MWO-2026-00004")
get_transitions(doc)                 # action ที่ user ปัจจุบันทำได้ใน state นี้
doc = apply_workflow(doc, "Start")  # เปลี่ยน state (+ save/submit/cancel ตามต้องการ)
```

ใน Desk: `frappe.xcall("frappe.model.workflow.apply_workflow", {doc, action})` คือสิ่งที่ปุ่ม Actions ทำ
ใน REST: `POST /api/method/frappe.model.workflow.apply_workflow` body `{"doc": {...เอกสารทั้งก้อน...}, "action": "Start"}` — แต่ในระบบนี้แนะนำให้ใช้ custom API (`start_maintenance` ฯลฯ) ซึ่งมี idempotency และ response ที่คงที่ (ดู [API_DOCUMENTATION.md](API_DOCUMENTATION.md))
