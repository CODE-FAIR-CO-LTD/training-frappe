# EX04 — ช่างประจำหมวดเครื่องจักร (Default Technician)

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Beginner | [Lesson 03](../lesson_03.md) (ใช้ ORM จาก [Lesson 04](../lesson_04.md)) | 1–1.5 ชั่วโมง | `feature/category-default-technician` |

## โจทย์ (Problem Statement)

แต่ละหมวดเครื่องจักรมีช่างที่เชี่ยวชาญเป็นพิเศษ เช่น เครื่อง CNC มักให้คุณอนันต์ซ่อม เครื่องอัดไฮดรอลิกให้คุณมาลี
Maintenance Manager ต้องเลือกช่างคนเดิมซ้ำทุกครั้งที่สร้าง Work Order จึงอยากให้ระบบ **เติมช่างประจำหมวดให้อัตโนมัติ**
แต่ยังเปลี่ยนเป็นคนอื่นได้เมื่อจำเป็น

## ข้อกำหนด (Requirements)

1. เพิ่ม field ใน **Machine Category**: `default_technician` (Link → User, ไม่บังคับ)
2. เมื่อบันทึก Machine Category: ถ้ามี `default_technician` ต้องเป็นผู้ใช้ที่ **enabled** และมี role **Maintenance Technician**
   มิฉะนั้น `frappe.ValidationError` (แนะนำให้ใช้ `InvalidTechnicianError` ที่มีอยู่แล้ว)
3. เมื่อสร้าง **Maintenance Work Order ใหม่** ที่ยังไม่มี `assigned_technician`
   → ระบบใส่ `default_technician` ของหมวดของเครื่องจักรนั้นให้
   - ใช้กับทุกช่องทาง: API `create_work_order`, Desk, Preventive Work Order ที่ไม่มี Request
   - Work Order ยังเป็น **Draft** (การเติมค่า default ไม่ใช่การ Release งาน)
4. ถ้าผู้ใช้เลือกช่างเองแล้ว → **ห้ามเขียนทับ**
5. ถ้าช่างประจำหมวดถูก disable ไปแล้ว → สร้าง Work Order ได้ตามปกติ โดยไม่มีช่าง (ไม่ error)
6. เปลี่ยนช่างประจำหมวดภายหลัง → Work Order ที่มีอยู่แล้ว **ไม่เปลี่ยน**

## พฤติกรรมที่คาดหวัง (Expected Behavior)

```text
Machine Category "CNC Machine"  default_technician = ft.tech1@example.com
Machine CNC-002 (หมวด CNC Machine)
Manager สร้าง Work Order จาก Request ที่อนุมัติแล้ว โดยไม่เลือกช่าง
  → assigned_technician = ft.tech1@example.com, status = Draft
Manager สร้าง Work Order โดยเลือก ft.tech2@example.com
  → assigned_technician = ft.tech2@example.com
```

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- [`machine_category.json`](../../../factory_training/maintenance_management/doctype/machine_category/machine_category.json), [`machine_category.py`](../../../factory_training/maintenance_management/doctype/machine_category/machine_category.py)
- [`maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) — ดู `before_insert()` และ `validate_assigned_technician()`
- [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py) — `create_work_order()`
- exercise test: [`test_ex04_category_default_technician.py`](../../../factory_training/exercises/tests/test_ex04_category_default_technician.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — hook ไหน?</summary>

กฎ "ใช้ค่า default ตอนสร้างครั้งแรกเท่านั้น" เหมาะกับ hook ที่ทำงาน **ครั้งเดียว** ต่อเอกสาร
ลองเทียบ `before_insert()` กับ `validate()` ว่าอันไหนทำงานตอนบันทึกครั้งที่สอง
</details>

<details><summary>คำใบ้ 2 — เครื่องจักรยังว่าง?</summary>

ตอน `before_insert()` field `machine` อาจยังว่าง เพราะ Work Order ดึงเครื่องจักรมาจาก Maintenance Request ภายหลัง
ให้หา machine จาก `maintenance_request` เองด้วย `frappe.db.get_value()` เมื่อจำเป็น
</details>

<details><summary>คำใบ้ 3 — ใช้ซ้ำโค้ดตรวจช่าง</summary>

กฎ "enabled + มี role Maintenance Technician" ต้องใช้ทั้งใน Machine Category และตอนเลือก default — เขียนเป็นฟังก์ชันเดียวแล้วเรียกใช้ 2 ที่
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] field ใหม่สร้างผ่าน DocType (อยู่ใน JSON ของแอป)
- [ ] ไม่เขียนทับช่างที่เลือกเอง และไม่แก้ Work Order เดิม
- [ ] ช่างที่ถูก disable ไม่ทำให้การสร้าง Work Order ล้ม
- [ ] ไม่มีการ query ซ้ำซ้อนเกินจำเป็น (อ่าน machine → category → default technician)
- [ ] exercise test `test_ex04_category_default_technician` ผ่าน และ baseline tests ยังผ่าน

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | field เป็น Link → User | ผ่าน |
| 2 | หมวดมีช่างประจำ, สร้าง WO ไม่เลือกช่าง | ได้ช่างประจำ, status Draft |
| 3 | เลือกช่างเอง | ใช้ช่างที่เลือก |
| 4 | หมวดไม่มีช่างประจำ | WO ไม่มีช่าง |
| 5 | Preventive WO (ไม่มี Request) | ได้ช่างประจำ |
| 6 | ตั้ง default เป็น Maintenance User | `frappe.ValidationError` |
| 7 | ช่างประจำถูก disable แล้วสร้าง WO | สร้างได้, ไม่มีช่าง |
| 8 | เปลี่ยนช่างประจำของหมวด | WO เดิมไม่เปลี่ยน |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex04_category_default_technician
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
