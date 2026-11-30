# EX15 — เฉลย: API ยกเลิก Work Order แบบ Idempotent

> สำหรับผู้สอนเท่านั้น

## ไฟล์ของเฉลย (แก้ baseline — สร้างด้วย `regenerate_solution_files.py`)

| ไฟล์ | การเปลี่ยนแปลง |
| --- | --- |
| `factory_training/maintenance_management/services/maintenance_service.py` | เพิ่ม `cancel_work_order(work_order_name, reason)` (`@atomic`) |
| `factory_training/api/maintenance_work_order.py` | เพิ่ม `cancel_work_order(work_order, reason)` (`methods=["POST"]`) |

ดู [`changes.diff`](changes.diff)

```bash
cp -R instructor/solutions/ex15/files/. ./
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex15_cancel_work_order
```

## แนวคิดของคำตอบที่ถูก — ลำดับขั้นสำคัญที่สุด

```python
work_order = _get_for_action(MAINTENANCE_WORK_ORDER, work_order_name, "cancel")  # 1. สิทธิ์
if work_order.status == WorkOrderStatus.CANCELLED:                                 # 2. idempotent
    return work_order
if work_order.status != WorkOrderStatus.COMPLETED:                                 # 3. สถานะ
    frappe.throw(..., exc=InvalidStatusTransitionError)
_save_field_if_given(work_order, "cancellation_reason", reason)                    # 4. save ก่อน
work_order = apply_workflow(work_order, WorkOrderAction.CANCEL)                    # 5. workflow
```

1. **ตรวจสิทธิ์ `cancel` ก่อน shortcut** — ถ้าคืน "already cancelled" ก่อนตรวจสิทธิ์ ผู้ไม่มีสิทธิ์จะ (ก) ได้คำตอบ 200
   และ (ข) รู้สถานะของเอกสารที่ไม่ควรรู้ — test `test_permission_is_checked_before_the_idempotency_shortcut`
2. **Idempotent = ไม่เขียนอะไรเลยในครั้งที่สอง** — ไม่ทับ reason เดิม ไม่เปลี่ยน `modified` (ประวัติการตรวจสอบต้องเชื่อถือได้)
3. **ยกเลิกได้เฉพาะ Completed** — workflow ไม่มี transition จากสถานะอื่นไป Cancelled อยู่แล้ว แต่ข้อความของ
   `WorkflowTransitionError` ("Not a valid Workflow Action") ไม่บอกผู้ใช้ว่าควรทำอะไร service จึงให้ error ที่เข้าใจได้และเป็น 409
4. **save reason ก่อน `apply_workflow()`** — `cancellation_reason` เป็น allow-on-submit (update after submit ได้)
   และ `apply_workflow()` โหลด document ใหม่จาก DB ค่าที่ยังไม่ save จะหาย
5. **ใช้ workflow action "Cancel"** ไม่ใช่ `doc.cancel()` ตรง ๆ — ได้การตรวจ role ของ workflow, Comment "Cancelled" ใน timeline
   และ `status` ถูกตั้งก่อน `cancel()` (controller `before_cancel` ก็ตั้งให้อยู่แล้วเป็นชั้นป้องกันที่สอง)
6. **ไม่ตรวจ reason ซ้ำใน service** — `before_cancel()` บังคับอยู่แล้ว; `@atomic` rollback การ save reason ว่างเมื่อ cancel ล้มเหลว
   (test `test_reason_is_required_and_nothing_is_saved_without_it`)
7. **API บาง** — อ่าน status เดิมเพื่อคำนวณ `changed` แล้วเรียก service ครั้งเดียว

## ตัวอย่างคำตอบที่ผิด

### ผิดแบบที่ 1 — idempotency ก่อนสิทธิ์

```python
doc = frappe.get_doc("Maintenance Work Order", name)
if doc.status == "Cancelled":
    return doc
doc.check_permission("cancel")
```

ช่างเรียกกับใบที่ยกเลิกแล้วได้ `changed: false` แทน 403 — ข้อมูลรั่ว และพฤติกรรม API ไม่สม่ำเสมอ

### ผิดแบบที่ 2 — set field แล้ว apply_workflow โดยไม่ save

```python
doc.cancellation_reason = reason
apply_workflow(doc, "Cancel")   # reload จาก DB -> reason หาย -> before_cancel error ทุกครั้ง
```

### ผิดแบบที่ 3 — `frappe.db.set_value` reason แล้ว `doc.cancel()`

```python
frappe.db.set_value("Maintenance Work Order", name, "cancellation_reason", reason)
doc.cancel()
```

ข้ามการตรวจ allow_on_submit/permlevel ของ framework และข้าม workflow role check; ถ้า cancel ล้มเหลว
reason ค้างอยู่ (ไม่มี savepoint) — test ตรวจว่า reason ไม่ถูกบันทึก

### ผิดแบบที่ 4 — `methods` ไม่ระบุ

`@frappe.whitelist()` เฉย ๆ = เรียกด้วย GET ได้ → ลิงก์/รูปภาพใน email สามารถยิง action ได้ (CSRF-style) — test ตรวจ `["POST"]`

## Code review checklist

- [ ] ลำดับ: permission → idempotent → state → save → workflow
- [ ] `@atomic`, ไม่ commit
- [ ] API `methods=["POST"]`, ใช้ `work_order_response`, `changed` ถูกต้อง
- [ ] อัปเดต `docs/API_DOCUMENTATION.md` พร้อมตัวอย่าง curl 2 ครั้งติดกัน

## เกณฑ์ให้คะแนน (10)

| ส่วน | คะแนน |
| --- | --- |
| Exercise test ผ่าน | 4 |
| ลำดับการตรวจ + idempotency ถูกต้อง | 3 |
| ใช้ workflow/atomic ถูกต้อง, ไม่ duplicate กฎของ controller | 2 |
| เอกสาร API / ตัวอย่าง curl | 1 |
