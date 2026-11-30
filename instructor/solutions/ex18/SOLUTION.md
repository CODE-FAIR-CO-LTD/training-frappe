# EX18 — เฉลย: แจ้งเตือน Work Order ที่เลยกำหนด (รายสัปดาห์)

> สำหรับผู้สอนเท่านั้น

## ไฟล์ของเฉลย

| ไฟล์ | ประเภท |
| --- | --- |
| `factory_training/maintenance_management/jobs/overdue_work_orders.py` | ใหม่ |
| `factory_training/hooks.py` | แก้ baseline: เพิ่ม `scheduler_events["weekly"]` (สร้างด้วย `regenerate_solution_files.py`, ดู [`changes.diff`](changes.diff)) |

```bash
cp -R instructor/solutions/ex18/files/. ./
bench --site ft-test.localhost clear-cache      # hooks ถูก cache ไว้
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex18_overdue_notifications
```

## แนวคิดของคำตอบที่ถูก

1. **Entry point เบา** (`send_overdue_work_order_notifications`) — query 1 ครั้ง + enqueue 1 job
   scheduler รัน event ของทุกแอปต่อกัน งานหนักต้องไป worker (queue `long`)
2. **`job_id` + `deduplicate=True`** — ถ้า job ของวันนี้ยังอยู่ในคิว/กำลังรัน (เช่น scheduler ถูก trigger ซ้ำ) จะไม่ queue ซ้ำ
3. **นิยาม overdue = Open/In Progress เท่านั้น** — Draft ยังไม่ถูกปล่อยให้ใคร จึง "ยังไม่มีใครสาย"
   Completed/Cancelled มี docstatus ≠ 0 อยู่แล้ว
4. **Job โหลดทุกใบด้วย query เดียว** แล้ววน loop — ไม่ query ต่อใบ
5. **savepoint ต่อใบ + `frappe.log_error()`** — ใบที่พังไม่หยุดใบอื่น และ developer เห็น traceback ใน Error Log
6. **dedupe ด้วย subject ที่มี planned end date** — `make_notification_logs(..., dedupe_on=[...])` ของ v16
   ทำให้ "แจ้งครั้งเดียวต่อใบต่อวันกำหนด" — ถ้าผู้จัดการเลื่อน planned_end_date แล้วยังสายอีก จะได้แจ้งเตือนใหม่ (ถูกต้องทางธุรกิจ)
7. **ผู้รับ = Manager ทุกคน + ช่างของใบนั้น** (unique) — `get_users_with_role()` ตัด Administrator และ user ที่ disabled ให้แล้ว
8. แยก `notify_overdue_work_order()` เป็นฟังก์ชันระดับโมดูล → test patch ได้ และ reuse ได้

## ตัวอย่างคำตอบที่ผิด

### ผิดแบบที่ 1 — ทำงานทั้งหมดใน scheduler entry point

```python
def send_overdue_work_order_notifications():
    for wo in get_overdue_work_orders():
        make_notification_logs(...)   # อาจหลายร้อยใบ + ส่ง email
```

ถ่วง scheduler ของทุกแอป และ error ใบเดียวหยุดทั้งหมด (ไม่มี savepoint/log) — test ตรวจว่า entry point แค่ enqueue

### ผิดแบบที่ 2 — dedupe ด้วยการเช็ค "สร้างวันนี้หรือยัง"

```python
if frappe.db.exists("Notification Log", {"document_name": wo.name, "creation": [">=", today()]}): continue
```

สัปดาห์หน้าแจ้งซ้ำทั้งที่วันกำหนดเดิม (spam) — และเขียนเองทั้งที่ framework มี `dedupe_on` ให้แล้ว

### ผิดแบบที่ 3 — นับ Draft ด้วย

แจ้งเตือนงานที่ยังไม่ได้มอบหมาย → ช่างงงว่างานอะไร, ผู้จัดการได้ noise

### ผิดแบบที่ 4 — ลืม clear-cache หลังแก้ hooks.py

ผู้เรียนรายงานว่า "scheduler ไม่รันงานของฉัน" — `frappe.get_hooks()` cache ใน Redis
ใช้กรณีนี้สอนใน review: `bench clear-cache` / `bench migrate` และ restart scheduler/worker

## Code review checklist

- [ ] entry point: query + enqueue (long, job_id, deduplicate)
- [ ] job: query เดียว, savepoint ต่อใบ, log_error, คืน dict สรุป
- [ ] ผู้รับถูกต้อง, ไม่ซ้ำ, dedupe ด้วย framework
- [ ] hooks.py `weekly`
- [ ] ไม่ commit ใน job

## เกณฑ์ให้คะแนน (10)

| ส่วน | คะแนน |
| --- | --- |
| Exercise test ผ่าน | 4 |
| แยก entry point / job + dedupe ของ job | 2 |
| error isolation (savepoint + log_error) | 2 |
| dedupe ของ notification + ผู้รับถูกต้อง | 2 |
