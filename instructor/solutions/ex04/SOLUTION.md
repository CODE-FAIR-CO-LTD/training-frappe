# EX04 — เฉลย: Default Technician ของ Machine Category (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: `files/` (machine_category.json, machine_category.py, maintenance_work_order.py) และ `solution.patch`
— สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex04`

## แนวทางที่ถูกต้อง

1. เพิ่ม field `default_technician` (Link → User) ใน Machine Category ผ่าน DocType
2. `machine_category.py` — ตรวจว่า default เป็นช่างที่ใช้งานได้ และแยกฟังก์ชันตรวจไว้ใช้ซ้ำ:

```python
	def validate(self):
		if self.default_technician and not is_active_technician(self.default_technician):
			frappe.throw(..., exc=InvalidTechnicianError, title=_("Invalid Default Technician"))


def is_active_technician(user: str) -> bool:
	return bool(frappe.db.get_value("User", user, "enabled")) and Role.TECHNICIAN in frappe.get_roles(user)
```

3. `maintenance_work_order.py` — ใน `before_insert()` เรียก `set_default_technician()`:

```python
	def set_default_technician(self):
		if self.assigned_technician:
			return  # an explicit choice always wins
		machine = self.machine or (
			self.maintenance_request
			and frappe.db.get_value(MAINTENANCE_REQUEST, self.maintenance_request, "machine")
		)
		category = machine and frappe.db.get_value(MACHINE, machine, "machine_category")
		default = category and frappe.db.get_value(MACHINE_CATEGORY, category, "default_technician")
		if default and is_active_technician(default):
			self.assigned_technician = default
```

## ทำไมจึงถูกต้อง (WHY)

- **`before_insert()`** ทำงานครั้งเดียวตอนสร้าง → "ค่าเริ่มต้น" ไม่ไปเขียนทับการตัดสินใจของ Manager ในการบันทึกครั้งถัดไป
  (ถ้าใส่ใน `validate()` Manager จะลบช่างออกไม่ได้เลย เพราะทุกครั้งที่บันทึกระบบจะเติมกลับ)
- ใส่ใน **controller** ไม่ใช่ใน service `create_work_order()` → ได้ผลกับทุกช่องทาง: Desk, REST, Preventive WO, API
- `machine` อาจยังว่างตอน `before_insert` (ถูก fetch จาก request ภายหลังใน `validate_maintenance_request()`) จึงต้องหาเอง
- ตรวจ "ยังเป็นช่างที่ใช้งานได้" ก่อนใช้ default → ถ้าช่างถูก disable ไปแล้ว การสร้าง WO ไม่ล้ม
  (มิฉะนั้น `validate_assigned_technician()` จะ raise `InvalidTechnicianError` และ Manager สร้างงานไม่ได้จนกว่าจะแก้ Category)
- ไม่เปลี่ยนสถานะ (ยัง Draft) — การ Release เป็นการตัดสินใจของ Manager ผ่าน workflow
- ตรวจ role ที่ Category ด้วย — Link field พิสูจน์แค่ว่า User มีอยู่ ไม่ได้บอกว่าเป็นช่าง

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — ตั้งค่าใน `validate()`**
```python
	def validate(self):
		if not self.assigned_technician:
			self.assigned_technician = default_of_category(...)
```
Manager ลบช่างออกเพื่อเลือกใหม่ไม่ได้, และเมื่อเปลี่ยน default ของ Category ภายหลัง WO เก่าที่ไม่มีช่างจะถูกเติมโดยไม่ตั้งใจ

**ผิด 2 — ใส่ใน API/service เท่านั้น** — ฟอร์ม Desk และ Preventive WO ไม่ได้ default (test #5 จับได้)

**ผิด 3 — อัปเดต Work Order ทั้งหมดเมื่อแก้ Category** (`on_update` ของ Category ไล่แก้ WO) — เปลี่ยนการมอบหมายงานที่กำลังทำอยู่โดยไม่มีใครรู้ ผิด requirement ข้อ 6

**ผิด 4 — `frappe.get_doc("Machine", ...)` แล้ว `frappe.get_doc("Machine Category", ...)`** เพื่ออ่านค่าเดียว — โหลดทั้งเอกสาร + child tables เกินจำเป็น
`frappe.db.get_value()` พอ (Lesson 04)

## จุดที่ควรตรวจใน Code Review

- ไม่มี circular import (WO controller import จาก machine_category ได้ เพราะ machine_category ไม่ import WO)
- ฟังก์ชันตรวจช่างไม่ถูก copy-paste ไว้หลายที่
- จำนวน query: 3 `get_value` สั้น ๆ ต่อการสร้าง WO หนึ่งใบ — ยอมรับได้ (ถ้าผู้เรียนใช้ JOIN ก็ดี แต่ไม่บังคับ)

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| field + validation ของ Category | 2 |
| default ทำงานกับทุกช่องทาง และเฉพาะตอนสร้าง | 4 |
| edge cases: ไม่เขียนทับ, ช่าง disable, WO เดิมไม่เปลี่ยน | 2 |
| exercise test + baseline ผ่าน | 2 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex04-solution && git apply instructor/solutions/ex04/solution.patch
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex04_category_default_technician
bench --site ft-test.localhost run-tests --app factory_training
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex04-solution && bench --site ft-test.localhost migrate
```
