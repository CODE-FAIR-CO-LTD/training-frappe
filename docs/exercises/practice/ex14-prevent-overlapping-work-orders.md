# EX14 — ป้องกัน Work Order ที่ช่วงวันวางแผนซ้อนกัน

| | |
| --- | --- |
| ระดับ | ★★★ Advanced |
| บทเรียน | [Lesson 07 — Business Logic and Service Layer](../lesson_07.md) |
| เวลาโดยประมาณ | 2–4 ชั่วโมง |
| Branch ที่แนะนำ | `feature/ex14-prevent-overlapping-work-orders` |
| Exercise test | `factory_training.exercises.tests.test_ex14_overlapping_work_orders` |

## โจทย์ (Problem statement)

เครื่องจักร 1 เครื่องหยุดซ่อมได้ทีละงาน แต่ตอนนี้ระบบยอมให้วางแผน Work Order หลายใบ
ให้เครื่องเดียวกันในช่วงวันที่ทับกัน เช่น งาน Preventive วันที่ 10–12 และงาน Inspection วันที่ 11–13
ผลคือช่างสองทีมมาที่เครื่องพร้อมกัน และฝ่ายผลิตถูกแจ้งหยุดเครื่องซ้ำซ้อน

ให้เพิ่มกฎธุรกิจ: **Work Order ที่ยังทำงานอยู่ของเครื่องเดียวกัน ต้องมีช่วงวันวางแผน
(`planned_start_date` – `planned_end_date`) ไม่ซ้อนกัน**

## Requirements

1. เพิ่ม exception ใหม่ใน [`exceptions.py`](../../../factory_training/maintenance_management/exceptions.py):
   `OverlappingWorkOrderError` สืบทอดจาก `frappe.ValidationError` และมี `http_status_code = 409`
2. ตรวจกฎใน **controller** ของ Maintenance Work Order (ไม่ใช่ใน API) เพื่อให้มีผลกับทุกช่องทาง
   (Desk, REST API, service, data import)
3. นิยาม "ทับกัน": ช่วงวันแบบ **รวมวันปลายทั้งสองด้าน** — A ทับ B เมื่อ
   `A.start <= B.end` และ `A.end >= B.start` (เช่น 10–12 กับ 12–14 ทับกันที่วันที่ 12, แต่ 10–12 กับ 13–14 ไม่ทับ)
4. นับเฉพาะใบงานอื่นที่ **active**: `docstatus = 0` และ status อยู่ใน Draft / Open / In Progress
   ใบที่ Completed หรือ Cancelled ไม่นับ
5. ตรวจเฉพาะเมื่อใบปัจจุบันมีทั้ง `planned_start_date` และ `planned_end_date`
   และใบอื่นที่ไม่มีวันที่วางแผนครบ ไม่ถือว่าทับ
6. ตรวจทั้งตอนสร้างใหม่ และตอนแก้ machine / วันที่วางแผนของใบเดิม (ไม่ชนกับตัวเอง)
7. ข้อความ error ต้องบอกชื่อใบงานที่ชนกัน เพื่อให้ผู้ใช้ไปดูได้
8. ข้อนี้มีเรื่อง **concurrency**: ถ้าผู้จัดการสองคนกด Save พร้อมกัน ทั้งสอง transaction อาจตรวจผ่านพร้อมกัน
   ให้ป้องกันด้วยการล็อกแถวของ Machine ก่อนตรวจ (อธิบายในโค้ดว่าทำไม)

## พฤติกรรมที่คาดหวัง (Expected behavior)

| ใบที่มีอยู่ (active) | ใบใหม่ | ผล |
| --- | --- | --- |
| 10–12 | 11–13 | `OverlappingWorkOrderError` |
| 10–20 | 12–13 | `OverlappingWorkOrderError` (อยู่ข้างใน) |
| 10–12 | 12–14 | `OverlappingWorkOrderError` (ชนวันที่ 12) |
| 10–12 | 13–14 | ผ่าน |
| 10–12 (เครื่อง A) | 10–12 (เครื่อง B) | ผ่าน |
| ไม่มีวันที่ | 10–12 | ผ่าน |
| -2–5 แต่ Completed แล้ว | 1–3 | ผ่าน |

(ตัวเลข = จำนวนวันนับจากวันนี้)

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- [`maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py)
  — ดู `validate()`, `validate_dates()`, `validate_duplicate_work_order()` เป็นตัวอย่าง
- [`exceptions.py`](../../../factory_training/maintenance_management/exceptions.py)
- [`constants.py`](../../../factory_training/maintenance_management/constants.py) — `WorkOrderStatus.ACTIVE`
- ตัวอย่างการล็อกแถว: `create_work_order()` ใน
  [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py) (`for_update=True`)
- Exercise test: [`test_ex14_overlapping_work_orders.py`](../../../factory_training/exercises/tests/test_ex14_overlapping_work_orders.py)

## Hints

<details><summary>Hint 1 — ทำไมต้องอยู่ใน controller</summary>

ถ้าตรวจใน API อย่างเดียว ผู้จัดการที่แก้วันที่ในฟอร์ม Desk จะข้ามกฎได้ทันที
กฎที่ "ต้องจริงเสมอไม่ว่าแก้จากที่ไหน" ให้อยู่ใน `validate()` ของ controller
</details>

<details><summary>Hint 2 — เงื่อนไขทับกันใน SQL</summary>

ไม่ต้องดึงใบงานทั้งหมดมาเทียบใน Python ให้ฐานข้อมูลหาให้ด้วยเงื่อนไขเดียว:
`other.planned_start_date <= self.planned_end_date AND other.planned_end_date >= self.planned_start_date`
พร้อมกรอง machine, docstatus, status และ `name != self.name` แล้ว `limit(1)`
</details>

<details><summary>Hint 3 — ไม่ชนกับตัวเอง</summary>

ตอน `validate()` ของใบใหม่ Frappe ตั้งชื่อ (`self.name`) ให้แล้ว ดังนั้นเงื่อนไข `name != self.name` ใช้ได้ทั้งตอน insert และ update
</details>

<details><summary>Hint 4 — race condition</summary>

`frappe.db.get_value("Machine", self.machine, "name", for_update=True)` ทำ `SELECT ... FOR UPDATE`
transaction ที่สองจะรอจนกว่าตัวแรก commit/rollback แล้วค่อยตรวจ จึงเห็นใบงานของตัวแรกเสมอ
คิดด้วยว่าการล็อกนี้มีต้นทุนอะไร และควรล็อกเฉพาะเมื่อจำเป็น (มีวันที่ครบ + มีการเปลี่ยนแปลงที่เกี่ยวข้อง)
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] Exercise test `test_ex14_overlapping_work_orders` ผ่านทั้งหมด
- [ ] Baseline suite ยังผ่าน (กฎใหม่ไม่ทำให้ test เดิมพัง)
- [ ] ตรวจด้วย query เดียว ไม่ loop ใบงานใน Python
- [ ] มีคอมเมนต์อธิบายการล็อกแถว Machine
- [ ] ทดลองใน Desk: สร้าง Preventive Work Order สองใบให้ CMP-002 ช่วงวันทับกัน → เห็น error ที่อ่านเข้าใจ

## Test scenarios

| # | Scenario | ผลที่ต้องได้ |
| --- | --- | --- |
| 1 | `OverlappingWorkOrderError` | เป็น ValidationError, `http_status_code == 409` |
| 2–4 | ทับบางส่วน / อยู่ข้างใน / ชนวันเดียว | raise `OverlappingWorkOrderError` |
| 5 | วันถัดไป | ผ่าน |
| 6 | คนละเครื่อง | ผ่าน |
| 7 | ใบที่ไม่มีวันที่ | ไม่บล็อก และสร้างใบไม่มีวันที่ได้ |
| 8 | save ใบเดิมซ้ำ | ผ่าน |
| 9 | เลื่อนวันของใบหนึ่งไปทับอีกใบ | raise ตอน save |
| 10 | ใบที่ Completed แล้ว | ไม่บล็อก |
| 11 | ข้อความ error | มีชื่อใบงานที่ชน |

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex14_overlapping_work_orders
```
