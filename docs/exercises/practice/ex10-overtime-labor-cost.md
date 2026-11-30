# EX10 — ค่าแรงล่วงเวลา (Overtime) ในการคำนวณต้นทุน

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Intermediate | [Lesson 07](../lesson_07.md) | 1 ชั่วโมง | `feature/overtime-labor-cost` |

## โจทย์ (Problem Statement)

งานซ่อมเร่งด่วนมักทำนอกเวลางาน ฝ่ายบัญชีจ่ายค่าล่วงเวลา **1.5 เท่า** ของ labor rate
แต่ระบบปัจจุบันคิดค่าแรงจาก `labor_hours × labor_rate` อย่างเดียว ทำให้ต้นทุนซ่อมต่ำกว่าความจริง

## ข้อกำหนด (Requirements)

1. เพิ่ม field `overtime_hours` ใน **Maintenance Work Order**
   - ชนิด **Float**, default 0, **Non Negative**, วางถัดจาก Labor Hours
   - ช่าง (Maintenance Technician) ต้องบันทึกได้ → **ไม่ตั้ง permlevel**
2. ใน `services/maintenance_cost_service.py`
   - เพิ่มค่าคงที่ `OVERTIME_MULTIPLIER = 1.5`
   - สูตรใหม่: `total_labor_cost = (labor_hours + overtime_hours × OVERTIME_MULTIPLIER) × labor_rate`
   - `total_cost` ยังเท่ากับ `total_labor_cost + total_parts_cost`
3. ห้ามคำนวณซ้ำที่อื่น (controller, API, report) — ทุกที่ใช้ `calculate_maintenance_cost()` ตัวเดียว
4. ค่าติดลบต้องถูกปฏิเสธ (ใช้ความสามารถของ Framework)

## พฤติกรรมที่คาดหวัง (Expected Behavior)

| labor_hours | overtime_hours | labor_rate | total_labor_cost |
|---|---|---|---|
| 2 | 0 | 300 | 600 |
| 2 | 1 | 300 | 1,050 |
| 1 | 2 | 200 | 800 |

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- [`maintenance_cost_service.py`](../../../factory_training/maintenance_management/services/maintenance_cost_service.py)
- [`maintenance_work_order.json`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.json)
- [`test_maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/test_maintenance_work_order.py) — test เดิมเรื่องต้นทุน (ต้องยังผ่าน)
- exercise test: [`test_ex10_overtime_cost.py`](../../../factory_training/exercises/tests/test_ex10_overtime_cost.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — Non Negative ไม่ต้องเขียน Python</summary>

ติ๊ก "Non Negative" ใน DocType แล้ว Frappe จะ raise `frappe.NonNegativeError` ให้เอง
</details>

<details><summary>คำใบ้ 2 — เอกสารที่ยังไม่บันทึก</summary>

`calculate_maintenance_cost()` ต้องทำงานกับเอกสารที่ยังไม่ insert ด้วย (`frappe.get_doc({...})`) — ใช้ `flt()` กับค่าที่อาจเป็น None
</details>

<details><summary>คำใบ้ 3 — Desk preview</summary>

ฟอร์ม Desk มี `calculate_preview()` ใน `maintenance_work_order.js` สำหรับแสดงผลทันที (ไม่บังคับในแบบฝึกหัดนี้ แต่ถ้าแก้ อย่าลืมว่า server คือแหล่งความจริง)
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] สูตรอยู่ที่เดียว และใช้ค่าคงที่แทน magic number
- [ ] Technician บันทึก overtime ได้, ค่าติดลบถูกปฏิเสธ
- [ ] exercise test `test_ex10_overtime_cost` ผ่าน และ baseline tests ยังผ่าน (รวม `test_costs_are_calculated_from_labor_and_parts`)

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | field Float, non negative, permlevel 0 และ `OVERTIME_MULTIPLIER == 1.5` | ผ่าน |
| 2 | 2 ชม. + OT 1 ชม. × 300 + อะไหล่ 100 | labor 1,050 / total 1,150 |
| 3 | ไม่มี OT | สูตรเดิม (600) |
| 4 | เอกสารยังไม่บันทึก | คำนวณได้ (800) |
| 5 | OT ติดลบ | `frappe.ValidationError` |
| 6 | ช่างบันทึก OT แล้วปิดงาน | ต้นทุนรวม OT |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex10_overtime_cost
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
