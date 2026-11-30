# EX12 — Script Report "Spare Part Usage"

| | |
| --- | --- |
| ระดับ | ★★ Intermediate |
| บทเรียน | [Lesson 11 — Reports and Testing](../lesson_11.md) |
| เวลาโดยประมาณ | 2–3 ชั่วโมง |
| Branch ที่แนะนำ | `feature/ex12-spare-part-usage-report` |
| Exercise test | `factory_training.exercises.tests.test_ex12_spare_part_usage_report` |

## โจทย์ (Problem statement)

ฝ่ายจัดซื้ออยากรู้ว่า **อะไหล่ตัวไหนถูกใช้มากที่สุด** และใช้ไปเป็นมูลค่าเท่าไร เพื่อวางแผนสั่งซื้อล่วงหน้า
ตอนนี้ข้อมูลกระจายอยู่ใน child table `parts` ของ Maintenance Work Order แต่ละใบ ต้องเปิดดูทีละใบ

ให้สร้าง **Script Report** ชื่อ `Spare Part Usage` ที่สรุปการใช้อะไหล่ **ต่อ 1 รหัสอะไหล่**
จาก Work Order ที่ **ปิดงานแล้ว (Completed)** ในช่วงวันที่ที่เลือก

## Requirements

1. Report เป็น **standard Script Report** ในโมดูล `Maintenance Management`
   - ชื่อ (`report_name`/`name`): `Spare Part Usage`
   - `ref_doctype`: `Maintenance Work Order`
   - Roles: `Maintenance Manager`, `Maintenance Auditor`, `System Manager` (ช่างและผู้แจ้งปัญหาไม่เห็น report นี้)
   - ไฟล์อยู่ในโฟลเดอร์ `factory_training/maintenance_management/report/spare_part_usage/`
2. Filters (ใน `.js`):
   - `from_date`, `to_date` (Date) — กรองด้วย **วันที่ปิดงาน** (`actual_end_date` ของ Work Order) โดย **รวมทั้งวัน `to_date`**
   - `spare_part` (Link → Spare Part) ไม่บังคับ
3. นับเฉพาะ Work Order ที่ `docstatus = 1` (Completed) — งานที่ยังไม่เสร็จหรือถูกยกเลิกไม่นับ
4. Columns (ใช้ `fieldname` ตามนี้ทุกตัว เพราะ test ตรวจชื่อ):

   | fieldname | label | fieldtype |
   | --- | --- | --- |
   | `spare_part` | Spare Part | Link → Spare Part |
   | `part_name` | Part Name | Data |
   | `unit_of_measure` | UOM | Data |
   | `total_quantity` | Total Quantity | Float |
   | `total_amount` | Total Amount | Currency |
   | `work_orders` | Work Orders | Int (จำนวน Work Order ที่ใช้อะไหล่นี้ ไม่นับซ้ำ) |

5. เรียงตาม `total_amount` มาก → น้อย
6. มี chart แบบ `bar` แสดง top 10 อะไหล่ตามมูลค่า
7. การรวมยอด (SUM/COUNT) ต้องทำ **ในฐานข้อมูล** (GROUP BY) ไม่ใช่ loop รวมใน Python

## พฤติกรรมที่คาดหวัง (Expected behavior)

- Work Order A ใช้ `BRG-6205` 2 ชิ้น, Work Order B ใช้ `BRG-6205` 3 ชิ้นและ `BLT-A42` 1 เส้น (ทั้งสองใบ Completed)
  → แถว `BRG-6205`: total_quantity 5, total_amount = 5 × unit_cost, work_orders 2
  → แถว `BLT-A42`: total_quantity 1, work_orders 1
- อะไหล่ที่อยู่ใน Work Order ที่ยัง In Progress ไม่ปรากฏ
- Work Order ที่ปิดงานวันนี้ปรากฏเมื่อเลือก `from_date = to_date = วันนี้`
- ผู้ใช้ role Maintenance Technician เปิด report → ได้ `PermissionError`

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- ตัวอย่าง Script Report ที่ทำงานแล้ว: [`maintenance_cost_by_machine`](../../../factory_training/maintenance_management/report/maintenance_cost_by_machine/)
  และ [`work_order_status_report`](../../../factory_training/maintenance_management/report/work_order_status_report/)
- Query Builder ตัวอย่าง JOIN + GROUP BY: [`queries/maintenance_queries.py`](../../../factory_training/maintenance_management/queries/maintenance_queries.py)
  (`get_cost_by_machine`, `get_machine_history`, `datetime_range_filter`)
- ข้อมูลอะไหล่ใน Work Order: child DocType [`maintenance_work_order_part.json`](../../../factory_training/maintenance_management/doctype/maintenance_work_order_part/maintenance_work_order_part.json)
- Exercise test: [`test_ex12_spare_part_usage_report.py`](../../../factory_training/exercises/tests/test_ex12_spare_part_usage_report.py)

## Hints (เปิดดูทีละข้อเมื่อติด)

<details><summary>Hint 1 — จะสร้างไฟล์ report อย่างไร</summary>

วิธีที่ง่ายที่สุดคือสร้างใน Desk (developer mode): `/app/report/new` → Report Type = Script Report,
Is Standard = Yes, Module = Maintenance Management, Ref DocType = Maintenance Work Order แล้ว Save
Frappe จะสร้างโฟลเดอร์ `report/spare_part_usage/` พร้อมไฟล์ `.json`, `.py`, `.js` ให้
อย่าลืมเพิ่ม Roles ในแท็บ Roles ก่อน Save
</details>

<details><summary>Hint 2 — ข้อมูลอยู่ในตารางไหน</summary>

แถวอะไหล่อยู่ในตาราง `tabMaintenance Work Order Part` เชื่อมกับใบงานด้วย `parent` (= ชื่อ Work Order)
และ `parenttype` (= "Maintenance Work Order") ส่วน `docstatus` และ `actual_end_date` อยู่ที่ตารางใบงาน
ดังนั้นต้อง JOIN สองตารางนี้ (และ JOIN `Spare Part` ถ้าต้องการ `part_name`/`unit_of_measure` ล่าสุดจาก master)
</details>

<details><summary>Hint 3 — นับ Work Order แบบไม่ซ้ำ</summary>

ใน Query Builder ใช้ `Count(WorkOrder.name).distinct()` (จาก `frappe.query_builder.functions`)
และ `Sum(Part.quantity)`, `Sum(Part.amount)` แล้ว `.groupby(...)` ด้วยคอลัมน์ที่ไม่ใช่ aggregate ทุกคอลัมน์
</details>

<details><summary>Hint 4 — วันที่สิ้นสุดต้องรวมทั้งวัน</summary>

`actual_end_date` เป็น **Datetime** ถ้าเขียนว่า `<= "2026-11-30"` จะได้แค่ถึง 00:00:00 ของวันนั้น
ดูวิธีแก้ใน `datetime_range_filter()` แล้วนำแนวคิดเดียวกันมาใช้กับ Query Builder
</details>

<details><summary>Hint 5 — permission</summary>

Query Builder (`frappe.qb.from_`) ไม่ใส่ permission ให้ ข้อนี้กำหนด Roles ของ report ให้เฉพาะคนที่เห็นข้อมูลทั้งหมดได้อยู่แล้ว
ลองคิดว่าถ้าวันหนึ่งต้องเปิดให้ช่างใช้ report นี้ จะต้องเปลี่ยนอะไร (เขียนคำตอบใน PR description)
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] Exercise test `test_ex12_spare_part_usage_report` ผ่านทั้งหมด (หลัง `bench migrate`)
- [ ] Baseline suite ยังผ่าน: `bench --site ft-test.localhost run-tests --app factory_training`
- [ ] รวมยอดด้วย SQL GROUP BY ไม่มี query ใน loop
- [ ] เปิด report ใน Desk ได้ (`/app/query-report/Spare Part Usage`) filter ทำงาน มี chart
- [ ] `ruff check factory_training` ผ่าน
- [ ] PR อธิบายว่า report นี้ไม่ใช้ row-level permission เพราะอะไร

## Test scenarios

| # | Scenario | ผลที่ต้องได้ |
| --- | --- | --- |
| 1 | Report เป็น Script Report มาตรฐาน ref_doctype ถูกต้อง | ผ่าน `test_report_is_a_standard_script_report` |
| 2 | มี columns ครบตาม fieldname | ผ่าน `test_columns_use_the_documented_fieldnames` |
| 3 | รวมยอดจาก 2 ใบงาน Completed ถูกต้อง | quantity/amount/work_orders ตรงตามคำนวณ |
| 4 | ใบงาน In Progress | อะไหล่ในใบนั้นไม่ถูกนับ |
| 5 | เรียงลำดับ | total_amount มาก → น้อย |
| 6 | filter `spare_part` | เหลือเฉพาะอะไหล่ที่เลือก |
| 7 | ช่วงวันที่ในอดีต / วันนี้ | อดีตไม่มีข้อมูลวันนี้, วันนี้ถึงวันนี้มีข้อมูล |
| 8 | chart | `result["chart"]["type"] == "bar"` |
| 9 | ช่างเปิด report | `frappe.PermissionError` |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex12_spare_part_usage_report
```
