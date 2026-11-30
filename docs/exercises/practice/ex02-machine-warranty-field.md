# EX02 — เพิ่มวันหมดประกัน (Warranty Expiry Date) ให้ Machine

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Beginner | [Lesson 02](../lesson_02.md) (+ [Lesson 03](../lesson_03.md) สำหรับ validation) | 45–60 นาที | `feature/machine-warranty-field` |

## โจทย์ (Problem Statement)

ฝ่ายจัดซื้อพบว่าโรงงานเสียเงินซ่อมเครื่องจักรที่ยังอยู่ในประกันโดยไม่จำเป็น เพราะไม่มีใครรู้ว่าเครื่องไหนประกันหมดเมื่อไร
ฝ่ายซ่อมบำรุงจึงต้องการเก็บ **วันหมดประกัน** ไว้ในข้อมูลเครื่องจักร และป้องกันการกรอกวันที่ที่เป็นไปไม่ได้
(ประกันจะหมดก่อนวันติดตั้งเครื่องไม่ได้)

## ข้อกำหนด (Requirements)

1. เพิ่ม field ใน DocType **Machine**
   - `fieldname`: `warranty_expiry_date`
   - `fieldtype`: **Date**
   - `label`: Warranty Expiry Date
   - ไม่บังคับกรอก (เครื่องเก่าบางเครื่องไม่มีประกัน)
   - วางไว้ใน section **Maintenance Schedule** ถัดจาก Installation Date
2. กฎทางธุรกิจ (ต้องทำงานที่ **server** ไม่ใช่แค่ในหน้าจอ):
   - ถ้ามีทั้ง `installation_date` และ `warranty_expiry_date` → วันหมดประกันต้อง **ไม่ก่อน** วันติดตั้ง
   - ถ้าผิดกฎ → `frappe.throw(...)` (ได้ `frappe.ValidationError`) พร้อมข้อความที่ผู้ใช้อ่านเข้าใจ
   - วันหมดประกันที่ผ่านไปแล้ว (ประกันหมดแล้ว) **ถือว่าถูกต้อง** — เป็นข้อมูลปกติ
   - กฎต้องทำงานทั้งตอนสร้างใหม่และตอนแก้ไขเครื่องที่มีอยู่แล้ว
3. สร้าง field ผ่าน Desk (**Customize → DocType Machine** บน dev site ที่เปิด developer mode) เพื่อให้ Frappe export JSON ลงในแอปให้เอง
   — ห้ามใช้ "Customize Form" (Custom Field จะไม่ถูกเก็บในโค้ดของแอป)

## พฤติกรรมที่คาดหวัง (Expected Behavior)

| Installation Date | Warranty Expiry Date | ผลลัพธ์ |
|---|---|---|
| 2025-01-10 | (ว่าง) | บันทึกได้ |
| 2025-01-10 | 2027-01-10 | บันทึกได้ |
| 2025-01-10 | 2025-01-10 | บันทึกได้ (วันเดียวกัน) |
| 2023-01-10 | 2024-06-30 | บันทึกได้ (ประกันหมดไปแล้ว) |
| 2025-01-10 | 2025-01-09 | **Error**: Warranty Expiry Date cannot be before the Installation Date. |

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- [`factory_training/maintenance_management/doctype/machine/machine.json`](../../../factory_training/maintenance_management/doctype/machine/machine.json) — โครงสร้าง DocType (Frappe เขียนให้เมื่อบันทึกใน Desk)
- [`factory_training/maintenance_management/doctype/machine/machine.py`](../../../factory_training/maintenance_management/doctype/machine/machine.py) — controller ดู `validate_dates()`
- [`factory_training/exercises/tests/test_ex02_machine_warranty.py`](../../../factory_training/exercises/tests/test_ex02_machine_warranty.py) — exercise test

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — field ไปอยู่ที่ไหนในโค้ด?</summary>

หลังบันทึก DocType ใน Desk ให้ดู `git diff` — Frappe จะแก้ `machine.json` (ทั้ง `field_order` และ `fields`)
และอัปเดตบล็อก `# begin: auto-generated types` ใน `machine.py` ให้เอง
</details>

<details><summary>คำใบ้ 2 — จะเขียนกฎไว้ที่ไหน?</summary>

`Machine.validate()` เรียก `validate_dates()` ที่ตรวจวันที่อื่น ๆ อยู่แล้ว กฎใหม่เป็นกฎเรื่องวันที่ จึงควรอยู่ที่เดียวกัน
อย่าลืมว่าค่า Date อาจมาเป็น string (จาก API) หรือ `datetime.date` — ใช้ `frappe.utils.getdate()` ก่อนเปรียบเทียบ
</details>

<details><summary>คำใบ้ 3 — ทำไม test ยังไม่เห็น field?</summary>

test รันบน **test site** (`ft-test.localhost`) ซึ่งยังไม่มีคอลัมน์ใหม่ในฐานข้อมูล ต้องรัน
`bench --site ft-test.localhost migrate` ก่อนทุกครั้งที่ JSON ของ DocType เปลี่ยน
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] `machine.json` มี field `warranty_expiry_date` ชนิด Date (ไม่ใช่ Custom Field)
- [ ] กฎอยู่ใน controller (server) และใช้กับทุกช่องทาง: Desk, REST API, Data Import
- [ ] ข้อความ error บอกผู้ใช้ชัดเจนว่าผิดอะไร
- [ ] exercise test `test_ex02_machine_warranty` ผ่านทั้งหมด
- [ ] baseline tests (`run-tests --app factory_training`) ยังผ่านทั้งหมด
- [ ] commit แยกเป็นเรื่องเดียว ข้อความ commit อธิบายว่าเพิ่มอะไรและเพราะอะไร

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | field มีอยู่ เป็น Date และไม่บังคับกรอก | ผ่าน |
| 2 | บันทึกวันหมดประกันที่ถูกต้อง แล้วอ่านจากฐานข้อมูล | ค่าตรงกัน |
| 3 | วันหมดประกัน = วันติดตั้ง | บันทึกได้ |
| 4 | วันหมดประกันในอดีต แต่หลังวันติดตั้ง | บันทึกได้ |
| 5 | วันหมดประกันก่อนวันติดตั้ง (สร้างใหม่) | `frappe.ValidationError` |
| 6 | แก้เครื่องเดิมให้วันหมดประกันก่อนวันติดตั้ง | `frappe.ValidationError` |

รัน exercise test:

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
