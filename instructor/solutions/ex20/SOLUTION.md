# EX20 — เฉลย: Preventive Maintenance Plan (ครบวงจร)

> สำหรับผู้สอนเท่านั้น

## ไฟล์ของเฉลย

| ไฟล์ | ประเภท |
| --- | --- |
| `factory_training/maintenance_management/doctype/preventive_maintenance_plan/` (`__init__.py`, `.json`, `.py`, `.js`) | ใหม่ — DocType + controller + form script |
| `factory_training/maintenance_management/services/preventive_maintenance_service.py` | ใหม่ — `create_due_work_orders()`, `generate_work_order()` |
| `factory_training/maintenance_management/jobs/preventive_plans.py` | ใหม่ — `run_preventive_plans()`, `create_due_work_orders_job()` |
| `factory_training/api/preventive_plan.py` | ใหม่ — `generate_work_order(plan)` POST |
| `factory_training/hooks.py` | แก้ baseline: เพิ่มรายการใน `scheduler_events["daily"]` ([`changes.diff`](changes.diff)) |

```bash
cp -R instructor/solutions/ex20/files/. ./
bench --site ft-test.localhost migrate          # สร้าง DocType ใหม่ + clear cache
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex20_preventive_plan
bench --site ft-test.localhost run-tests --app factory_training
```

ลองบน dev site: สร้างแผนให้ `CMP-002` (default technician `ft.tech1@example.com`, next due อีก 3 วัน) แล้วรัน

```bash
bench --site factory-training.localhost execute \
  factory_training.maintenance_management.jobs.preventive_plans.create_due_work_orders_job
```

## สถาปัตยกรรมของเฉลย

```mermaid
flowchart TD
    S[Scheduler daily] --> R[run_preventive_plans<br/>enqueue long, job_id, deduplicate]
    R --> J[create_due_work_orders_job]
    J --> C[create_due_work_orders<br/>loop plans: due? previous WO finished?]
    API[POST api.preventive_plan.generate_work_order] --> G[generate_work_order<br/>permission + idempotent]
    C --> W["_create_work_order_for_plan (@atomic)"]
    G --> W
    W --> I[insert Preventive Work Order<br/>controller validation]
    W --> A[assign_technician<br/>if default_technician]
    W --> P[plan: last_work_order, next_due_date += interval]
```

## แนวคิดของคำตอบที่ถูก

1. **controller ของแผน** ตรวจเฉพาะสิ่งที่ JSON ประกาศไม่ได้: interval ≥ 1, เครื่องต้องใช้งานได้ (เมื่อแผน active),
   default technician ต้องเป็นช่าง — reuse exception เดิม (`MachineNotServiceableError`, `InvalidTechnicianError`)
2. **ทุกการสร้างใบงานผ่าน `_create_work_order_for_plan()` ที่ `@atomic`**:
   insert ใบงาน → (assign + release) → เลื่อน `next_due_date` + บันทึก `last_work_order` — ทั้งหมดใน savepoint เดียว
   ถ้าขั้นใดล้ม แผนไม่ถูกเลื่อนวัน จะถูกลองใหม่พรุ่งนี้ (ไม่มีรอบที่หายไปเงียบ ๆ)
3. **ป้องกันใบซ้ำ 2 ชั้น**: เลื่อน `next_due_date` ทันที + ข้ามแผนที่ `last_work_order` ยัง active
   และล็อกแถวแผน (`for_update=True`) กัน job กับการกดปุ่มของผู้จัดการชนกัน
4. **job ของระบบ vs action ของผู้ใช้**: `create_due_work_orders()` ไม่ตรวจสิทธิ์ผู้ใช้ (รันเป็น Administrator จาก scheduler);
   `generate_work_order()` ตรวจ `create` ของ Work Order + `read` ของแผน การ save แผนใช้ `ignore_permissions`
   เพราะเป็น bookkeeping ของระบบหลัง action ที่ได้รับอนุญาต (ช่าง/ผู้ใช้ทั่วไปไม่ควรต้องมีสิทธิ์เขียนแผน) — คอมเมนต์ไว้ในโค้ด
5. **reuse ของเดิม**: controller ของ Work Order ตรวจเครื่อง/วันที่/ช่างให้, `assign_technician()` ทำ assign + release + notification
6. **savepoint ต่อแผน + `log_error`** — แผนเดียวที่พัง (เครื่องถูก Retired) ไม่หยุดแผนอื่น
7. **API บาง** + `work_order_response(changed=created)`; scheduler entry point เบาตาม pattern เดิม

## ตัวอย่างคำตอบที่ผิด

### ผิดแบบที่ 1 — เลื่อนวันก่อนสร้างใบ และไม่อยู่ใน savepoint เดียวกัน

```python
plan.next_due_date = add_days(plan.next_due_date, plan.interval_days)
plan.save()
frappe.get_doc({...work order...}).insert()     # ล้มตรงนี้ -> แผนเลื่อนไปแล้ว รอบนี้หายไปเลย
```

test `test_one_failing_plan_does_not_stop_the_others` ตรวจว่าแผนที่ล้มไม่ถูกเลื่อนวัน

### ผิดแบบที่ 2 — กันซ้ำด้วยการเลื่อนวันอย่างเดียว

แผน interval 1 วัน + lead 7 วัน: เลื่อนวันแล้วยัง "ถึงกำหนด" อยู่ → วันเดียวสร้างหลายใบ (test `test_running_twice_does_not_create_duplicates`)

### ผิดแบบที่ 3 — สร้างใบงานด้วย `frappe.db.insert`/`set_value` เพื่อ "ให้เร็ว"

ข้าม controller ของ Work Order ทั้งหมด (ตรวจเครื่อง, labor rate default, naming, work_order_number) — ข้อมูลผิดรูปแบบ

### ผิดแบบที่ 4 — ไม่ตรวจสิทธิ์ใน API

ช่างหรือผู้ใช้ทั่วไปสร้างใบงานได้ผ่าน API ทั้งที่ Role Permission ไม่ให้ create Work Order — **ทุก whitelisted method ต้องตรวจสิทธิ์เอง**
(ยกเว้นจะใช้ ORM ที่ตรวจให้ — แต่ที่นี่ service ทำงานในนามระบบบางส่วน จึงต้องตรวจชัด ๆ)

### ผิดแบบที่ 5 — ทำงานจริงใน scheduler entry point

ดู EX18 — entry point ควร enqueue เท่านั้น

## Code review checklist

- [ ] DocType JSON: fieldname/fieldtype ตามสเปก, permissions, `last_work_order` read only + no_copy
- [ ] savepoint ครอบ "สร้างใบ + เลื่อนแผน" ด้วยกัน
- [ ] กันซ้ำ 2 ชั้น + lock
- [ ] reuse controller/`assign_technician()` ไม่เขียนกฎซ้ำ
- [ ] API ตรวจสิทธิ์ + POST + idempotent
- [ ] hooks daily + entry point เบา
- [ ] มี diagram/คำอธิบายใน PR

## เกณฑ์ให้คะแนน (20 — แบบฝึกหัดใหญ่)

| ส่วน | คะแนน |
| --- | --- |
| Exercise test ผ่าน | 8 |
| Data model + validation | 3 |
| Transaction & idempotency design | 4 |
| Permission ใน API/service | 2 |
| Scheduler/job pattern | 1 |
| PR (diagram, อธิบาย trade-off) | 2 |
