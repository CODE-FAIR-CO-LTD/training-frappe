# EX11 — Workflow: ขอข้อมูลเพิ่มเติม (Request More Info)

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Intermediate | [Lesson 08](../lesson_08.md) | 2 ชั่วโมง | `feature/request-more-info-workflow` |

## โจทย์ (Problem Statement)

Maintenance Manager ได้รับ Request ที่เขียนว่า "เครื่องเสีย" โดยไม่บอกอาการ ตอนนี้มีทางเลือกแค่ Approve หรือ Reject
ซึ่ง Reject แล้วเอกสารถูก submit (ล็อก) ผู้แจ้งต้องสร้างใหม่ทั้งหมด
ผู้จัดการต้องการปุ่ม **Request More Info** ที่ส่ง Request กลับไปเป็น Draft พร้อมคำถาม ให้ผู้แจ้งแก้แล้วส่งใหม่

## ข้อกำหนด (Requirements)

1. **Workflow Action Master** ใหม่: `Request More Info` (ใน fixture `factory_training/fixtures/workflow_action_master.json`)
2. **Transition** ใหม่ใน `Maintenance Request Workflow` (fixture `factory_training/fixtures/workflow.json`):

   | State | Action | Next State | Allowed |
   |---|---|---|---|
   | Open | Request More Info | Draft | Maintenance Manager |

3. เพิ่มชื่อ action ใน filter ของ `fixtures` ใน `hooks.py` (เพื่อให้ `bench export-fixtures` export ได้ครบ)
4. Controller (`maintenance_request.py`):
   - `ALLOWED_TRANSITIONS`: อนุญาต Open → Draft
   - Open → Draft ต้องมี `review_comment` (ไม่ว่าง) มิฉะนั้น `frappe.ValidationError` — ต้องทำงานกับปุ่มใน Desk ด้วย
5. Service + API:
   ```python
   maintenance_service.request_more_info(request_name: str, review_comment: str) -> Document
   # factory_training/api/maintenance_request.py
   @frappe.whitelist(methods=["POST"])
   def request_more_info(request: str, review_comment: str) -> dict   # ใช้ request_response()
   ```
   - สิทธิ์เดียวกับ approve/reject (ต้องมี submit permission → Manager) มิฉะนั้น `frappe.PermissionError`
   - ใช้ได้เฉพาะ Request ที่ **Open** → อื่น ๆ `InvalidStatusTransitionError`; ถ้าเป็น Draft อยู่แล้ว คืนเอกสารเดิม (idempotent)
6. หลังส่งกลับ: status Draft, docstatus 0, `reviewed_by` ยังว่าง; ผู้แจ้งแก้รายละเอียดและกด **Send for Review** ได้อีกครั้ง

## พฤติกรรมที่คาดหวัง (Expected Behavior)

```mermaid
stateDiagram-v2
    Draft --> Open: Send for Review (User/Manager)
    Open --> Approved: Approve (Manager)
    Open --> Rejected: Reject (Manager)
    Open --> Draft: Request More Info (Manager, ต้องมี Review Comment)
    Approved --> Cancelled: Cancel (Manager)
```

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- [`fixtures/workflow.json`](../../../factory_training/fixtures/workflow.json), [`fixtures/workflow_action_master.json`](../../../factory_training/fixtures/workflow_action_master.json)
- [`hooks.py`](../../../factory_training/hooks.py) — `fixtures`
- [`maintenance_request.py`](../../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py) — `ALLOWED_TRANSITIONS`, `validate_status_change()`
- [`constants.py`](../../../factory_training/maintenance_management/constants.py) — `RequestAction`
- [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py), [`api/maintenance_request.py`](../../../factory_training/api/maintenance_request.py)
- [`docs/WORKFLOW_GUIDE.md`](../../WORKFLOW_GUIDE.md)
- exercise test: [`test_ex11_request_more_info.py`](../../../factory_training/exercises/tests/test_ex11_request_more_info.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — แก้ Workflow ใน Desk หรือใน JSON?</summary>

แก้ใน Desk (Workflow "Maintenance Request Workflow") แล้วรัน
`bench --site factory-training.localhost export-fixtures --app factory_training` เพื่อเขียนกลับลง `fixtures/*.json`
ห้ามแก้ใน Desk อย่างเดียว: fixtures จะถูก import ทับทุกครั้งที่ `bench migrate`
</details>

<details><summary>คำใบ้ 2 — ทำไมต้องแก้ทั้ง Workflow และ controller?</summary>

Workflow ตัดสิน **ใคร** กดปุ่มอะไรได้ ส่วน `ALLOWED_TRANSITIONS` ใน controller ตัดสินว่า **อะไรเป็นไปได้** ทางธุรกิจ
ถ้าแก้แค่ Workflow controller จะปฏิเสธ Open → Draft ด้วย `InvalidStatusTransitionError`
</details>

<details><summary>คำใบ้ 3 — apply_workflow โหลดเอกสารใหม่</summary>

`apply_workflow()` อ่านเอกสารจากฐานข้อมูลก่อนเปลี่ยนสถานะ ถ้า set `review_comment` ไว้ใน memory โดยไม่ save ค่าจะหาย —
ดูว่า `approve_maintenance_request()` จัดการเรื่องนี้อย่างไร
</details>

<details><summary>คำใบ้ 4 — test ยังไม่เห็น action ใหม่</summary>

fixtures ถูก import ตอน `bench --site ft-test.localhost migrate` — รัน migrate ก่อน test
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] Workflow config อยู่ใน fixtures ของแอป (ไม่ใช่แก้ใน Desk อย่างเดียว)
- [ ] กฎ "ต้องมี comment" อยู่ใน controller จึงใช้ได้กับปุ่ม Desk และ API
- [ ] ผู้แจ้งส่งกลับมาได้ และ workflow เดิม (Approve/Reject/Cancel) ยังทำงาน
- [ ] อัปเดตแผนภาพใน PR description
- [ ] exercise test `test_ex11_request_more_info` ผ่าน และ baseline tests ยังผ่าน (โดยเฉพาะ `test_workflow`)

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | Workflow มี transition Open → Draft สำหรับ Manager | ผ่าน |
| 2 | Manager ส่งกลับพร้อม comment | Draft, docstatus 0, comment ถูกเก็บ |
| 3 | comment ว่าง (ผ่าน service) | `frappe.ValidationError`, ยัง Open |
| 4 | กดปุ่ม workflow โดยไม่มี comment | controller ปฏิเสธ (`frappe.ValidationError`) |
| 5 | ผู้แจ้งแก้แล้ว Send for Review | Open อีกครั้ง |
| 6 | ผู้แจ้งพยายามใช้ action นี้ | `WorkflowTransitionError` / `PermissionError` |
| 7 | Request ที่ Approved | `InvalidStatusTransitionError` |
| 8 | Request ที่เป็น Draft อยู่แล้ว | คืนค่าเดิม |
| 9 | API | POST only, `status = Draft`, `changed = true` |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex11_request_more_info
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
