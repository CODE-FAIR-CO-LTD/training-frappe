# EX20 — Preventive Maintenance Plan (ครบวงจร)

| | |
| --- | --- |
| ระดับ | ★★★ Advanced |
| บทเรียน | [Lesson 12 — Final Capstone Project](../lesson_12.md) (ใช้ความรู้ Lesson 02–11 ทั้งหมด) |
| เวลาโดยประมาณ | 1–2 วัน |
| Branch ที่แนะนำ | `feature/ex20-preventive-maintenance-plan` |
| Exercise test | `factory_training.exercises.tests.test_ex20_preventive_plan` |

## โจทย์ (Problem statement)

ตอนนี้ระบบรองรับการซ่อมแบบ **Corrective** (เครื่องเสียแล้วแจ้งซ่อม) ได้ดี แต่การบำรุงรักษาเชิงป้องกัน
(Preventive Maintenance — PM) เช่น "เปลี่ยนไส้กรองคอมเพรสเซอร์ทุก 30 วัน" ยังต้องให้ผู้จัดการจำเองแล้วสร้าง Work Order ด้วยมือ

ให้สร้าง feature **Preventive Maintenance Plan**: ผู้จัดการตั้งแผน PM ให้เครื่องจักร
แล้วระบบ **สร้าง Preventive Work Order ให้อัตโนมัติทุกวัน** เมื่อใกล้ถึงกำหนด พร้อม assign ช่าง (ถ้าตั้งไว้)
และมี API ให้ผู้จัดการกด "สร้างใบงานตอนนี้" ได้

นี่คือแบบฝึกหัดที่ใช้ทุกชั้นของสถาปัตยกรรม: DocType → controller → service → job/hook → API → permission → tests

## Requirements

### 1. DocType `Preventive Maintenance Plan`

- โมดูล Maintenance Management, ไม่ submittable, ตั้งชื่ออัตโนมัติ (เช่น `format:PMP-{#####}`)
- ฟิลด์ (ใช้ fieldname ตามนี้):

  | fieldname | fieldtype | หมายเหตุ |
  | --- | --- | --- |
  | `machine` | Link → Machine | reqd |
  | `machine_name` | Data | fetch_from `machine.machine_name`, read only |
  | `task_description` | Text | reqd — จะถูกคัดลอกไปเป็น `work_description` ของใบงาน |
  | `interval_days` | Int | reqd, ต้อง ≥ 1 |
  | `lead_days` | Int | default 7, ≥ 0 — สร้างใบงานล่วงหน้ากี่วัน |
  | `next_due_date` | Date | reqd — วันครบกำหนดรอบถัดไป |
  | `default_technician` | Link → User | ไม่บังคับ — ถ้ามี ใบงานจะถูก assign + release |
  | `is_active` | Check | default 1 |
  | `last_work_order` | Link → Maintenance Work Order | read only — ใบงานล่าสุดที่แผนนี้สร้าง |

- Permissions: System Manager / Maintenance Manager = เต็ม; Maintenance Technician = read; Maintenance Auditor = read + report
- Controller validation:
  - `interval_days < 1` → `frappe.ValidationError`
  - เครื่องจักร Inactive/Retired (เมื่อแผน active) → `MachineNotServiceableError`
  - `default_technician` ที่ไม่ใช่ user enabled ที่มี role Maintenance Technician → `InvalidTechnicianError`
    (ใช้ exception เดิมใน [`exceptions.py`](../../../factory_training/maintenance_management/exceptions.py))

### 2. Service `factory_training/maintenance_management/services/preventive_maintenance_service.py`

- `create_due_work_orders(as_of: str | None = None) -> dict`
  - `as_of` ไม่ส่ง = วันนี้
  - แผนที่ "ถึงกำหนดสร้าง": `is_active = 1` และ `next_due_date - lead_days <= as_of`
  - ข้ามแผนที่ `last_work_order` ยัง **active** อยู่ (docstatus 0 และ status Draft/Open/In Progress) — ป้องกันใบซ้ำ
  - สำหรับแต่ละแผน: สร้าง Work Order `maintenance_type = Preventive`, `machine`,
    `planned_start_date = planned_end_date = next_due_date`, `work_description = task_description`
    → ถ้ามี `default_technician` ให้ assign + release ผ่าน `maintenance_service.assign_technician()`
    → อัปเดตแผน: `last_work_order` = ใบใหม่, `next_due_date += interval_days`
  - **savepoint ต่อแผน**: แผนไหนล้มเหลว rollback เฉพาะแผนนั้น (รวมถึงไม่เลื่อน `next_due_date`) + `frappe.log_error()`
  - คืน `{"created": [ชื่อใบงาน...], "failed": [ชื่อแผน...]}`
- `generate_work_order(plan_name: str) -> tuple[Document, bool]`
  - ผู้เรียกต้องมีสิทธิ์ **create** Maintenance Work Order (ไม่งั้น `PermissionError`) และ read แผน
  - ถ้า `last_work_order` ยัง active → คืนใบเดิม, `False` (idempotent)
  - ไม่งั้นสร้างใบงานแบบเดียวกับข้างบน (ไม่สนว่าถึงกำหนดหรือยัง) คืน `(ใบใหม่, True)`

### 3. Scheduler `factory_training/maintenance_management/jobs/preventive_plans.py`

- `run_preventive_plans()` — entry point รายวัน: `frappe.enqueue("...preventive_plans.create_due_work_orders_job", queue="long", job_id=f"...::{today()}", deduplicate=True)`
- `create_due_work_orders_job()` — เรียก `create_due_work_orders()`
- ลงทะเบียนใน [`hooks.py`](../../../factory_training/hooks.py) `scheduler_events["daily"]`:
  `"factory_training.maintenance_management.jobs.preventive_plans.run_preventive_plans"`

### 4. API `factory_training/api/preventive_plan.py`

- `generate_work_order(plan: str) -> dict` — `@frappe.whitelist(methods=["POST"])`, thin handler
  คืน `work_order_response(doc, changed=created)` จาก [`api/_responses.py`](../../../factory_training/api/_responses.py)

### 5. (แนะนำ) Desk

- ปุ่ม "Generate Work Order Now" ในฟอร์มแผน (form script) ที่เรียก API ข้างบน

## พฤติกรรมที่คาดหวัง (Expected behavior)

- แผน: CMP-002, interval 30, lead 7, next due = อีก 3 วัน, default technician = ft.tech1
  → job รันวันนี้ → มี Preventive Work Order ใหม่ (Open, ช่าง ft.tech1, planned = วันครบกำหนด)
  → แผน: `next_due_date` เลื่อนไป 30 วัน, `last_work_order` = ใบใหม่
- รัน job ซ้ำวันเดียวกัน → ไม่มีใบใหม่
- แผนที่ next due อีก 30 วัน (lead 7) → ยังไม่สร้าง
- เครื่องของแผนถูก Retired หลังตั้งแผน → แผนนั้นล้มเหลว (log error) แผนอื่นยังสร้างได้

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- ต้นแบบ scheduled job: [`jobs/maintenance_reminders.py`](../../../factory_training/maintenance_management/jobs/maintenance_reminders.py)
- service ต้นแบบ: [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py) (`create_work_order`, `assign_technician`, `@atomic`)
- controller ต้นแบบ: [`maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) (`validate_assigned_technician`)
- API ต้นแบบ: [`api/maintenance_work_order.py`](../../../factory_training/api/maintenance_work_order.py)
- Exercise test: [`test_ex20_preventive_plan.py`](../../../factory_training/exercises/tests/test_ex20_preventive_plan.py)

## Hints

<details><summary>Hint 1 — เริ่มจากไหน</summary>

ทำทีละชั้นและรัน test บ่อย ๆ: (1) DocType + validation → test ส่วน DocType ผ่าน
(2) service → test generation ผ่าน (3) API (4) scheduler + hooks
commit ทีละชั้น ให้ PR reviewer อ่านง่าย
</details>

<details><summary>Hint 2 — job รันในนามใคร</summary>

scheduled job รันเป็น Administrator (ในทาง production) แต่ API `generate_work_order` รันเป็นผู้ใช้ที่กดปุ่ม
ดังนั้นการตรวจสิทธิ์ "คนนี้วางแผนงานได้ไหม" ต้องอยู่ใน `generate_work_order` ส่วน `create_due_work_orders` เป็นงานของระบบ
คิดด้วยว่าการ save แผน (อัปเดต `next_due_date`) ควรใช้ `ignore_permissions` หรือไม่ และเพราะอะไร
</details>

<details><summary>Hint 3 — ไม่ให้สร้างซ้ำ</summary>

มีสองชั้นป้องกัน: เลื่อน `next_due_date` ทันทีที่สร้างใบ และตรวจ `last_work_order` ว่ายัง active หรือไม่
test มีกรณี interval 1 วัน + next due วันนี้ ซึ่งหลังเลื่อนแล้วยัง "ถึงกำหนด" อยู่ — ชั้นที่สองจึงจำเป็น
</details>

<details><summary>Hint 4 — แผนหนึ่งล้มเหลว</summary>

ดู pattern savepoint ต่อ item ใน `create_maintenance_reminders()` ถ้าใช้ `@atomic` ครอบฟังก์ชันย่อยที่ทำ "1 แผน"
แล้วจับ exception ใน loop ก็ได้ผลเดียวกัน — แต่ต้องแน่ใจว่าการเลื่อน `next_due_date` อยู่ใน savepoint เดียวกับการสร้างใบ
</details>

<details><summary>Hint 5 — test หา DocType ไม่เจอ</summary>

DocType ใหม่ต้อง `bench --site ft-test.localhost migrate` ก่อนรัน test และถ้าแก้ `hooks.py` ต้อง `clear-cache`
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] Exercise test `test_ex20_preventive_plan` ผ่านทั้งหมด (หลัง `migrate`)
- [ ] Baseline suite ยังผ่าน
- [ ] โครงสร้างตามชั้น: API บาง, กฎอยู่ใน controller/service, job แยก entry point กับงานจริง
- [ ] ไม่มี `frappe.db.commit()` นอกจากที่อธิบายได้ (ไม่ควรมีเลยในข้อนี้)
- [ ] ทดลองบน dev site: ตั้งแผนให้ CMP-002 แล้วรัน
  `bench --site factory-training.localhost execute factory_training.maintenance_management.jobs.preventive_plans.create_due_work_orders_job`
- [ ] PR มี diagram (Mermaid) ของ flow และรายการกฎธุรกิจ

## Test scenarios

| # | Scenario | ผลที่ต้องได้ |
| --- | --- | --- |
| 1 | meta ของ DocType | ฟิลด์ครบตาม fieldtype, `last_work_order` read only |
| 2 | interval 0 | ValidationError |
| 3 | เครื่อง Retired | MachineNotServiceableError |
| 4 | default technician ไม่ใช่ช่าง | InvalidTechnicianError |
| 5 | ช่าง | read ได้, create ไม่ได้ |
| 6 | แผนถึงกำหนด + มีช่าง | Preventive WO, Open, ช่างถูก, planned = due, แผนเลื่อน 30 วัน |
| 7 | แผนถึงกำหนด ไม่มีช่าง | WO Draft |
| 8 | ยังไม่ถึงกำหนด / แผน inactive | ไม่สร้าง |
| 9 | รันสองครั้ง (interval 1) | 1 ใบเท่านั้น |
| 10 | แผนหนึ่งล้มเหลว | อีกแผนสร้างได้, แผนที่ล้มไม่เลื่อนวัน, Error Log +1 |
| 11 | API โดย manager สองครั้ง | ครั้งแรก changed true, ครั้งสอง false, ใบเดียวกัน |
| 12 | API: POST only, ช่างเรียก → PermissionError | |
| 13 | scheduler | อยู่ใน `daily`, enqueue long + deduplicate + job_id มีวันที่ |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex20_preventive_plan
```
