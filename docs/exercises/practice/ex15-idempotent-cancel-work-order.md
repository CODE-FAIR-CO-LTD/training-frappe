# EX15 — API ยกเลิก Work Order แบบ Idempotent

| | |
| --- | --- |
| ระดับ | ★★★ Advanced |
| บทเรียน | [Lesson 05 — Creating Custom APIs](../lesson_05.md) (และ Lesson 07–08) |
| เวลาโดยประมาณ | 2–3 ชั่วโมง |
| Branch ที่แนะนำ | `feature/ex15-cancel-work-order-api` |
| Exercise test | `factory_training.exercises.tests.test_ex15_cancel_work_order` |

## โจทย์ (Problem statement)

ตอนนี้การยกเลิก Work Order ที่ปิดงานแล้วทำได้เฉพาะใน Desk: กรอก Cancellation Reason → กด Update →
กด Actions → Cancel (3 ขั้นตอน) ทีม frontend ต้องการ **API เดียว** สำหรับปุ่ม "ยกเลิกใบงาน" ในแอป Vue

ปัญหาที่ต้องคิด: ผู้ใช้กดปุ่มซ้ำ (double-click) หรือเครือข่าย retry request เดิม
API ต้อง **idempotent** — เรียกซ้ำกี่ครั้งก็ได้ผลเหมือนเรียกครั้งเดียว และไม่ error เพราะ "ยกเลิกไปแล้ว"

## Requirements

1. **Service** ใน [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py):
   `cancel_work_order(work_order_name: str, reason: str) -> Document`
2. **API** ใน [`api/maintenance_work_order.py`](../../../factory_training/api/maintenance_work_order.py):
   `cancel_work_order(work_order: str, reason: str) -> dict`
   - `@frappe.whitelist(methods=["POST"])` (เปลี่ยนข้อมูล → POST เท่านั้น)
   - เป็น thin handler: เรียก service 1 ครั้ง แล้วคืน `work_order_response(doc, changed=...)`
     (`changed` = `True` เมื่อครั้งนี้ยกเลิกจริง, `False` เมื่อยกเลิกไว้แล้ว)
3. กฎของ service
   - ต้องมีสิทธิ์ **`cancel`** บนใบงาน (Maintenance Manager) — ตรวจ **ก่อน** shortcut แบบ idempotent
     (ช่างเรียกกับใบที่ยกเลิกแล้ว ต้องได้ `PermissionError` ไม่ใช่ `changed: false`)
   - ถ้าใบงานเป็น Cancelled อยู่แล้ว → คืนใบงานโดย **ไม่เขียนอะไรเลย** (reason ใหม่ไม่ทับของเดิม, `modified` ไม่เปลี่ยน)
   - ยกเลิกได้เฉพาะใบที่ **Completed** — สถานะอื่นให้ `InvalidStatusTransitionError`
     (ใบ Draft/Open ที่ยังไม่เริ่มงาน ให้ลบแทน — ใส่ไว้ในข้อความ error)
   - เหตุผล (`reason`) ว่างหรือมีแต่ช่องว่าง → `frappe.ValidationError` และไม่มีอะไรถูกบันทึก
   - ใช้ **Workflow action "Cancel"** (`apply_workflow`) เพื่อให้ role ของ workflow, comment และ docstatus ทำงานตามปกติ
   - ทั้งหมดต้อง **all-or-nothing** (ใช้ `@atomic` ที่มีอยู่แล้ว)
4. ไม่เขียนกฎซ้ำกับ controller: `before_cancel()` บังคับ reason อยู่แล้ว และ `on_cancel()` คำนวณวันซ่อมล่าสุดของเครื่องใหม่อยู่แล้ว

## พฤติกรรมที่คาดหวัง (Expected behavior)

```bash
curl -X POST http://factory-training.localhost/api/method/factory_training.api.maintenance_work_order.cancel_work_order \
  -H "Content-Type: application/json" -b cookies.txt \
  -d '{"work_order": "MWO-2026-00001", "reason": "Recorded on the wrong machine."}'
```

ครั้งแรก:

```json
{"message": {"name": "MWO-2026-00001", "status": "Cancelled", "docstatus": 2, "changed": true, "...": "..."}}
```

ครั้งที่สอง (request เดิมซ้ำ): `"status": "Cancelled", "changed": false` — ไม่ error

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py)
  — ดู `approve_maintenance_request()` (idempotent), `_get_for_action()`, `_ensure_status()`, `_save_field_if_given()`, `@atomic`
- [`api/maintenance_work_order.py`](../../../factory_training/api/maintenance_work_order.py) และ [`api/_responses.py`](../../../factory_training/api/_responses.py)
- [`maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) — `before_cancel`, `on_cancel`
- Workflow: [`fixtures/workflow.json`](../../../factory_training/fixtures/workflow.json) (transition Completed → Cancelled)
- Exercise test: [`test_ex15_cancel_work_order.py`](../../../factory_training/exercises/tests/test_ex15_cancel_work_order.py)

## Hints

<details><summary>Hint 1 — ลำดับการตรวจ</summary>

1) โหลด + ตรวจสิทธิ์ → 2) ถ้า Cancelled แล้ว return → 3) ตรวจว่าเป็น Completed → 4) บันทึก reason → 5) workflow Cancel
ทำไมข้อ 1 ต้องมาก่อนข้อ 2? ลองนึกถึงผู้ใช้ที่ไม่มีสิทธิ์แต่ได้คำตอบ "changed: false" — เขาเพิ่งรู้ข้อมูลที่ไม่ควรรู้
</details>

<details><summary>Hint 2 — บันทึก reason ใน document ที่ submit แล้ว</summary>

`cancellation_reason` มี "Allow on Submit" จึง `save()` ได้แม้ docstatus = 1 (Frappe เรียกการ save นี้ว่า update after submit)
และต้อง save ก่อน `apply_workflow()` เพราะ `apply_workflow()` โหลด document จากฐานข้อมูลใหม่ — ค่าที่ยังไม่ save จะหาย
</details>

<details><summary>Hint 3 — reason ว่าง</summary>

controller ตรวจ reason ใน `before_cancel()` อยู่แล้ว ถ้า service save reason ที่เป็นช่องว่างก่อน แล้ว workflow ล้มเหลว
`@atomic` จะ rollback การ save นั้นให้ — ไม่ต้องเขียนการตรวจซ้ำ แต่ต้องแน่ใจว่าไม่มีอะไรค้าง (test ตรวจ)
</details>

<details><summary>Hint 4 — changed flag</summary>

ดูวิธีที่ `approve_request()` ใน [`api/maintenance_request.py`](../../../factory_training/api/maintenance_request.py) คำนวณ `changed`
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] Exercise test `test_ex15_cancel_work_order` ผ่าน
- [ ] Baseline suite ยังผ่าน
- [ ] API handler สั้น (ไม่มี business rule ใน API)
- [ ] ทดสอบด้วย curl/Postman จริง 2 ครั้งติดกัน และแปะผลใน PR
- [ ] อัปเดต [`docs/API_DOCUMENTATION.md`](../../API_DOCUMENTATION.md) ใน PR ของคุณ (ตัวอย่าง request/response)

## Test scenarios

| # | Scenario | ผลที่ต้องได้ |
| --- | --- | --- |
| 1 | HTTP method | `["POST"]`, Guest เรียกไม่ได้ |
| 2 | service มีอยู่ | `maintenance_service.cancel_work_order` callable |
| 3 | Manager ยกเลิกใบ Completed | `changed: true`, Cancelled, docstatus 2, reason ถูกบันทึก, `last_maintenance_date` ของเครื่องถูกคำนวณใหม่ |
| 4 | เรียกซ้ำ (reason ใหม่) | `changed: false`, reason/modified ไม่เปลี่ยน |
| 5 | reason ว่าง / ช่องว่าง | ValidationError, ใบยังเป็น Completed, reason ไม่ถูกบันทึก |
| 6 | ใบ Open | `InvalidStatusTransitionError` |
| 7 | ช่างเรียก | `PermissionError` |
| 8 | ช่างเรียกกับใบที่ยกเลิกแล้ว | `PermissionError` (ตรวจสิทธิ์ก่อน idempotency) |
| 9 | ชื่อใบงานไม่มีจริง | `DoesNotExistError` |

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex15_cancel_work_order
```
