# EX03 — เฉลย: DocType "Machine Downtime Log" (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: `files/factory_training/maintenance_management/doctype/machine_downtime_log/` (`__init__.py`, `.json`, `.py`, `.js`)
และ `solution.patch` — สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex03`

## แนวทางที่ถูกต้อง

1. dev site → **New DocType** `Machine Downtime Log`, Module = Maintenance Management, **ไม่ติ๊ก Custom**
2. Naming Rule = By "Naming Series" field + field `naming_series` (Select, options `DTL-.YYYY.-`, hidden)
3. ประกาศทุกอย่างที่ Framework ทำให้ได้ใน JSON: `reqd` (machine, reason, downtime_start), Select options ของ reason,
   Link → Machine, `fetch_from` สำหรับ machine_name, `read_only` สำหรับ duration_hours
4. Permission rows ตามตาราง (Technician: create/read/write; ไม่มีแถวสำหรับ Maintenance User)
5. Controller เขียนเฉพาะสิ่งที่ประกาศไม่ได้:

```python
	def validate(self):
		self.validate_times()
		self.duration_hours = calculate_duration_hours(self.downtime_start, self.downtime_end)


def calculate_duration_hours(start, end) -> float:
	"""Hours between start and end, rounded to 2 decimals. 0 while the downtime is ongoing."""
	if not (start and end):
		return 0
	seconds = (get_datetime(end) - get_datetime(start)).total_seconds()
	return flt(seconds / 3600, 2)
```

`validate_times()` ตรวจ start/end ไม่อยู่ในอนาคต และ end ≥ start (ดูไฟล์เต็มใน `files/`)

## ทำไมจึงถูกต้อง (WHY)

- **Framework First**: mandatory, Select, Link, read_only ประกาศใน JSON → Frappe ตรวจให้ทุกช่องทาง และ UI แสดงผลถูกเอง
- **ค่าที่คำนวณได้ต้องคำนวณที่ server ทุกครั้ง** (`duration_hours` ถูกเขียนทับใน `validate()`) — `read_only` เป็นแค่ UI hint
  REST API ส่งค่าใดก็ได้มา
- คำนวณใน `validate()` (ไม่ใช่ `before_save`) เพราะเป็นค่าที่ต้องถูกต้องก่อนกฎอื่นจะใช้ และทำงานทุก insert/save
- แยก `calculate_duration_hours()` เป็นฟังก์ชัน pure → test ได้ง่ายโดยไม่ต้องสร้างเอกสาร
- ระวังค่า None: `validate()` ทำงานก่อน mandatory check (gotcha ที่เราพบใน baseline) จึงต้องไม่พังเมื่อ start ว่าง
  เพื่อให้ Frappe แจ้ง `MandatoryError` ที่อ่านเข้าใจได้แทน `TypeError`

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — เชื่อค่าจาก client**
```python
	def validate(self):
		if not self.duration_hours:
			self.duration_hours = calculate_duration_hours(...)
```
ถ้า client ส่ง `duration_hours = 99` ระบบเก็บ 99 → รายงาน availability ผิด (test "client value is ignored" จะจับได้)

**ผิด 2 — คำนวณใน JS form script** — ใช้ไม่ได้กับ API/Data Import เหมือน EX02

**ผิด 3 — ใช้ `.seconds` แทน `.total_seconds()`** — `timedelta.seconds` ไม่รวมจำนวนวัน
downtime ข้ามคืน 26 ชั่วโมงจะได้ 2 ชั่วโมง

**ผิด 4 — Custom DocType** (ติ๊ก Custom) — ไม่อยู่ในแอป ไม่มี controller ไฟล์ ไม่ไปกับ git

**ผิด 5 — ให้ Maintenance User มีสิทธิ์ read "เผื่อไว้"** — ขัด principle of least privilege; ถ้าต้องการจริงต้องเป็นการตัดสินใจทางธุรกิจ

## จุดที่ควรตรวจใน Code Review

- ไฟล์ test boilerplate ที่ Frappe สร้าง (`test_machine_downtime_log.py`) — ถ้าไม่มี test จริงควรลบหรือเขียนให้มีความหมาย
- `track_changes = 1` (ประวัติการแก้ไขสำคัญสำหรับข้อมูลที่ใช้คำนวณ KPI)
- ไม่มี `frappe.db.commit()` ใน controller

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| DocType/field/naming ถูกต้อง ใช้ declarative ให้มากที่สุด | 3 |
| duration คำนวณที่ server ถูกต้อง (รวม ongoing, ข้ามวัน) | 3 |
| validation เวลา + permission ถูกต้อง | 2 |
| exercise test + baseline ผ่าน | 2 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex03-solution && git apply instructor/solutions/ex03/solution.patch
bench --site ft-test.localhost migrate            # สร้างตาราง tabMachine Downtime Log
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex03_machine_downtime_log
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex03-solution && bench --site ft-test.localhost migrate   # migrate ลบ DocType ที่ไม่มีไฟล์แล้ว
```
