# EX02 — เฉลย: Warranty Expiry Date (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: `files/` (ไฟล์เต็มที่วางทับ baseline ได้) และ `solution.patch` — สร้างใหม่ได้ด้วย
`python3 instructor/solutions/build_ex01_ex11.py ex02`

## แนวทางที่ถูกต้อง

1. dev site (developer mode) → **Customize → DocType: Machine** (หรือ `/app/doctype/Machine`) → เพิ่ม field
   `warranty_expiry_date` (Date) ใต้ Installation Date → Save
   Frappe เขียน `machine.json` และอัปเดต type hints ใน `machine.py` ให้เอง
2. เพิ่มกฎใน `Machine.validate_dates()`:

```python
		# EX02: a warranty starts when the machine is installed, so it cannot end before that.
		# An expired warranty (in the past) is normal data and therefore allowed.
		warranty = getdate(self.warranty_expiry_date) if self.warranty_expiry_date else None
		if installation and warranty and warranty < installation:
			frappe.throw(
				_("Warranty Expiry Date cannot be before the Installation Date."), title=_("Invalid Date")
			)
```

## ทำไมจึงถูกต้อง (WHY)

- **Field อยู่ใน DocType ของแอป** ไม่ใช่ Custom Field → อยู่ใน git, ติดไปกับแอปทุก site, review ได้
- **กฎอยู่ใน `validate()`** → ทำงานกับทุกช่องทาง (Desk, REST `PUT /api/resource/Machine/...`, Data Import, script)
  และทั้ง insert/save เพราะ `validate()` ถูกเรียกทุกครั้ง
- **อยู่ใน `validate_dates()`** ซึ่งรวมกฎวันที่ไว้ที่เดียว ผู้อ่านโค้ดหาเจอง่าย
- ใช้ `getdate()` เพราะค่าจาก API เป็น string ส่วนจาก ORM เป็น `datetime.date`
- ไม่ห้ามวันที่ในอดีต — "ประกันหมดแล้ว" เป็นข้อเท็จจริงทางธุรกิจ ไม่ใช่ข้อผิดพลาด

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — ตรวจใน JavaScript อย่างเดียว**

```javascript
frappe.ui.form.on("Machine", {
	validate(frm) {
		if (frm.doc.warranty_expiry_date < frm.doc.installation_date) frappe.throw("Invalid warranty");
	},
});
```
ใช้ได้เฉพาะคนที่กรอกผ่านฟอร์ม Desk — REST API, Data Import และ script ข้ามได้หมด (และเทียบ string วันที่ตรง ๆ ด้วย)
JS validation เป็น UX เท่านั้น

**ผิด 2 — ใช้ Customize Form / Custom Field** — field ไปอยู่ในฐานข้อมูลของ site เดียว ไม่อยู่ในโค้ดของแอป
site อื่น/CI ไม่มี field นี้ และ test จะล้มบนเครื่องคนอื่น

**ผิด 3 — ห้ามวันหมดประกันในอดีต** (`if warranty < today(): throw`) — ทำให้บันทึกเครื่องเก่าไม่ได้
เป็นการเพิ่มกฎที่ธุรกิจไม่ได้ขอ

**ผิด 4 — `if self.warranty_expiry_date < self.installation_date:` ตรง ๆ** — ถ้าค่าใดค่าหนึ่งว่างจะ `TypeError`
และ string เทียบกับ date ไม่ได้

## จุดที่ควรตรวจใน Code Review

- `git diff` มีเฉพาะ `machine.json`, `machine.py` (และ test ของผู้เรียนถ้ามี) — ไม่มีไฟล์แปลก ๆ จาก Desk
- `modified` ใน JSON ถูกอัปเดต (ถ้าแก้ JSON เอง)
- ข้อความ error ใช้ `_()` เพื่อรองรับการแปล

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| field ถูกต้อง อยู่ใน DocType ของแอป | 3 |
| กฎที่ server ถูกต้อง (ทั้ง insert/update, รองรับค่าว่าง) | 4 |
| exercise test ผ่าน + baseline ผ่าน | 2 |
| commit/PR สะอาด | 1 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex02-solution
git apply instructor/solutions/ex02/solution.patch
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty   # ต้องผ่านทั้งหมด
bench --site ft-test.localhost run-tests --app factory_training                                             # baseline ต้องยังผ่าน
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex02-solution && bench --site ft-test.localhost migrate
```
