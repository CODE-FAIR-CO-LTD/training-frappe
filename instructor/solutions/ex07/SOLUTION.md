# EX07 — เฉลย: Machine History API (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: `files/factory_training/api/machine.py` (ไฟล์ใหม่) และ `solution.patch`
— สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex07`

## แนวทางที่ถูกต้อง

```python
@frappe.whitelist(methods=["GET"])
def get_machine_history(machine: str, start: int = 0, page_length: int = 20) -> dict:
	if start < 0: frappe.throw(..., frappe.ValidationError)
	if not 1 <= page_length <= MAX_PAGE_LENGTH: frappe.throw(..., frappe.ValidationError)

	machine_name = frappe.db.get_value(MACHINE, machine, "machine_name")
	if machine_name is None:
		frappe.throw(..., frappe.DoesNotExistError)

	rows = frappe.qb.get_query(
		MAINTENANCE_WORK_ORDER,
		fields=[...],
		filters={"machine": machine, "docstatus": ["in", [1, 2]]},
		order_by="actual_end_date desc, name desc",
		limit=page_length + 1,      # one extra row -> has_more
		offset=start,
		ignore_permissions=False,
	).run(as_dict=True)

	has_more = len(rows) > page_length
	rows = rows[:page_length]
	_attach_parts(rows)             # ONE query for the parts of all rows
	return {"machine": ..., "machine_name": ..., "start": ..., "page_length": ..., "has_more": ..., "work_orders": rows}
```
(ไฟล์เต็มดูใน `files/`)

## ทำไมจึงถูกต้อง (WHY)

- **GET** เพราะอ่านอย่างเดียว — cache ได้, เรียกซ้ำได้ไม่มีผลข้างเคียง; action ที่เปลี่ยนข้อมูลใช้ POST
- **Custom API ที่สมเหตุสมผล**: REST มาตรฐานต้องเรียก list Work Order + ดึง child table ของทุกใบ
  API นี้รวมเป็นรูปแบบเดียวที่ client ต้องการ (aggregation ข้าม DocType) — ไม่ใช่ CRUD ซ้ำซ้อนกับของ Frappe
- **`limit = page_length + 1`** บอก `has_more` ได้โดยไม่ต้อง `COUNT(*)` อีก query
- **2 query คงที่** (work orders + parts ด้วย `parent IN (...)`) ไม่ว่ามีกี่แถว → ไม่มี N+1
- **`ignore_permissions=False`** ตั้งแต่แรก — row-level ของ technician ทำงานทันที (EX08 จะเพิ่มการตรวจระดับเครื่องจักร)
- `order_by` มี `name desc` เป็น tie-breaker → ลำดับคงที่เมื่อเวลาเท่ากัน (pagination ไม่สลับแถวระหว่างหน้า)
- ตรวจช่วงค่าเอง ส่วนชนิดข้อมูลให้ type hints ทำ (Frappe ตอบ `FrappeTypeError` ให้)
- Exceptions มาตรฐาน → HTTP status ถูกต้องอัตโนมัติ (ValidationError 417, DoesNotExistError 404)

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — N+1 query**
```python
	for wo in frappe.get_all("Maintenance Work Order", filters={"machine": machine, "docstatus": 1}):
		wo.parts = frappe.get_all("Maintenance Work Order Part", filters={"parent": wo.name}, fields=[...])
```
ประวัติ 200 ใบ = 201 queries และ `get_all` **ข้าม permission** → technician เห็นงานของทุกคน (ข้อมูลรั่ว)

**ผิด 2 — `frappe.get_doc()` ทุกใบแล้ว `as_dict()`** — โหลดทุก field + ทุก child table + ส่งข้อมูลที่ไม่จำเป็น (รวม field permlevel ที่อาจไม่ควรเห็น)

**ผิด 3 — ไม่มี `methods=["GET"]`** — endpoint รับทุก method; หรือใช้ POST สำหรับการอ่าน ทำให้ cache ไม่ได้และผิดความหมาย

**ผิด 4 — ไม่จำกัด page_length** — client ขอ `page_length=1000000` ได้ → โหลดหนักบน DB

**ผิด 5 — คืน `frappe.get_list(...)` ตรง ๆ โดยไม่มี metadata** — client ไม่รู้ว่ามีหน้าถัดไปหรือไม่

## จุดที่ควรตรวจใน Code Review

- response contract ตรงกับเอกสาร (key ครบ, ชนิดถูก)
- docstring/ตัวอย่าง curl ใน PR
- ไม่มี business rule ใน API (API นี้ไม่มี rule เพราะอ่านอย่างเดียว)

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| contract + GET + validation | 3 |
| pagination/has_more/ordering ถูกต้อง | 3 |
| ไม่มี N+1 และใช้ query ที่เคารพ permission | 2 |
| exercise test + baseline ผ่าน | 2 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex07-solution && git apply instructor/solutions/ex07/solution.patch
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex07_machine_history_api
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex07-solution
```
(ไม่ต้อง migrate — ไม่มีการเปลี่ยน schema; ถ้า web server ไม่ reload ให้ restart เพื่อลอง curl)
