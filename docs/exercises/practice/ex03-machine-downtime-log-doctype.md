# EX03 — สร้าง DocType ใหม่ "Machine Downtime Log"

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Beginner | [Lesson 02](../lesson_02.md) | 1.5–2 ชั่วโมง | `feature/machine-downtime-log` |

## โจทย์ (Problem Statement)

ผู้จัดการโรงงานต้องการรู้ว่าเครื่องจักรแต่ละเครื่อง **หยุดผลิตไปกี่ชั่วโมง** และหยุดเพราะอะไร
(เครื่องเสีย, ซ่อมบำรุงตามแผน, รออะไหล่, ไฟดับ) เพื่อคำนวณ availability ของสายการผลิต
ช่างเทคนิคจะเป็นคนบันทึกช่วงเวลาที่เครื่องหยุด ระบบต้องคำนวณจำนวนชั่วโมงให้เอง เพราะการให้คนคิดเลขเองทำให้ตัวเลขผิดบ่อย

## ข้อกำหนด (Requirements)

สร้าง DocType ใหม่ผ่าน Desk (dev site, developer mode, **Module = Maintenance Management**, ไม่ใช่ Custom DocType):

| ข้อกำหนด | ค่า |
|---|---|
| ชื่อ DocType | `Machine Downtime Log` |
| Naming | Naming Series `DTL-.YYYY.-` → ชื่อเอกสารเช่น `DTL-2026-00001` |
| `machine` | Link → Machine, **บังคับกรอก** |
| `machine_name` | Data, fetch จาก `machine.machine_name`, read only (แนะนำ) |
| `reason` | Select, **บังคับกรอก**: `Breakdown`, `Planned Maintenance`, `Waiting for Parts`, `Power Failure`, `Other` (default `Breakdown`) |
| `downtime_start` | Datetime, **บังคับกรอก** |
| `downtime_end` | Datetime, ไม่บังคับ (ว่าง = เครื่องยังหยุดอยู่) |
| `duration_hours` | Float, **read only** — server เป็นผู้คำนวณ |
| `remarks` | Small Text |

กฎทางธุรกิจ (ใน controller `machine_downtime_log.py`):

1. `duration_hours` = จำนวนชั่วโมงระหว่าง start และ end ปัดทศนิยม 2 ตำแหน่ง (เช่น 1 ชม. 30 นาที = 1.5)
   ถ้ายังไม่มี `downtime_end` → 0 — **ค่าที่ client ส่งมาต้องถูกเขียนทับเสมอ**
2. `downtime_start` และ `downtime_end` อยู่ในอนาคตไม่ได้
3. `downtime_end` ต้องไม่ก่อน `downtime_start`
4. ข้อผิดพลาดทั้งหมดใช้ `frappe.throw` (→ `frappe.ValidationError`)

Permission (Role Permissions ใน DocType):

| Role | สิทธิ์ |
|---|---|
| System Manager, Maintenance Manager | ทั้งหมด |
| Maintenance Technician | create, read, write, report, print |
| Maintenance Auditor | read, report, export, print |
| Maintenance User | ไม่มีสิทธิ์ |

## พฤติกรรมที่คาดหวัง (Expected Behavior)

- ช่างบันทึก `downtime_start = 08:00`, `downtime_end = 10:15` → `duration_hours = 2.25`
- ช่างบันทึกเฉพาะ start ไว้ก่อน (เครื่องยังเสีย) → `duration_hours = 0`; พอเครื่องกลับมาทำงานแล้วใส่ end → ระบบคำนวณใหม่
- ใส่ end ก่อน start → ไม่ยอมบันทึก
- Maintenance User เปิด/สร้างเอกสารนี้ไม่ได้

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- โฟลเดอร์ใหม่ `factory_training/maintenance_management/doctype/machine_downtime_log/` (Frappe สร้าง `__init__.py`, `.json`, `.py`, `.js`, `test_*.py` ให้)
- ตัวอย่าง DocType ที่มี naming series: [`maintenance_request.json`](../../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.json)
- ตัวอย่างการคำนวณค่าที่ server: [`maintenance_cost_service.py`](../../../factory_training/maintenance_management/services/maintenance_cost_service.py)
- exercise test: [`test_ex03_machine_downtime_log.py`](../../../factory_training/exercises/tests/test_ex03_machine_downtime_log.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — naming series</summary>

ตั้ง **Naming Rule** = "By Naming Series field" แล้วเพิ่ม field `naming_series` ชนิด Select ที่มี options `DTL-.YYYY.-`
(ดูวิธีที่ Maintenance Request ทำ)
</details>

<details><summary>คำใบ้ 2 — คำนวณชั่วโมง</summary>

`frappe.utils.get_datetime()` แปลง string/Datetime เป็น `datetime` ได้, ผลต่างของ `datetime` สองค่าคือ `timedelta`
ซึ่งมี `.total_seconds()` และ `frappe.utils.flt(value, 2)` ใช้ปัดทศนิยม
</details>

<details><summary>คำใบ้ 3 — ระวังค่า None ใน validate()</summary>

`validate()` ของ controller ทำงาน **ก่อน** ที่ Frappe จะตรวจ mandatory field ดังนั้นตอนที่ `downtime_start` ว่าง
โค้ดของคุณต้องไม่พัง (อย่าเรียก `get_datetime(None)` แล้วเอาไปลบกัน) ให้ Frappe เป็นผู้แจ้ง "Downtime Start is mandatory" เอง
</details>

<details><summary>คำใบ้ 4 — ทำไม migrate ไม่สร้างตาราง?</summary>

ต้องรัน `bench --site ft-test.localhost migrate` หลังสร้าง DocType เพื่อให้ test site มีตาราง `tabMachine Downtime Log`
ถ้าแก้ JSON ด้วยมือแล้ว migrate ไม่เห็นการเปลี่ยนแปลง ให้ตรวจว่า `modified` ใน JSON ใหม่กว่าค่าเดิม
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] DocType อยู่ใน module Maintenance Management และไฟล์ทั้งหมดอยู่ใน git (ไม่ใช่ Custom DocType)
- [ ] ใช้ความสามารถของ Framework ให้มากที่สุด (reqd, Select options, Link, read_only, fetch_from) — เขียน Python เฉพาะกฎที่ประกาศใน JSON ไม่ได้
- [ ] `duration_hours` คำนวณที่ server และเขียนทับค่าจาก client
- [ ] Permission ตรงตามตาราง
- [ ] exercise test `test_ex03_machine_downtime_log` ผ่านทั้งหมด และ baseline tests ยังผ่าน

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | DocType และ field ครบตามตาราง, `duration_hours` read only | ผ่าน |
| 2 | ชื่อเอกสารขึ้นต้น `DTL-<ปีปัจจุบัน>-` | ผ่าน |
| 3 | start = 3 ชม.ก่อน, end = 1.5 ชม.ก่อน | `duration_hours = 1.5` |
| 4 | client ส่ง `duration_hours = 99` | ถูกเขียนทับเป็นค่าที่ถูกต้อง |
| 5 | ไม่มี end | `duration_hours = 0` |
| 6 | เพิ่ม end ภายหลัง | คำนวณใหม่ |
| 7 | end ก่อน start / start ในอนาคต | `frappe.ValidationError` |
| 8 | ไม่ใส่ machine | `frappe.MandatoryError` |
| 9 | reason = "Lunch Break" | `frappe.ValidationError` |
| 10 | Manager สร้างได้, Maintenance User สร้างไม่ได้ | สำเร็จ / `frappe.PermissionError` |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex03_machine_downtime_log
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
