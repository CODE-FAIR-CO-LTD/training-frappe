# EX10 — เฉลย: Overtime Labor Cost (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: `maintenance_work_order.json`, `maintenance_cost_service.py`, `maintenance_work_order.py` (type hint) และ `solution.patch`
— สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex10`

## แนวทางที่ถูกต้อง

1. field `overtime_hours` (Float, default 0, Non Negative, No Copy) ถัดจาก Labor Hours — **permlevel 0**
2. `maintenance_cost_service.py`:

```python
# EX10: overtime is paid at 150 % of the normal labor rate.
OVERTIME_MULTIPLIER = 1.5
...
	paid_hours = flt(doc.labor_hours) + flt(doc.get("overtime_hours")) * OVERTIME_MULTIPLIER
	doc.total_labor_cost = flt(paid_hours * flt(doc.labor_rate), doc.precision("total_labor_cost"))
```

## ทำไมจึงถูกต้อง (WHY)

- **สูตรอยู่ที่เดียว** (`calculate_maintenance_cost`) ซึ่ง controller เรียกใน `validate()` → Desk, API, workflow ได้ผลเหมือนกัน
  และ test เดิมเรื่องต้นทุนยังผ่าน (OT = 0 ให้ผลเท่าเดิม)
- **Non Negative ใน JSON** → Frappe ตรวจให้ (`NonNegativeError`) ไม่ต้องเขียน Python
- **permlevel 0** → ช่างบันทึกเองได้ ส่วน `labor_rate` ยังเป็น permlevel 1 (ช่างแก้อัตราค่าแรงไม่ได้) — ผู้เรียนควรอธิบายได้ว่าทำไม
  "ชั่วโมง" กับ "อัตรา" มีสิทธิ์ต่างกัน
- **ค่าคงที่มีชื่อ** แทน `1.5` ในสูตร → อ่านรู้ความหมาย และ test อ้างอิงได้; ถ้าอนาคตต้องปรับได้ → ย้ายไป Maintenance Settings
- `flt(doc.get(...))` รองรับเอกสารที่ยังไม่บันทึกและค่า None

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — คำนวณใน controller แยกจาก service**
```python
	def validate(self):
		...
		calculate_maintenance_cost(self)
		self.total_labor_cost += self.overtime_hours * self.labor_rate * 1.5
		self.total_cost = self.total_labor_cost + self.total_parts_cost
```
สูตรกระจาย 2 ที่ ลืมอัปเดตที่ใดที่หนึ่งก็ได้ตัวเลขไม่ตรงกัน, magic number, และ `None * float` → `TypeError`

**ผิด 2 — ตั้ง permlevel 1** — ช่างบันทึก OT แล้วค่าถูก reset เงียบ ๆ ต้นทุนผิดโดยไม่มีใครรู้

**ผิด 3 — เขียน `if self.overtime_hours < 0: throw`** — ซ้ำกับความสามารถของ Framework (ไม่ผิดร้ายแรงแต่ไม่จำเป็น)

**ผิด 4 — แก้ Report ให้บวก OT เอง** — report ต้องอ่านค่าที่เก็บไว้ (`total_labor_cost`) ไม่ใช่คำนวณสูตรซ้ำ

## จุดที่ควรตรวจใน Code Review

- docstring ของ service อัปเดตสูตร
- (ทางเลือก) `calculate_preview()` ใน `maintenance_work_order.js` อัปเดตให้ preview ตรงกับ server

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| field ถูกต้อง (non negative, permlevel 0) | 2 |
| สูตรถูก อยู่ที่เดียว ใช้ค่าคงที่ | 5 |
| test เดิม + exercise test ผ่าน | 3 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex10-solution && git apply instructor/solutions/ex10/solution.patch
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex10_overtime_cost
bench --site ft-test.localhost run-tests --app factory_training
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex10-solution && bench --site ft-test.localhost migrate
```
