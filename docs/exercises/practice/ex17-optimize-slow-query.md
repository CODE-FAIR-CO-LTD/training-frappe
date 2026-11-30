# EX17 — Optimize Query ที่ช้า (ปัญหา N+1)

| | |
| --- | --- |
| ระดับ | ★★★ Advanced |
| บทเรียน | [Lesson 11 — Reports and Testing](../lesson_11.md) (และ Lesson 04 — Frappe ORM) |
| เวลาโดยประมาณ | 2–3 ชั่วโมง |
| Branch ที่แนะนำ | `fix/ex17-machine-overview-performance` |
| Exercise test | `factory_training.exercises.tests.test_ex17_optimize_query` |
| Starter code | [`factory_training/exercises/ex17_slow_query.py`](../../../factory_training/exercises/ex17_slow_query.py) |

## โจทย์ (Problem statement)

หน้า "Machine Overview" (สมมติ) แสดงทุกเครื่องจักรพร้อม: จำนวนงานค้าง, จำนวนงานที่ปิดแล้ว, ต้นทุนรวม และวันที่ปิดงานล่าสุด
ฟังก์ชัน `get_machine_overview()` ให้ผลลัพธ์ **ถูกต้อง** แต่ **ช้ามาก** เมื่อโรงงานมีเครื่องจักรมากขึ้น

ลองนับ query: ดึงเครื่องจักร 1 query + **ต่อเครื่อง** อีก 4 query → N เครื่อง = `1 + 4N` query
8 เครื่อง = 33 query, 800 เครื่อง = 3,201 query ในการเปิดหน้าเดียว นี่คือ **N+1 query problem**
ซึ่งเป็นสาเหตุอันดับต้น ๆ ที่ทำให้แอป ERP ช้า

งานของคุณ: เขียน `get_machine_overview()` ใหม่ให้ใช้ query **ไม่เกิน 3 ครั้ง ไม่ว่าจะมีกี่เครื่อง**
และคืนข้อมูล **เหมือนเดิมทุกประการ**

## Requirements

1. แก้ไฟล์ [`factory_training/exercises/ex17_slow_query.py`](../../../factory_training/exercises/ex17_slow_query.py) — **คงชื่อฟังก์ชัน, parameter และรูปแบบผลลัพธ์เดิม**
   ```python
   def get_machine_overview(location: str | None = None) -> list[dict]
   ```
2. ผลลัพธ์: 1 dict ต่อเครื่องจักร เรียงตาม `machine` (รหัสเครื่อง) จากน้อยไปมาก มี key ครบ 6 ตัว:
   `machine`, `machine_name`, `open_work_orders`, `completed_work_orders`, `total_cost`, `last_completed_on`
3. ความหมายของตัวเลข (เหมือนโค้ดเดิม):
   - `open_work_orders` — ใบงาน `docstatus = 0` และ status อยู่ใน Draft / Open / In Progress
   - `completed_work_orders` — ใบงาน `docstatus = 1`
   - `total_cost` — `SUM(total_cost)` ของใบงาน `docstatus = 1` (ไม่มี = `0`)
   - `last_completed_on` — `MAX(actual_end_date)` ของใบงาน `docstatus = 1` (ไม่มี = `None`)
   - ใบที่ Cancelled (`docstatus = 2`) ไม่นับในทุกตัวเลข
4. เครื่องจักรที่ไม่มีใบงานเลย ต้องยังอยู่ในผลลัพธ์ (ตัวเลขเป็น 0 / None)
5. จำนวน query ต้อง **คงที่** (≤ 3) ไม่ขึ้นกับจำนวนเครื่องจักร

## พฤติกรรมที่คาดหวัง (Expected behavior)

- ผลลัพธ์ก่อนและหลังแก้ **เหมือนกัน** (test ส่วน correctness ผ่านอยู่แล้วตั้งแต่ก่อนแก้ — ต้องผ่านต่อไป)
- test ส่วน performance (`assertQueryCount(3)`) ตอนแรก **fail** และต้องผ่านหลังแก้

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- Starter: [`ex17_slow_query.py`](../../../factory_training/exercises/ex17_slow_query.py)
- ตัวอย่าง conditional aggregation (`SUM(CASE WHEN ...)`): `get_technician_workload()` ใน
  [`queries/maintenance_queries.py`](../../../factory_training/maintenance_management/queries/maintenance_queries.py)
- ตัวอย่าง "2 query แล้วจับคู่ใน Python": `get_machine_history()` ในไฟล์เดียวกัน
- test ที่ใช้ `assertQueryCount`: `TestQueryPerformance` ใน
  [`tests/test_reports.py`](../../../factory_training/maintenance_management/tests/test_reports.py)
- Exercise test: [`test_ex17_optimize_query.py`](../../../factory_training/exercises/tests/test_ex17_optimize_query.py)

## Hints

<details><summary>Hint 1 — วัดก่อนแก้</summary>

รัน exercise test ก่อน อ่าน output ของ `assertQueryCount` — มันจะพิมพ์ทุก query ที่รันออกมา
คุณจะเห็น query ที่หน้าตาเหมือนกันซ้ำ ๆ ต่างกันแค่ชื่อเครื่อง นั่นคือสัญญาณของ N+1
</details>

<details><summary>Hint 2 — แนวคิด</summary>

query ที่ 1: ดึงเครื่องจักรทั้งหมด (เหมือนเดิม)
query ที่ 2: ดึงสถิติของ **ทุกเครื่องในครั้งเดียว** ด้วย `GROUP BY machine` จากตาราง Work Order
แล้วจับคู่ใน Python ด้วย dict `{machine: stats}` — การวน loop ใน Python ไม่ใช่ปัญหา, **การ query ใน loop** ต่างหากที่เป็นปัญหา
</details>

<details><summary>Hint 3 — หลายตัวเลขใน query เดียว</summary>

ใช้ conditional aggregation เช่น
`Sum(Case().when(WorkOrder.docstatus == 1, 1).else_(0))` สำหรับนับ และ
`Max(Case().when(WorkOrder.docstatus == 1, WorkOrder.actual_end_date))` สำหรับวันที่ล่าสุด
(`Case` จาก `frappe.query_builder`, `Sum`/`Max`/`Count` จาก `frappe.query_builder.functions`)
</details>

<details><summary>Hint 4 — กรองเฉพาะเครื่องที่ต้องการ</summary>

ถ้ามี `location` ให้กรอง query ที่ 2 ด้วย `machine IN (...)` ของเครื่องจาก query ที่ 1 (หรือ JOIN กับ Machine)
อย่าลืมกรณีไม่มีเครื่องจักรเลย (อย่าส่ง `IN ()` ว่างไปที่ฐานข้อมูล)
</details>

<details><summary>Hint 5 — Decimal และ None</summary>

`SUM()` ของ MariaDB อาจคืน `Decimal` หรือ `None` — แปลงเป็นตัวเลขด้วย `flt()` / `cint()` ให้รูปแบบเหมือนเดิม
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] Exercise test `test_ex17_optimize_query` ผ่านทั้ง correctness และ performance
- [ ] ไม่มี query ใน loop
- [ ] ไม่ใช้ raw SQL string (`frappe.db.sql("...")`) — ใช้ Query Builder
- [ ] PR มีตัวเลข "ก่อน/หลัง" (จำนวน query จาก output ของ test)
- [ ] อธิบายใน PR ว่าทำไม index บน `machine` ของ Work Order (ดู `search_index` ใน JSON) ช่วย query นี้

## Test scenarios

| # | Scenario | ผลที่ต้องได้ |
| --- | --- | --- |
| 1 | เครื่อง busy (2 Completed + 1 Open), idle (ไม่มีงาน), mixed (1 Completed + 1 Cancelled) | ตัวเลขทุกตัวถูกต้อง (Cancelled ไม่นับ) |
| 2 | รูปแบบผลลัพธ์ | key ครบ 6 ตัว, เรียงตามรหัสเครื่อง |
| 3 | ไม่ส่ง location | ได้เครื่องทั้งหมด |
| 4 | จำนวน query (3 เครื่อง) | ≤ 3 |
| 5 | จำนวน query (8 เครื่อง) | ≤ 3 (ไม่โตตามจำนวนเครื่อง) |

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex17_optimize_query
```
