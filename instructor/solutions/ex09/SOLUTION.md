# EX09 — เฉลย: Reassign Technician (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: `maintenance_service.py`, `api/maintenance_work_order.py`, `maintenance_work_order.py` และ `solution.patch`
— สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex09`

## แนวทางที่ถูกต้อง

**Service** (`@atomic`, ลำดับ: permission → สถานะ → input → idempotency → เปลี่ยนข้อมูล):

```python
@atomic
def reassign_technician(work_order_name: str, technician: str, reason: str) -> Document:
	work_order = _get_for_action(MAINTENANCE_WORK_ORDER, work_order_name, "write")
	if not work_order.has_permlevel_access_to("assigned_technician", permission_type="write"):
		frappe.throw(_("Only a Maintenance Manager can reassign technicians."), frappe.PermissionError)
	if work_order.status not in (WorkOrderStatus.OPEN, WorkOrderStatus.IN_PROGRESS):
		frappe.throw(..., exc=InvalidStatusTransitionError)
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Please give a reason for the reassignment."), frappe.ValidationError)

	previous = work_order.assigned_technician
	if previous == technician:
		return work_order  # idempotent

	work_order.assigned_technician = technician
	work_order.save()  # controller validates the technician + queues the notification
	work_order.add_comment("Info", _("Technician changed from {0} to {1}. Reason: {2}").format(previous, technician, reason))
	return work_order
```

**API** (บาง): อ่านค่าเดิม → เรียก service → `work_order_response(doc, changed=...)`

**Controller** `on_update()` — notification เป็นผลของ "เหตุการณ์ของเอกสาร" จึงแก้เงื่อนไขที่ controller:

```python
		released = self.status == WorkOrderStatus.OPEN and self.has_value_changed("status")
		reassigned = self.status in (WorkOrderStatus.OPEN, WorkOrderStatus.IN_PROGRESS) and self.has_value_changed(
			"assigned_technician"
		)
		if self.assigned_technician and (released or reassigned):
			frappe.enqueue(..., enqueue_after_commit=True, work_order_name=self.name, assigned_by=frappe.session.user)
```

## ทำไมจึงถูกต้อง (WHY)

- **ตรวจ permission ก่อน idempotency** — ผู้ไม่มีสิทธิ์ต้องได้ 403 เสมอ แม้ค่าจะเหมือนเดิม (เหมือน `approve_maintenance_request`)
- **ตรวจ permlevel ชัดเจน** — ถ้าไม่ตรวจ technician จะ "สำเร็จ" แต่ Frappe reset `assigned_technician` เงียบ ๆ (permlevel 1)
  ผู้ใช้คิดว่าโอนงานแล้วแต่ไม่ได้โอน
- **ไม่ซ้ำกฎการตรวจช่าง** — `validate_assigned_technician()` ใน controller ทำงานเมื่อ save อยู่แล้ว (single source of truth)
- **Notification อยู่ใน controller** → ใครเปลี่ยนช่างผ่าน Desk ก็ได้ notification ด้วย (ไม่ใช่เฉพาะผ่าน service)
  และ `enqueue_after_commit=True` → ไม่แจ้งเตือนถ้า transaction ถูก rollback
- **Comment ชนิด Info** แสดงใน timeline = audit trail ที่ผู้ใช้เห็น (Version log เก็บว่าค่าเปลี่ยน แต่ไม่เก็บ "เหตุผล")
- **`@atomic`** — save สำเร็จแต่ add_comment ล้ม (หรือกลับกัน) จะไม่ค้างครึ่งเดียว

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — แก้ด้วย `db_set` เพื่อเลี่ยง validation**
```python
	frappe.db.set_value("Maintenance Work Order", name, "assigned_technician", technician)
```
ข้าม controller ทั้งหมด: ไม่ตรวจ role, ไม่มี notification, ไม่มี Version, ไม่เช็ค permission — ใส่ Maintenance User เป็นช่างก็ได้

**ผิด 2 — ใช้ `assign_technician()` เดิมแล้วลบเงื่อนไขสถานะออก** — `assign_technician` จะ Release (Draft → Open) และไม่มีเหตุผล
การรวม 2 use case ที่ต่างกันใน function เดียวทำให้กฎปนกัน

**ผิด 3 — enqueue notification ใน service อย่างเดียวโดยไม่แก้ controller** — งาน Open จะได้ 2 notification
(controller ส่งอยู่แล้ว) และงาน In Progress ที่เปลี่ยนช่างผ่าน Desk ไม่ได้ notification

**ผิด 4 — เรียก `frappe.db.commit()` หลัง save** "เพื่อให้ notification ออกเร็ว" — ทำลาย all-or-nothing ของ `@atomic`
และของ request

## จุดที่ควรตรวจใน Code Review

- ข้อความ comment ใช้ `_()` และไม่รั่วข้อมูลเกินจำเป็น
- log ด้วย `frappe.logger("factory_training")` มี work order, ผู้ทำ (ไม่ log ข้อมูลส่วนตัวเกินจำเป็น)
- test เดิม `test_release_queues_the_technician_notification` ยังผ่าน (เงื่อนไขใหม่ต้องไม่ทำให้ส่งซ้ำ)

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| service: permission/สถานะ/reason/idempotency ถูกลำดับ | 4 |
| ไม่ซ้ำกฎ, notification ถูกที่ + after commit | 2 |
| audit comment + API บาง | 2 |
| exercise test + baseline ผ่าน | 2 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex09-solution && git apply instructor/solutions/ex09/solution.patch
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex09_reassign_technician
bench --site ft-test.localhost run-tests --app factory_training
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex09-solution
```
