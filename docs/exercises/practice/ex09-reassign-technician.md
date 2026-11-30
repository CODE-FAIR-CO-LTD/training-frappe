# EX09 — เปลี่ยนช่างระหว่างทำงาน (Reassign Technician)

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Intermediate | [Lesson 07](../lesson_07.md) | 2 ชั่วโมง | `feature/reassign-technician` |

## โจทย์ (Problem Statement)

ช่างอนันต์ป่วยกลางกะ ขณะที่ Work Order ของเขายังเป็น **In Progress** — `assign_technician()` ที่มีอยู่ทำงานเฉพาะ Draft/Open
Manager ต้องการ **ส่งต่องาน** ให้ช่างคนอื่นโดย:
- ระบุเหตุผลเสมอ (ใช้ตรวจสอบย้อนหลัง)
- ช่างคนใหม่ได้รับ notification
- งานไม่ต้องเริ่มใหม่ (สถานะและเวลาเริ่มงานเดิมยังอยู่)

## ข้อกำหนด (Requirements)

1. **Service** ใน `services/maintenance_service.py`
   ```python
   reassign_technician(work_order_name: str, technician: str, reason: str) -> Document
   ```
2. **API** ใน `factory_training/api/maintenance_work_order.py`
   ```python
   @frappe.whitelist(methods=["POST"])
   def reassign_technician(work_order: str, technician: str, reason: str) -> dict
   ```
   คืนค่ารูปแบบเดียวกับ API อื่นของ Work Order (`work_order_response`) รวม `"changed"`
3. กฎ:
   - ใช้ได้เฉพาะสถานะ **Open** หรือ **In Progress** → อื่น ๆ raise `InvalidStatusTransitionError`
     (Draft ให้ใช้ `assign_technician` เพราะต้อง Release ด้วย)
   - `reason` ต้องไม่ว่าง (ช่องว่างล้วนก็ไม่ได้) → `frappe.ValidationError`
   - เฉพาะผู้มีสิทธิ์แก้ field permlevel 1 `assigned_technician` (Manager) → อื่น ๆ `frappe.PermissionError`
   - ช่างใหม่ต้องเป็นช่างที่ถูกต้อง → controller เดิมจะ raise `InvalidTechnicianError` ให้เอง (อย่าเขียนกฎซ้ำ)
   - สถานะและ `actual_start_date` **ไม่เปลี่ยน**
   - เพิ่ม **Comment** ชนิด `"Info"` บน Work Order ระบุ ช่างเดิม → ช่างใหม่ และเหตุผล
   - แจ้งเตือนช่างใหม่ผ่าน `notify_technician_assignment` แบบ `enqueue_after_commit=True` — ต้องทำงานทั้งงานที่ Open และ In Progress
   - ส่งช่างคนเดิม → ไม่ทำอะไร (ไม่มี comment, `"changed": false`) — idempotent
   - ทั้ง action ต้อง all-or-nothing (ใช้ `@atomic` ที่มีอยู่)

## พฤติกรรมที่คาดหวัง (Expected Behavior)

```bash
curl -s -X POST -b cookies.txt -H "Content-Type: application/json" \
  -H "X-Frappe-CSRF-Token: <token>" \
  -d '{"work_order": "MWO-2026-00003", "technician": "ft.tech1@example.com", "reason": "Malee is on sick leave"}' \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_work_order.reassign_technician
# {"message": {"name": "MWO-2026-00003", "status": "In Progress", "assigned_technician": "ft.tech1@example.com", "changed": true, ...}}
```

Timeline ของ Work Order แสดง: "Technician changed from ft.tech2@example.com to ft.tech1@example.com. Reason: Malee is on sick leave"
และ ft.tech2 จะเปิด Work Order นี้ไม่ได้อีก (row-level permission)

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py) — `assign_technician()`, `@atomic`, `_get_for_action()`
- [`api/maintenance_work_order.py`](../../../factory_training/api/maintenance_work_order.py)
- [`maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) — `on_update()` (ส่ง notification), `validate_assigned_technician()`
- exercise test: [`test_ex09_reassign_technician.py`](../../../factory_training/exercises/tests/test_ex09_reassign_technician.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — notification ไม่ถูกส่งตอน In Progress</summary>

ดูเงื่อนไขใน `on_update()` ของ Work Order ตอนนี้ส่งเฉพาะ `status == Open` — การ "ย้ายงาน" เป็นเหตุการณ์ของเอกสาร
จึงควรแก้ที่ controller (ทุกช่องทางได้ประโยชน์) ไม่ใช่ enqueue เพิ่มใน service
</details>

<details><summary>คำใบ้ 2 — comment</summary>

`doc.add_comment("Info", text)` สร้าง Comment ที่แสดงใน timeline ของเอกสาร
</details>

<details><summary>คำใบ้ 3 — ลำดับการตรวจ</summary>

ตรวจ permission ก่อน → สถานะ → reason → idempotency แล้วค่อยแก้ข้อมูล เหมือน service อื่นในไฟล์เดียวกัน
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] API บาง: เรียก service เดียว ไม่มี business rule ใน API
- [ ] ไม่ซ้ำกฎ: การตรวจช่างใช้ของ controller
- [ ] notification ถูก enqueue หลัง commit เท่านั้น
- [ ] exercise test `test_ex09_reassign_technician` ผ่าน และ baseline tests ยังผ่าน (โดยเฉพาะ `test_jobs`)

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | Reassign งาน In Progress | ช่างใหม่, status/actual_start_date เดิม |
| 2 | Reassign งาน Open | ช่างใหม่, status Open |
| 3 | Comment | มี 1 รายการ ระบุช่างเดิม ช่างใหม่ และเหตุผล |
| 4 | reason ว่าง / ช่องว่าง | `frappe.ValidationError`, ช่างไม่เปลี่ยน |
| 5 | Technician เรียกเอง | `frappe.PermissionError` |
| 6 | งาน Completed / Draft | `InvalidStatusTransitionError` |
| 7 | ช่างใหม่เป็น Maintenance User | `InvalidTechnicianError` |
| 8 | notification | enqueue 1 ครั้ง, `enqueue_after_commit=True` |
| 9 | สิทธิ์ย้ายไปช่างใหม่ | ช่างเดิมอ่านไม่ได้, ช่างใหม่ปิดงานได้ |
| 10 | ส่งช่างคนเดิม | `"changed": false`, ไม่มี comment |
| 11 | API | POST only, `"changed": true` |

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex09_reassign_technician
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
