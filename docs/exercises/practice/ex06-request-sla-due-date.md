# EX06 — กำหนดส่งงานตาม SLA ของ Maintenance Request

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Intermediate | [Lesson 03](../lesson_03.md) | 1 ชั่วโมง | `feature/request-sla-due-date` |

## โจทย์ (Problem Statement)

ฝ่ายผลิตตกลง **Service Level Agreement (SLA)** กับฝ่ายซ่อมบำรุงว่าต้องแก้ปัญหาให้เสร็จภายในกี่วันตามความเร่งด่วน
ทุก Maintenance Request ต้องมี **Due Date** ที่ระบบคำนวณให้ (ไม่ให้คนกรอกเอง เพราะจะถูกเลื่อนเพื่อให้ตัวเลขดูดี)

| Priority | SLA |
|---|---|
| Urgent | 1 วัน |
| High | 3 วัน |
| Medium | 7 วัน |
| Low | 14 วัน |

## ข้อกำหนด (Requirements)

1. เพิ่ม field `due_date` (Date, **Read Only**, label "Due Date") ใน **Maintenance Request** ถัดจาก Request Date
2. server คำนวณ `due_date = request_date + จำนวนวันตาม priority` **ทุกครั้งที่บันทึก**
3. ค่าที่ client ส่งมาเอง (เช่นผ่าน REST API) ต้องถูกเขียนทับ — `read_only` ในหน้าจอ **ไม่ใช่** การป้องกันที่ server
4. เปลี่ยน priority หรือ request_date ระหว่างที่ยังเป็น Draft/Open → due date ต้องเปลี่ยนตาม
5. หลัง Approve แล้ว due date ต้องยังถูกต้อง
6. เก็บตาราง SLA ไว้เป็นค่าคงที่ชื่อ `SLA_DAYS` ในโมดูล controller (อ่านง่าย แก้ที่เดียว)

## พฤติกรรมที่คาดหวัง (Expected Behavior)

| request_date | priority | due_date |
|---|---|---|
| 2026-11-28 | Urgent | 2026-11-29 |
| 2026-11-28 | High | 2026-12-01 |
| 2026-11-28 | Medium | 2026-12-05 |
| 2026-11-28 | Low | 2026-12-12 |

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- [`maintenance_request.json`](../../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.json)
- [`maintenance_request.py`](../../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py) — ดู `validate()`, `before_save()`, `before_submit()`
- exercise test: [`test_ex06_request_sla.py`](../../../factory_training/exercises/tests/test_ex06_request_sla.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — validate หรือ before_save?</summary>

ดูลำดับ lifecycle ใน Lesson 03: ตอน **submit** Frappe เรียก `validate()` และ `before_submit()` แต่ **ไม่** เรียก `before_save()`
ถ้าต้องการให้ค่าที่คำนวณถูกต้องเสมอทุกช่องทาง hook ไหนปลอดภัยกว่า?
</details>

<details><summary>คำใบ้ 2 — บวกวัน</summary>

`frappe.utils.add_days(date, days)` และ `frappe.utils.getdate(value)` ใช้ได้ทั้งกับ string และ `datetime.date`
</details>

<details><summary>คำใบ้ 3 — ทดสอบใน console</summary>

```python
doc = frappe.new_doc("Maintenance Request")
doc.update({"machine": "CNC-002", "priority": "High", "problem_description": "Test SLA calculation"})
doc.run_method("validate"); doc.due_date
```
(อย่าเรียก `insert()` บน dev site ถ้าไม่อยากเก็บข้อมูลทดลอง)
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] `due_date` read only ใน DocType และคำนวณที่ server ทุกครั้ง
- [ ] ไม่มี "magic number" กระจายในโค้ด — ใช้ `SLA_DAYS`
- [ ] exercise test `test_ex06_request_sla` ผ่าน และ baseline tests ยังผ่าน

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | field เป็น Date + read only | ผ่าน |
| 2 | ทุก priority (request_date = 2 วันก่อน) | due_date ถูกต้อง |
| 3 | ค่าถูกเก็บในฐานข้อมูล | อ่านกลับมาได้ค่าเดิม |
| 4 | client ส่ง due_date มาเอง | ถูกเขียนทับ |
| 5 | เปลี่ยน priority / request_date | คำนวณใหม่ |
| 6 | Approve แล้ว | due_date ยังถูกต้อง |

```bash
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex06_request_sla
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
