# EX05 — Checklist ใน Work Order ด้วย Child Table

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Beginner | [Lesson 02](../lesson_02.md) (+ lifecycle จาก [Lesson 03](../lesson_03.md)) | 1.5–2 ชั่วโมง | `feature/work-order-checklist` |

## โจทย์ (Problem Statement)

ฝ่ายความปลอดภัยกำหนดว่าก่อนปิดงานซ่อมทุกครั้ง ช่างต้องทำตามขั้นตอนบังคับ เช่น "ตัดไฟและล็อก (Lock-out/Tag-out)"
"ทดสอบเดินเครื่อง 10 นาที" ปัจจุบันจดในกระดาษแล้วหายบ่อย ฝ่ายซ่อมบำรุงจึงต้องการ **Checklist ในใบสั่งงาน**:
Manager ใส่รายการตรวจสอบ ช่างติ๊กเมื่อทำเสร็จ และระบบ **ไม่ยอมให้ปิดงาน** ถ้ารายการบังคับยังไม่ทำ

## ข้อกำหนด (Requirements)

1. สร้าง **Child DocType** (เลือก "Is Child Table") ชื่อ `Maintenance Checklist Item` ใน module Maintenance Management

   | field | ชนิด | หมายเหตุ |
   |---|---|---|
   | `item` | Data | บังคับกรอก |
   | `is_mandatory` | Check | default = 1 |
   | `is_done` | Check | default = 0 |
   | `remarks` | Small Text | |

2. เพิ่ม field ชนิด **Table** ชื่อ `checklist` (options = `Maintenance Checklist Item`) ใน **Maintenance Work Order**
   ใน section ใหม่ "Checklist" (ช่างต้องแก้ไขได้ → อย่าตั้ง permlevel)
3. กฎ: ตอน **Complete** (submit) Work Order ถ้ายังมีรายการที่ `is_mandatory = 1` และ `is_done = 0`
   → ต้องปิดงานไม่ได้ และ raise `IncompleteWorkOrderError`
   (`factory_training.maintenance_management.exceptions`) โดยข้อความระบุชื่อรายการที่ยังค้าง
4. รายการที่ไม่บังคับ (`is_mandatory = 0`) ไม่ขัดขวางการปิดงาน
5. Work Order ที่ไม่มี checklist ต้องปิดงานได้เหมือนเดิม (backward compatible)

## พฤติกรรมที่คาดหวัง (Expected Behavior)

```text
Checklist: [x] Lock out power (บังคับ)   [ ] Test run 10 minutes (บังคับ)   [ ] Take photos (ไม่บังคับ)
ช่างกด Complete → Error: "The work order cannot be completed. Missing: Checklist: Test run 10 minutes"
ช่างติ๊ก Test run แล้วกด Complete → Completed (Take photos ไม่ต้องติ๊ก)
```

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- ตัวอย่าง child table ที่มีอยู่: [`maintenance_work_order_part.json`](../../../factory_training/maintenance_management/doctype/maintenance_work_order_part/maintenance_work_order_part.json)
- [`maintenance_work_order.json`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.json)
- [`maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) — ดู `before_submit()` และ `validate_completion_requirements()`
- exercise test: [`test_ex05_work_order_checklist.py`](../../../factory_training/exercises/tests/test_ex05_work_order_checklist.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — child table ถูกบันทึกอย่างไร?</summary>

แถวของ child table ไม่มี lifecycle ของตัวเอง — ถูกบันทึกพร้อม parent เสมอ (`parent`, `parenttype`, `parentfield`)
ดังนั้นกฎที่เกี่ยวกับ "ทั้งตาราง" ควรอยู่ใน controller ของ **parent**
</details>

<details><summary>คำใบ้ 2 — ตรวจตอนไหน?</summary>

ตอน In Progress ช่างยังทำ checklist ไม่ครบได้ — กฎใช้เฉพาะตอนปิดงาน ซึ่งคือการ submit (docstatus 0 → 1)
มี method ที่รวบรวม "ข้อมูลที่ขาด" ไว้แล้ว ให้ต่อยอดจากตรงนั้น เพื่อให้ผู้ใช้เห็นทุกอย่างที่ขาดในข้อความเดียว
</details>

<details><summary>คำใบ้ 3 — ลองใน console</summary>

```python
doc = frappe.get_doc("Maintenance Work Order", "MWO-2026-00004")
doc.append("checklist", {"item": "Lock out power"})
doc.save()
[(r.item, r.is_mandatory, r.is_done) for r in doc.checklist]
```
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] Child DocType ถูกต้อง (`istable = 1`) และเชื่อมกับ Work Order ด้วย Table field
- [ ] กฎอยู่ใน controller ของ Work Order และทำงานทั้งจากปุ่ม Workflow ใน Desk และจาก API `complete_maintenance`
- [ ] เมื่อปิดงานไม่สำเร็จ ข้อมูลอื่นที่ส่งมาพร้อมกันไม่ถูกบันทึกค้าง (ระบบใช้ `@atomic` ใน service อยู่แล้ว — ตรวจว่ายังทำงาน)
- [ ] exercise test `test_ex05_work_order_checklist` ผ่าน และ baseline tests ยังผ่าน

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | Child DocType + Table field ถูกต้อง | ผ่าน |
| 2 | แถวใหม่ default เป็น บังคับ / ยังไม่ทำ | `is_mandatory=1, is_done=0` |
| 3 | มีรายการบังคับค้าง แล้ว Complete | `IncompleteWorkOrderError` ระบุรายการ, status ยัง In Progress |
| 4 | ค้างเฉพาะรายการไม่บังคับ | Complete ได้ |
| 5 | ช่างติ๊กครบแล้ว Complete | Completed |
| 6 | ไม่มี checklist | Complete ได้ |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex05_work_order_checklist
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
