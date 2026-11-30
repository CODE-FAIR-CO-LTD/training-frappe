# EX11 — เฉลย: Workflow "Request More Info" (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย (7 ไฟล์): `fixtures/workflow.json`, `fixtures/workflow_action_master.json`, `hooks.py`, `constants.py`,
`maintenance_request.py`, `maintenance_service.py`, `api/maintenance_request.py` และ `solution.patch`
— สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex11`

## แนวทางที่ถูกต้อง

1. **Configuration (fixtures)** — แก้ใน Desk แล้ว `bench --site factory-training.localhost export-fixtures --app factory_training`
   - Workflow Action Master `Request More Info`
   - Transition `Open --Request More Info--> Draft`, allowed `Maintenance Manager`
   - เพิ่มชื่อ action ใน filter `fixtures` ของ `hooks.py` (ไม่เพิ่ม → export-fixtures ไม่ export action นี้)
2. **Controller** — business invariant:

```python
ALLOWED_TRANSITIONS = {
	...
	RequestStatus.OPEN: {RequestStatus.APPROVED, RequestStatus.REJECTED, RequestStatus.DRAFT},
	...
}
		# in validate_status_change()
		if (
			old_status == RequestStatus.OPEN
			and self.status == RequestStatus.DRAFT
			and not (self.review_comment or "").strip()
		):
			frappe.throw(_("Enter a Review Comment that tells the requester which information is missing."), ...)
```

3. **Service + API** — รูปแบบเดียวกับ approve/reject:

```python
@atomic
def request_more_info(request_name: str, review_comment: str) -> Document:
	doc = _get_for_action(MAINTENANCE_REQUEST, request_name, "submit")   # reviewers only
	if doc.status == RequestStatus.DRAFT:
		return doc                                                       # idempotent
	_ensure_status(doc, RequestStatus.OPEN, _("send back"))
	_save_field_if_given(doc, "review_comment", review_comment)          # apply_workflow reloads the doc
	return apply_workflow(doc, RequestAction.REQUEST_MORE_INFO)
```

## ทำไมจึงถูกต้อง (WHY)

- **สองชั้นที่ต่างหน้าที่**: Workflow = *ใคร* กดได้ (Manager) และแสดงปุ่มใน Desk; `ALLOWED_TRANSITIONS` = *อะไร* เป็นไปได้ทางธุรกิจ
  ถ้าแก้ Workflow อย่างเดียว controller ปฏิเสธด้วย `InvalidStatusTransitionError`; ถ้าแก้ controller อย่างเดียว จะไม่มีปุ่มและ
  `validate_workflow` ของ Frappe ปฏิเสธการเปลี่ยนสถานะ
- **กฎ comment ใน controller** → ปุ่ม Workflow ใน Desk (ซึ่งไม่ผ่าน service) ก็ต้องมี comment
- **Open → Draft ทำได้เพราะ docstatus 0 → 0** — ถ้าโจทย์ขอให้ส่ง Approved กลับเป็น Draft จะทำไม่ได้ (submitted → draft ผิดกฎ
  ของ Frappe Workflow: "Submitted Document cannot be converted back to draft") ใช้คำถามนี้ทดสอบความเข้าใจเรื่อง docstatus ได้ดี
- **fixtures** = config ที่แอปเป็นเจ้าของ ถูก import ทับทุก `bench migrate` → การแก้ใน Desk อย่างเดียวจะหายใน deploy ถัดไป
- **save comment ก่อน `apply_workflow()`** เพราะ apply_workflow โหลดเอกสารจาก DB ใหม่ (gotcha 10) และ `@atomic` ทำให้ถ้า transition ล้ม
  comment ที่บันทึกไว้ก็ถูก rollback
- `reviewed_by` ไม่ถูกตั้ง เพราะ `before_submit()` ไม่ได้ทำงาน (ไม่มีการ submit) — การส่งกลับไม่ใช่ "การตัดสิน"

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — เปลี่ยนสถานะตรง ๆ ใน service**
```python
	doc.status = "Draft"
	doc.save()
```
ข้ามการตรวจ role ของ Workflow ไม่ได้ (ถ้าไม่มี transition, `validate_workflow` ปฏิเสธ) — และถ้าผู้เรียนแก้โดยใส่
`doc.flags.ignore_workflow` หรือ `db_set` ก็เท่ากับปิดระบบความปลอดภัยทั้งหมด ไม่มี Workflow comment ใน timeline

**ผิด 2 — ใช้ Reject แล้วให้ Amend** — Reject = submitted (ล็อก); Amend ต้อง Cancel ก่อน ซึ่ง Rejected ไม่มี transition ไป Cancelled
ผู้แจ้งต้องสร้างใหม่ทั้งหมด = ปัญหาเดิมที่โจทย์ต้องการแก้

**ผิด 3 — แก้ Workflow ใน Desk แต่ไม่ export fixtures** — ใช้ได้บนเครื่องผู้เรียน, หายหลัง migrate, test site/CI ไม่มี transition

**ผิด 4 — ตรวจ comment เฉพาะใน API** (`if not review_comment: throw`) — ปุ่มใน Desk ข้ามได้

## จุดที่ควรตรวจใน Code Review

- `fixtures/*.json` diff เล็กและตรงจุด (ถ้า export ทั้งไฟล์ใหม่ ลำดับ key อาจเปลี่ยน — ยอมรับได้แต่ควรตรวจว่าไม่มีอะไรหายไป)
- แผนภาพใน `docs/WORKFLOW_GUIDE.md` ควรอัปเดตใน PR เดียวกัน
- `RequestAction.REQUEST_MORE_INFO` ใช้ใน service แทน string ตรง ๆ

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| Workflow config ใน fixtures + hooks filter | 3 |
| controller: transition + comment rule | 3 |
| service/API: permission, idempotency, save-before-apply | 2 |
| exercise test + baseline (`test_workflow`) ผ่าน | 2 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex11-solution && git apply instructor/solutions/ex11/solution.patch
bench --site ft-test.localhost migrate          # import fixtures ใหม่ (action + transition)
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex11_request_more_info
bench --site ft-test.localhost run-tests --app factory_training
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex11-solution && bench --site ft-test.localhost migrate   # คืน workflow เดิม
```
