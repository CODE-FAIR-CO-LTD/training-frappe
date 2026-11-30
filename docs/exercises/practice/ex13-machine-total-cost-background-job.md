# EX13 — ต้นทุนซ่อมสะสมของเครื่องจักร ด้วย Background Job

| | |
| --- | --- |
| ระดับ | ★★ Intermediate |
| บทเรียน | [Lesson 10 — Hooks and Background Jobs](../lesson_10.md) |
| เวลาโดยประมาณ | 2–3 ชั่วโมง |
| Branch ที่แนะนำ | `feature/ex13-machine-total-cost-job` |
| Exercise test | `factory_training.exercises.tests.test_ex13_machine_total_cost` |

## โจทย์ (Problem statement)

ผู้จัดการซ่อมบำรุงอยากเห็น **ต้นทุนซ่อมสะสมทั้งหมด** ของเครื่องจักรแต่ละเครื่องบนหน้าฟอร์ม Machine
ทันทีโดยไม่ต้องเปิด report ตอนนี้ต้องไปเปิด "Maintenance Cost by Machine" ทุกครั้ง

ให้เพิ่มฟิลด์ `total_maintenance_cost` ใน Machine และอัปเดตค่าโดย **background job**
ทุกครั้งที่ Work Order ของเครื่องนั้น **ปิดงาน (submit)** หรือ **ถูกยกเลิก (cancel)**

ทำไมต้องเป็น background job? การรวมยอดต้องอ่าน Work Order ทั้งหมดของเครื่อง ยิ่งประวัติยาวยิ่งช้า
ถ้าทำใน request ของช่างตอนกด Complete ช่างต้องรอ งานแบบ "สถิติที่ตามมาทีหลังได้" จึงเหมาะกับ job

## Requirements

1. เพิ่มฟิลด์ใน **Machine**: `total_maintenance_cost` — Currency, **Read Only**, default `0`, label "Total Maintenance Cost"
   (วางใน section "Maintenance Schedule")
2. สร้างโมดูล `factory_training/maintenance_management/jobs/machine_costs.py`
   มีฟังก์ชัน `update_machine_total_cost(machine: str) -> None`
   - คำนวณ `SUM(total_cost)` ของ Work Order ของเครื่องนั้นที่ `docstatus = 1` เท่านั้น (ไม่มี = 0)
   - บันทึกลงฟิลด์ `total_maintenance_cost` **โดยไม่เปลี่ยนค่า `modified` ของ Machine**
   - ถ้าเครื่องจักรถูกลบไปแล้วระหว่างรอ job ให้จบเงียบ ๆ (ไม่ error)
   - เรียกซ้ำกี่ครั้งก็ได้ผลเท่าเดิม (idempotent)
3. ใน controller ของ Maintenance Work Order ให้ **enqueue** job นี้
   - ใน `on_submit` และใน `on_cancel` (ไม่ใช่ทุกครั้งที่ save)
   - ใช้ method path เป็น string: `"factory_training.maintenance_management.jobs.machine_costs.update_machine_total_cost"`
   - ส่ง `machine=self.machine` และใช้ `enqueue_after_commit=True`
4. ห้ามเรียก `frappe.db.commit()` ใน job (Frappe commit ให้เมื่อ job จบโดยไม่มี error)

## พฤติกรรมที่คาดหวัง (Expected behavior)

- Machine ที่มี Work Order Completed 2 ใบ ราคา 900 และ 851 → หลัง job รัน `total_maintenance_cost = 1751`
- ยกเลิกใบ 851 → หลัง job รันอีกครั้ง `total_maintenance_cost = 900`
- Work Order ที่ยัง Open/In Progress ไม่ถูกรวม
- ผู้ใช้ที่เปิดฟอร์ม Machine ค้างไว้ ไม่เจอ error "Document has been modified after you have opened it"
  เพราะ job ไม่แตะ `modified`

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- [`doctype/machine/machine.json`](../../../factory_training/maintenance_management/doctype/machine/machine.json) — เพิ่มฟิลด์
- [`doctype/maintenance_work_order/maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) — `on_submit`, `on_cancel`
- ตัวอย่าง enqueue ที่มีอยู่แล้ว: `on_update` ใน work order controller และ
  [`jobs/notifications.py`](../../../factory_training/maintenance_management/jobs/notifications.py)
- Exercise test: [`test_ex13_machine_total_cost.py`](../../../factory_training/exercises/tests/test_ex13_machine_total_cost.py)

## Hints

<details><summary>Hint 1 — เพิ่มฟิลด์</summary>

เพิ่มผ่าน Desk (Customize? **ไม่ใช่** — ใช้ `/app/doctype/Machine` เพราะเป็น DocType ของแอปเราและอยู่ใน developer mode)
เมื่อ Save, Frappe จะเขียน `machine.json` ให้เองและอัปเดต type hints ใน `machine.py`
ถ้าแก้ JSON ด้วยมือ อย่าลืมเปลี่ยนค่า `modified` แล้ว `bench migrate`
</details>

<details><summary>Hint 2 — enqueue_after_commit คืออะไร</summary>

`frappe.enqueue(..., enqueue_after_commit=True)` = "ส่ง job เข้าคิวเมื่อ transaction นี้ commit สำเร็จเท่านั้น"
ถ้า request นี้ error แล้ว rollback, job จะไม่ถูกส่ง และเมื่อ job รัน มันจะอ่านข้อมูลที่ commit แล้วแน่นอน
ลองคิดว่าถ้าไม่ใส่ จะเกิดอะไรได้บ้าง (job อาจรันก่อนที่ใบงานจะถูกบันทึกจริง!)
</details>

<details><summary>Hint 3 — บันทึกค่าโดยไม่เปลี่ยน modified</summary>

ดู signature ของ `frappe.db.set_value(doctype, name, field, value, update_modified=...)`
ถามตัวเองว่าทำไม job นี้ไม่ควรใช้ `doc.save()` (ใครคือ user ของ job? ต้องการ validate/version ไหม?)
</details>

<details><summary>Hint 4 — test job โดยไม่ต้องมี worker</summary>

ใน test, job ที่ `enqueue_after_commit=True` จะไม่รันเลย (test ไม่ commit) — test จึงแยกเป็นสองส่วน:
(1) mock `frappe.enqueue` เพื่อตรวจว่า **ส่ง job ถูกต้อง** และ (2) เรียก `update_machine_total_cost()` ตรง ๆ เพื่อตรวจ **ผลลัพธ์**
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] Exercise test `test_ex13_machine_total_cost` ผ่าน (หลัง `bench migrate`)
- [ ] Baseline suite ยังผ่าน
- [ ] job ไม่ commit เอง, ไม่เปลี่ยน `modified`, idempotent
- [ ] enqueue เฉพาะใน `on_submit` / `on_cancel`
- [ ] ทดลองจริงบน dev site: ปิดงาน 1 ใบ แล้วดูค่าที่ฟอร์ม Machine (ต้องมี worker รันอยู่ — ดู Lesson 10 เรื่อง restart worker)

## Test scenarios

| # | Scenario | ผลที่ต้องได้ |
| --- | --- | --- |
| 1 | meta ของ Machine | มี `total_maintenance_cost` เป็น Currency + read_only |
| 2 | ปิดงาน 1 ใบ (mock enqueue) | enqueue job 1 ครั้ง, `enqueue_after_commit=True`, `machine` ถูกเครื่อง |
| 3 | ยกเลิกใบงาน (mock enqueue) | enqueue job 1 ครั้ง |
| 4 | สร้าง/แก้ Draft | ไม่ enqueue job นี้ |
| 5 | เรียก job ตรง ๆ หลังมี Completed 2 ใบ + Open 1 ใบ | 1751; ยกเลิก 1 ใบแล้วเรียกใหม่ = 900 |
| 6 | เรียก job 2 ครั้ง | ค่าเท่าเดิม, `modified` ไม่เปลี่ยน |
| 7 | เครื่องที่ไม่มีใบงาน | 0 |
| 8 | ชื่อเครื่องที่ไม่มีอยู่ | ไม่ error |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex13_machine_total_cost
```
