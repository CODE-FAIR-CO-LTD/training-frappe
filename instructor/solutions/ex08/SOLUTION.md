# EX08 — เฉลย: Permission checks ของ Machine History API (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: `files/factory_training/api/machine.py` (ฉบับเต็ม EX07 + EX08) และ `solution.patch`
— สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex08`

## แนวทางที่ถูกต้อง

เพิ่มการตรวจ 3 ชั้น **ก่อน** อ่านข้อมูล:

```python
	# 1. the machine itself: Role Permission + User Permissions (e.g. Factory Location).
	#    frappe.get_doc raises DoesNotExistError for an unknown machine.
	machine_doc = frappe.get_doc(MACHINE, machine)
	machine_doc.check_permission("read")
	# 2. the history is maintenance data: the caller must be allowed to read work orders.
	frappe.has_permission(MAINTENANCE_WORK_ORDER, "read", throw=True)
	machine_name = machine_doc.machine_name

	# 3. row level: ignore_permissions=False applies the permission_query_conditions hook
	rows = frappe.qb.get_query(..., ignore_permissions=False).run(as_dict=True)
```

## ทำไมจึงถูกต้อง (WHY)

| ชั้น | ป้องกันอะไร | กลไกของ Frappe |
|---|---|---|
| `@frappe.whitelist()` (ไม่มี `allow_guest`) | Guest | `frappe.is_whitelisted()` ใน request handler |
| `machine_doc.check_permission("read")` | ผู้ใช้ไม่มี role, User Permission คนละ Location | Role Permission + `has_user_permission` (ตรวจ Link field `location` ของเอกสารนี้) |
| `frappe.has_permission(WO, "read", throw=True)` | Maintenance User (อ่าน Machine ได้แต่ไม่ควรเห็นต้นทุนซ่อม) | Role Permission ระดับ DocType |
| `get_query(..., ignore_permissions=False)` | technician เห็นงานคนอื่น | `permission_query_conditions` ใน hooks.py |

- **`frappe.has_permission("Machine", "read")` (ระดับ DocType) ไม่พอ** — ตอบแค่ "อ่าน Machine บางเครื่องได้ไหม"
  ต้องถามระดับเอกสาร "อ่าน **เครื่องนี้** ได้ไหม" ถึงจะรวม User Permission
- ตรวจก่อนอ่าน → ไม่มีโอกาสส่งข้อมูลผิดคนแม้มี bug ส่วนอื่น
- ไม่ต้องเขียนกฎ technician ซ้ำ — ใช้ hook เดิมผ่าน query ที่ไม่ข้าม permission (single source of truth)

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — ตรวจ role ด้วยมือ**
```python
	if "Maintenance Manager" not in frappe.get_roles():
		frappe.throw("Not allowed", frappe.PermissionError)
```
Auditor/Technician ที่ควรใช้ได้ถูกปฏิเสธ, User Permission ไม่ถูกตรวจ, และถ้าแอดมินเปลี่ยน Role Permission ใน Desk โค้ดไม่ตาม

**ผิด 2 — `ignore_permissions=True` + กรองเองใน Python** (`if row.assigned_technician == frappe.session.user`) — กฎซ้ำกับ hook,
pagination ผิด (หน้าแรกอาจว่างเพราะถูกกรองหลัง limit) และลืมกรณี Auditor

**ผิด 3 — ซ่อนปุ่มใน Vue/Desk สำหรับ Maintenance User** — ไม่ใช่ความปลอดภัย; เรียก URL ตรงได้เสมอ

**ผิด 4 — คืน `[]` แทน PermissionError** — ผู้ใช้/ผู้พัฒนาสับสนว่า "ไม่มีข้อมูล" หรือ "ไม่มีสิทธิ์"; การปฏิเสธต้องชัดเจน (HTTP 403)

## จุดที่ควรตรวจใน Code Review

- test ที่ผู้เรียนเขียนเพิ่มต้องใช้ `self.set_user(...)` ไม่ใช่ Administrator
- ไม่มี `frappe.get_all` ในเส้นทางที่คืนข้อมูลให้ผู้ใช้ (ส่วน `_attach_parts` ใช้ qb ตรงได้เพราะกรองด้วย `parent IN` ของแถวที่ผ่าน permission แล้ว — ให้ผู้เรียนอธิบายเหตุผลนี้ได้)

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| ตรวจระดับเอกสาร Machine (รวม User Permission) | 3 |
| ตรวจ WO read + row-level ผ่าน query | 3 |
| test unauthorized ที่เขียนเอง ≥ 2 กรณี | 2 |
| exercise tests EX07+EX08 + baseline ผ่าน | 2 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex08-solution && git apply instructor/solutions/ex08/solution.patch
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex08_api_permissions
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex07_machine_history_api
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex08-solution
```
