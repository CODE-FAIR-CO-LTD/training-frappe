# EX18 — แจ้งเตือน Work Order ที่เลยกำหนด (Scheduled Job รายสัปดาห์)

| | |
| --- | --- |
| ระดับ | ★★★ Advanced |
| บทเรียน | [Lesson 10 — Hooks and Background Jobs](../lesson_10.md) |
| เวลาโดยประมาณ | 3–4 ชั่วโมง |
| Branch ที่แนะนำ | `feature/ex18-overdue-work-order-notifications` |
| Exercise test | `factory_training.exercises.tests.test_ex18_overdue_notifications` |

## โจทย์ (Problem statement)

งานซ่อมบางใบถูกปล่อยค้างเลยวันที่วางแผนไว้ (`planned_end_date`) โดยไม่มีใครสังเกต
ผู้จัดการอยากได้ **การแจ้งเตือนทุกสัปดาห์** ว่ามีใบงานไหนเลยกำหนด และช่างที่รับผิดชอบควรได้รับแจ้งด้วย

ระบบมีตัวอย่างงานลักษณะเดียวกันอยู่แล้ว คือการเตือนเครื่องจักรที่ใกล้ถึงรอบซ่อม (daily) ใน
[`jobs/maintenance_reminders.py`](../../../factory_training/maintenance_management/jobs/maintenance_reminders.py)
ให้ศึกษาแล้วสร้างงานใหม่ตามรูปแบบเดียวกัน

## Requirements

1. สร้างโมดูล `factory_training/maintenance_management/jobs/overdue_work_orders.py` มี 4 ฟังก์ชัน:
   - `get_overdue_work_orders() -> list[dict]` — ใบงาน `docstatus = 0`, status **Open หรือ In Progress**
     (Draft ยังไม่ถูกปล่อยงาน จึงไม่นับ) และ `planned_end_date < วันนี้`
     แต่ละ dict มีอย่างน้อย `name`, `machine`, `assigned_technician`, `planned_end_date` เรียงตาม `planned_end_date`
   - `send_overdue_work_order_notifications() -> None` — **scheduler entry point**: ถ้ามีใบเลยกำหนด
     ให้ `frappe.enqueue()` งาน `create_overdue_notifications` **1 job** ที่ queue `"long"`,
     `job_id` มีวันที่ของวันนี้ (`today()`), `deduplicate=True`, ส่ง `work_order_names=[...]`
     ถ้าไม่มีใบเลยกำหนด ไม่ enqueue
   - `create_overdue_notifications(work_order_names: list[str]) -> dict` — background job:
     โหลดใบงานทั้งหมดด้วย query เดียว แล้วเรียก `notify_overdue_work_order()` ทีละใบ
     ใช้ savepoint ต่อใบ ถ้าใบไหน error ให้ rollback เฉพาะใบนั้น + `frappe.log_error()` แล้วทำใบต่อไป
     คืน `{"notified": n, "failed": m}`
   - `notify_overdue_work_order(work_order: dict, managers: list[str]) -> None` — สร้าง Notification Log ให้
     **Maintenance Manager ทุกคน + ช่างที่รับผิดชอบใบนั้น**
     subject มีชื่อใบงาน, เครื่องจักร และ planned end date; `document_type`/`document_name` ชี้ไปที่ใบงาน
     ใช้ `dedupe_on=["document_type", "document_name", "subject"]` เพื่อไม่ให้แจ้งซ้ำทุกสัปดาห์สำหรับวันกำหนดเดิม
2. ลงทะเบียนใน [`hooks.py`](../../../factory_training/hooks.py) ที่ `scheduler_events["weekly"]`:
   `"factory_training.maintenance_management.jobs.overdue_work_orders.send_overdue_work_order_notifications"`
3. ไม่ commit เองใน job

## พฤติกรรมที่คาดหวัง (Expected behavior)

- ใบ Open ที่ planned end = เมื่อวาน → ผู้จัดการทุกคนและช่างของใบนั้นได้รับแจ้ง 1 ครั้ง
- รันซ้ำสัปดาห์ต่อไป (วันกำหนดเดิม) → ไม่มีแจ้งเตือนซ้ำ
- ใบที่ planned end = พรุ่งนี้, ใบ Draft, ใบ Completed → ไม่ถูกแจ้ง
- ถ้าใบหนึ่งสร้างแจ้งเตือนไม่สำเร็จ ใบอื่นยังได้รับแจ้ง และมี Error Log 1 รายการ

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- ต้นแบบ: [`jobs/maintenance_reminders.py`](../../../factory_training/maintenance_management/jobs/maintenance_reminders.py)
  และ [`jobs/notifications.py`](../../../factory_training/maintenance_management/jobs/notifications.py) (`_notify`, `dedupe_on`)
- [`hooks.py`](../../../factory_training/hooks.py) — `scheduler_events`
- `frappe.utils.user.get_users_with_role`
- Exercise test: [`test_ex18_overdue_notifications.py`](../../../factory_training/exercises/tests/test_ex18_overdue_notifications.py)

## Hints

<details><summary>Hint 1 — ทำไมแยก entry point กับ job</summary>

Scheduler ของ Frappe รัน scheduled events ของทุกแอปเรียงกันทีละตัว ถ้าฟังก์ชันของเราทำงานนาน
จะถ่วงงานของแอปอื่น entry point จึงควรแค่ "ดูว่ามีงานไหม แล้วส่งเข้าคิว" ส่วนงานจริงไปทำใน worker
</details>

<details><summary>Hint 2 — ทดสอบโดยไม่ต้องรอ 1 สัปดาห์</summary>

```bash
bench --site factory-training.localhost execute \
  factory_training.maintenance_management.jobs.overdue_work_orders.send_overdue_work_order_notifications
```
อย่าลืมว่า worker ต้องเห็นโค้ดใหม่ — ถ้า job error ว่า `ModuleNotFoundError` ให้ restart worker (ดู Lesson 10)
และหลังแก้ `hooks.py` ต้อง `bench --site <site> clear-cache` (หรือ `migrate`) เพราะ hooks ถูก cache ไว้
</details>

<details><summary>Hint 3 — dedupe</summary>

`make_notification_logs()` ของ Frappe v16 รองรับ `dedupe_on` อยู่แล้ว (ดู `_notify()` ใน `jobs/notifications.py`)
ถ้า subject มีวันที่กำหนดอยู่ด้วย "แจ้งครั้งเดียวต่อใบต่อวันกำหนด" จะได้มาเองโดยไม่ต้องเขียน query ตรวจซ้ำเอง
</details>

<details><summary>Hint 4 — test patch ฟังก์ชันใดได้บ้าง</summary>

test จะ patch `notify_overdue_work_order` และ `get_overdue_work_orders` ในโมดูลของคุณ
ดังนั้นต้องเรียกฟังก์ชันเหล่านี้ผ่านชื่อในโมดูล (เรียกตรง ๆ ตามปกติ) ไม่ใช่ copy logic ไว้ในที่อื่น
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] Exercise test `test_ex18_overdue_notifications` ผ่าน
- [ ] Baseline suite ยังผ่าน
- [ ] entry point เบา (query + enqueue เท่านั้น)
- [ ] job มี savepoint ต่อใบ และ log error
- [ ] ทดลองจริงด้วย `bench execute` บน dev site แล้วเห็นแจ้งเตือนในรูปกระดิ่ง (login เป็น `ft.manager@example.com`)

## Test scenarios

| # | Scenario | ผลที่ต้องได้ |
| --- | --- | --- |
| 1 | hooks | path อยู่ใน `scheduler_events["weekly"]` |
| 2 | query | Open/In Progress ที่เลยกำหนดอยู่ในผลลัพธ์; ยังไม่ถึงกำหนด/Draft/Completed ไม่อยู่ |
| 3 | entry point (mock enqueue) | enqueue 1 ครั้ง, queue long, deduplicate, job_id มีวันที่ |
| 4 | ไม่มีใบเลยกำหนด | ไม่ enqueue |
| 5 | job | ผู้จัดการทั้งสองคน + ช่างได้ 1 แจ้งเตือน, ช่างคนอื่นไม่ได้; รันซ้ำไม่เพิ่ม |
| 6 | ใบหนึ่ง error | `{"notified": 1, "failed": 1}`, Error Log +1, ใบดีได้แจ้งเตือน |

```bash
bench --site ft-test.localhost clear-cache
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex18_overdue_notifications
```
