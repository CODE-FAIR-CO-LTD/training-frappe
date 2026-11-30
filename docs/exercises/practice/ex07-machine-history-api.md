# EX07 — Custom API: ประวัติการซ่อมของเครื่องจักร (GET + Pagination)

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Intermediate | [Lesson 05](../lesson_05.md) | 1.5–2 ชั่วโมง | `feature/machine-history-api` |

## โจทย์ (Problem Statement)

ทีมพัฒนา Mobile App ของช่างต้องการ API เดียวที่ส่ง **ประวัติการซ่อมของเครื่องจักร** พร้อมอะไหล่ที่ใช้
แบบแบ่งหน้า (pagination) เพื่อแสดงบนมือถือทีละ 20 รายการ — การเรียก REST API มาตรฐานหลายครั้ง
(Work Order 1 ครั้ง + Parts อีก N ครั้ง) ช้าเกินไปบนเครือข่ายในโรงงาน

## ข้อกำหนด (Requirements)

สร้างไฟล์ใหม่ `factory_training/api/machine.py` และฟังก์ชัน

```python
@frappe.whitelist(methods=["GET"])
def get_machine_history(machine: str, start: int = 0, page_length: int = 20) -> dict: ...
```

1. เป็น **GET เท่านั้น** (อ่านข้อมูล ไม่เปลี่ยนแปลงข้อมูล)
2. คืนค่า (response contract):
   ```json
   {
     "machine": "CNC-001",
     "machine_name": "CNC Lathe 1",
     "start": 0,
     "page_length": 20,
     "has_more": false,
     "work_orders": [
       {
         "name": "MWO-2026-00001", "status": "Completed", "maintenance_type": "Corrective",
         "maintenance_request": "MR-2026-00001", "technician_name": "Anan Technician",
         "actual_start_date": "...", "actual_end_date": "...", "labor_hours": 5.5, "total_cost": 2275.0,
         "parts": [{"spare_part": "BRG-6205", "part_name": "...", "quantity": 2.0, "amount": 240.0}]
       }
     ]
   }
   ```
3. รวมเฉพาะ Work Order ที่ **Completed หรือ Cancelled** (docstatus 1 และ 2) ของเครื่องนั้น เรียง `actual_end_date` ใหม่สุดก่อน
4. Pagination: `start` (offset) และ `page_length`; `has_more = true` เมื่อยังมีหน้าถัดไป
5. Input validation: `page_length` ต้องอยู่ระหว่าง 1–100 และ `start >= 0` → ไม่เช่นนั้น `frappe.ValidationError`
6. เครื่องจักรที่ไม่มีอยู่ → `frappe.DoesNotExistError` (HTTP 404)
7. **ห้าม N+1 query**: ดึงอะไหล่ของทุก Work Order ในหน้านั้นด้วย query เดียว
8. ใช้ query ที่ **เคารพ permission** (`frappe.qb.get_query(..., ignore_permissions=False)`) — รายละเอียดเรื่อง permission เพิ่มเติมอยู่ใน EX08

## พฤติกรรมที่คาดหวัง (Expected Behavior)

```bash
curl -s -b cookies.txt \
  "http://factory-training.localhost/api/method/factory_training.api.machine.get_machine_history?machine=CNC-001&page_length=2"
# {"message": {"machine": "CNC-001", ..., "has_more": false, "work_orders": [...]}}
```

เรียกด้วย POST → Frappe ตอบ error เพราะอนุญาตเฉพาะ GET

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- ตัวอย่าง API แบบ GET: [`factory_training/api/dashboard.py`](../../../factory_training/api/dashboard.py)
- ตัวอย่าง query ที่ดึง parts ทีเดียว: `get_machine_history()` ใน [`queries/maintenance_queries.py`](../../../factory_training/maintenance_management/queries/maintenance_queries.py) (ยังไม่มี pagination)
- exercise test: [`test_ex07_machine_history_api.py`](../../../factory_training/exercises/tests/test_ex07_machine_history_api.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — รู้ได้อย่างไรว่ามีหน้าถัดไป?</summary>

ขอข้อมูลมา `page_length + 1` แถว ถ้าได้ครบ แปลว่ามีหน้าถัดไป แล้วตัดแถวสุดท้ายทิ้งก่อนส่งกลับ (ไม่ต้อง `COUNT(*)` อีกรอบ)
</details>

<details><summary>คำใบ้ 2 — get_query รองรับอะไรบ้าง?</summary>

`frappe.qb.get_query(doctype, fields=[...], filters={...}, order_by="...", limit=..., offset=..., ignore_permissions=False)`
คืน Query Builder object แล้วเรียก `.run(as_dict=True)`
</details>

<details><summary>คำใบ้ 3 — Type hints คือ input validation ชั้นแรก</summary>

`start: int` ทำให้ Frappe ปฏิเสธ `start=abc` ให้เองก่อนเข้าฟังก์ชัน (`FrappeTypeError`) — แต่ "ช่วงค่าที่ถูกต้อง" ยังต้องตรวจเอง
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] `methods=["GET"]` และ response ตรงตาม contract
- [ ] Pagination และ `has_more` ถูกต้อง, เรียงใหม่สุดก่อน
- [ ] จำนวน query ไม่เพิ่มตามจำนวน Work Order (ไม่มี N+1)
- [ ] API บาง (thin): ไม่มี business rule ที่ควรอยู่ใน controller
- [ ] มีตัวอย่าง curl ใน PR description
- [ ] exercise test `test_ex07_machine_history_api` ผ่าน และ baseline tests ยังผ่าน

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | whitelisted + GET only | ผ่าน |
| 2 | เครื่องที่ไม่มีประวัติ | `work_orders = []`, `has_more = false` |
| 3 | มี WO ที่ Completed และ WO ที่ยัง Open | แสดงเฉพาะ Completed พร้อม parts และ total_cost |
| 4 | WO 3 ใบที่เสร็จคนละเวลา | ใหม่สุดก่อน |
| 5 | 3 รายการ, page_length = 2 | หน้าแรก 2 + `has_more`, หน้าสอง 1 |
| 6 | page_length 0 / 101, start -1 | `frappe.ValidationError` |
| 7 | machine ไม่มีอยู่ | `frappe.DoesNotExistError` |

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex07_machine_history_api
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
