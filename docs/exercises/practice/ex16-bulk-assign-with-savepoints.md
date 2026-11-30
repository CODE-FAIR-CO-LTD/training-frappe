# EX16 — Bulk Assign Technician พร้อม Savepoint ราย item

| | |
| --- | --- |
| ระดับ | ★★★ Advanced |
| บทเรียน | [Lesson 07 — Business Logic and Service Layer](../lesson_07.md) |
| เวลาโดยประมาณ | 3–4 ชั่วโมง |
| Branch ที่แนะนำ | `feature/ex16-bulk-assign-technician` |
| Exercise test | `factory_training.exercises.tests.test_ex16_bulk_assign` |

## โจทย์ (Problem statement)

ทุกเช้าวันจันทร์ ผู้จัดการต้องแจกงาน Draft 20–30 ใบให้ช่าง ตอนนี้ต้องเปิดทีละใบ
ทีม frontend ขอ API ที่ **รับรายชื่อใบงานหลายใบ + ช่าง 1 คน** แล้ว assign + release ให้ทั้งหมด

คำถามสำคัญทางธุรกิจ: ถ้าใบที่ 7 ใน 20 ใบ assign ไม่ได้ (เช่น ถูกเริ่มงานไปแล้ว) ควรทำอย่างไร?
ทีมตกลงว่า **ใบที่ทำได้ให้ทำ ใบที่ทำไม่ได้ให้รายงานกลับ** (partial success) — ไม่ใช่ล้มทั้งชุด
แต่ใบที่ล้มเหลว **ต้องไม่มีข้อมูลค้างครึ่ง ๆ กลาง ๆ** และใบอื่นต้องไม่ถูก rollback ไปด้วย

## Requirements

1. **Service** ใน [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py):
   `bulk_assign_technician(work_order_names: list[str], technician: str) -> list[dict]`
   - คืน list เรียงตามลำดับที่ส่งเข้ามา แต่ละแถว:
     `{"work_order": str, "ok": bool, "status": str | None, "error": str | None}`
   - ชื่อซ้ำในรายการ ประมวลผล **ครั้งเดียว** (คงลำดับแรกที่พบ)
   - รายการว่าง หรือเกิน **50** ใบ → `frappe.ValidationError` (ไม่ประมวลผลใบใดเลย)
   - ผู้เรียกต้องเป็นคนวางแผนงานได้ = มีสิทธิ์ **create** Maintenance Work Order → ไม่งั้น `PermissionError` ทันที
   - แต่ละใบให้เรียก `assign_technician()` ที่มีอยู่แล้ว (ไม่เขียน logic assign ใหม่)
   - error ของแต่ละใบ (เช่น สถานะไม่ถูก, ไม่พบใบงาน, ช่างไม่ถูก role) → จับไว้ใส่ใน `error` แล้วไปใบถัดไป
   - ใบที่ล้มเหลวต้องถูก rollback **เฉพาะใบนั้น** (savepoint ราย item) — ใบที่สำเร็จก่อนหน้ายังอยู่
   - error ที่จับไว้แล้ว **ต้องไม่ค้างใน `frappe.local.message_log`** (มิฉะนั้น browser จะเด้ง popup แดงทั้งที่ request สำเร็จ)
2. **API** ใน [`api/maintenance_work_order.py`](../../../factory_training/api/maintenance_work_order.py):
   `bulk_assign_technician(work_orders: list | str, technician: str) -> dict` — `methods=["POST"]`
   - รับได้ทั้ง JSON array และ JSON string (form-encoded)
   - คืน `{"results": [...], "succeeded": int, "failed": int}`

## พฤติกรรมที่คาดหวัง (Expected behavior)

```json
POST .../bulk_assign_technician
{"work_orders": ["MWO-2026-00010", "MWO-2026-00011", "MWO-2026-00003"], "technician": "ft.tech1@example.com"}

{"message": {
  "results": [
    {"work_order": "MWO-2026-00010", "ok": true,  "status": "Open", "error": null},
    {"work_order": "MWO-2026-00011", "ok": true,  "status": "Open", "error": null},
    {"work_order": "MWO-2026-00003", "ok": false, "status": "In Progress",
     "error": "A technician can only be assigned while the work order is Draft or Open (current: In Progress)."}
  ],
  "succeeded": 2, "failed": 1
}}
```

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- `assign_technician()` และ decorator `atomic()` ใน [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py)
- ตัวอย่าง savepoint ใน loop: `create_maintenance_reminders()` ใน
  [`jobs/maintenance_reminders.py`](../../../factory_training/maintenance_management/jobs/maintenance_reminders.py)
- `_parse_parts()` ใน [`api/maintenance_work_order.py`](../../../factory_training/api/maintenance_work_order.py) — ตัวอย่างการ parse input ที่เป็น JSON string
- Exercise test: [`test_ex16_bulk_assign.py`](../../../factory_training/exercises/tests/test_ex16_bulk_assign.py)

## Hints

<details><summary>Hint 1 — ห้ามครอบทั้งชุดด้วย @atomic</summary>

`@atomic` ครอบทั้งฟังก์ชัน = ถ้ามี exception หลุดออกไป ทุกใบถูก rollback ทั้งหมด ซึ่งขัดกับ requirement
สิ่งที่ต้องการคือ savepoint **ต่อใบ** — สังเกตว่า `assign_technician()` เองก็ `@atomic` อยู่แล้ว
คิดว่ามันช่วยอะไร และคุณยังต้องทำอะไรเพิ่ม (try/except ต่อใบ)
</details>

<details><summary>Hint 2 — จับ exception แบบไหน</summary>

error ทางธุรกิจของ Frappe เป็น `frappe.ValidationError` (รวม `DoesNotExistError`) และ `frappe.PermissionError`
ส่วน error อื่น (bug, database) ก็ควรถูกจับเพื่อไม่ให้ทั้งชุดล้ม แต่ต้อง `frappe.log_error()` ไว้ให้ developer เห็น
</details>

<details><summary>Hint 3 — message_log</summary>

`frappe.throw()` จะเพิ่มข้อความลง `frappe.local.message_log` ก่อน raise
ถ้าจับ exception แล้วทำงานต่อ ข้อความยังค้างอยู่และจะถูกส่งกลับเป็น `_server_messages`
จดความยาวของ `frappe.local.message_log` ก่อนประมวลผลแต่ละใบ แล้วตัดส่วนที่เพิ่มขึ้นออกเมื่อใบนั้นล้มเหลว
</details>

<details><summary>Hint 4 — test rollback ราย item อย่างไร</summary>

test จะ mock `apply_workflow` ให้ล้มเฉพาะใบที่ 2 **หลังจาก** ใบนั้นบันทึกช่างไปแล้ว
แล้วตรวจว่าใบที่ 2 ไม่มีช่างค้าง ส่วนใบที่ 1 ยังมีช่าง — อ่าน test ก่อนเขียนโค้ด
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] Exercise test `test_ex16_bulk_assign` ผ่าน
- [ ] Baseline suite ยังผ่าน
- [ ] ไม่ duplicate logic ของ `assign_technician()`
- [ ] ไม่มี `frappe.db.commit()` ใน service/API
- [ ] PR อธิบายได้ว่า "partial success + savepoint ต่อใบ" ต่างจาก "all-or-nothing" อย่างไร และเมื่อไรควรเลือกแบบไหน

## Test scenarios

| # | Scenario | ผลที่ต้องได้ |
| --- | --- | --- |
| 1 | API method | `["POST"]` |
| 2 | Draft 3 ใบ | succeeded 3, ทุกใบ Open + ช่างถูกต้อง, results ตามลำดับ |
| 3 | Draft + In Progress + ชื่อไม่มีจริง | ใบแรก ok, อีกสองใบ ok=false พร้อม error, ใบ In Progress ไม่เปลี่ยน |
| 4 | release ล้มเหลวหลังบันทึกช่าง (mock) | ใบนั้น rollback (ไม่มีช่าง, ยัง Draft), ใบก่อนหน้ายังสำเร็จ |
| 5 | error ที่จับแล้ว | `frappe.local.message_log` ว่าง |
| 6 | ชื่อซ้ำ 3 ครั้ง | ผลลัพธ์ 1 แถว |
| 7 | JSON string | ใช้ได้ |
| 8 | รายการว่าง / 51 ใบ | ValidationError |
| 9 | ช่างเรียก | PermissionError |
| 10 | ส่ง user ที่ไม่ใช่ช่าง | ทุกใบ ok=false และไม่มีใบใดถูกเปลี่ยน |

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex16_bulk_assign
```
