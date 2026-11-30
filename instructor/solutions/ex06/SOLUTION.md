# EX06 — เฉลย: SLA Due Date (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: `maintenance_request.json`, `maintenance_request.py` และ `solution.patch`
— สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex06`

## แนวทางที่ถูกต้อง

1. เพิ่ม field `due_date` (Date, Read Only, No Copy) ถัดจาก Request Date
2. ค่าคงที่ระดับโมดูล + method ที่เรียกเป็นอันดับแรกใน `validate()`:

```python
SLA_DAYS = {
	"Urgent": 1,
	"High": 3,
	"Medium": 7,
	"Low": 14,
}

	def validate(self):
		self.set_due_date()
		...

	def set_due_date(self):
		days = SLA_DAYS.get(self.priority)
		self.due_date = add_days(getdate(self.request_date), days) if self.request_date and days else None
```

## ทำไมจึงถูกต้อง (WHY)

- **ค่า derived คำนวณที่ server ทุกครั้งและเขียนทับเสมอ** — `read_only` ป้องกันเฉพาะในหน้าจอ; ผ่าน REST API ส่ง `due_date` อะไรก็ได้
- **`validate()` ไม่ใช่ `before_save()`**: ตอน submit (Approve/Reject) Frappe เรียก `validate()` + `before_submit()` แต่ไม่เรียก
  `before_save()` — ถ้าวางใน `before_save()` ค่าจะไม่ถูกคำนวณในเส้นทาง submit (ในกรณีนี้ผลลัพธ์อาจยังถูกเพราะค่าเดิมอยู่แล้ว
  แต่เป็นการพึ่งโชค) และ `validate()` ทำงานทั้ง insert และทุก save
- เรียกเป็น **อันดับแรก** เพื่อให้กฎอื่นที่อาจใช้ due_date ในอนาคต (เช่น report overdue) เห็นค่าที่ถูกต้อง
- `SLA_DAYS` เป็น single source of truth; ถ้าธุรกิจอยากปรับ SLA ได้เองในอนาคต → ย้ายไป Maintenance Settings (Single DocType) ได้ง่าย
- `No Copy` → การ Amend/Duplicate จะคำนวณใหม่จาก request_date ใหม่ ไม่ติดค่าเก่า

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — คำนวณเฉพาะตอน insert**
```python
	def before_insert(self):
		self.due_date = add_days(self.request_date, SLA_DAYS[self.priority])
```
เปลี่ยน priority ภายหลังแล้ว due date ไม่เปลี่ยน และ client ส่ง due_date ตอน update ได้

**ผิด 2 — คำนวณเฉพาะเมื่อว่าง** (`if not self.due_date:`) — client ส่งค่ามาเองแล้วค่าถูกเก็บ (test "client is ignored" จับได้)

**ผิด 3 — นับจากวันนี้** (`add_days(today(), ...)`) — Request ที่บันทึกย้อนหลังจะได้ due date ผิด และค่าเปลี่ยนทุกครั้งที่ save

**ผิด 4 — if/elif ยาวกระจาย magic numbers** ในหลาย method — แก้ SLA ต้องแก้หลายที่

## จุดที่ควรตรวจใน Code Review

- `SLA_DAYS[self.priority]` (KeyError ถ้า priority ว่าง — แม้ field จะ reqd แต่ validate ทำงานก่อน mandatory check) → ควรใช้ `.get()`
- `modified` ใน JSON ถูกอัปเดต

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| field read only ถูกต้อง | 2 |
| คำนวณที่ server ทุกครั้ง, เลือก hook ถูกและอธิบายเหตุผลได้ | 5 |
| ไม่มี magic number, ไม่พังเมื่อค่าว่าง | 1 |
| exercise test + baseline ผ่าน | 2 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex06-solution && git apply instructor/solutions/ex06/solution.patch
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex06_request_sla
bench --site ft-test.localhost run-tests --app factory_training
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex06-solution && bench --site ft-test.localhost migrate
```
