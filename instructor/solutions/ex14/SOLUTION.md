# EX14 — เฉลย: ป้องกัน Work Order ช่วงวันซ้อนกัน

> สำหรับผู้สอนเท่านั้น

## ไฟล์ของเฉลย (แก้ baseline ทั้งหมด — สร้างด้วย `regenerate_solution_files.py`)

| ไฟล์ | การเปลี่ยนแปลง |
| --- | --- |
| `factory_training/maintenance_management/exceptions.py` | เพิ่ม `OverlappingWorkOrderError` (`http_status_code = 409`) |
| `factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py` | import exception, เรียก `validate_no_overlapping_work_order()` ใน `validate()` หลัง `validate_dates()`, เพิ่ม method |

ดู [`changes.diff`](changes.diff)

```bash
cp -R instructor/solutions/ex14/files/. ./
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex14_overlapping_work_orders
bench --site ft-test.localhost run-tests --app factory_training   # baseline ต้องยังผ่าน
```

## แนวคิดของคำตอบที่ถูก

1. **อยู่ใน controller `validate()`** — กฎ "ต้องจริงเสมอ" ต้องมีผลกับ Desk form, REST `PUT /api/resource/...`,
   service และ Data Import ไม่ใช่เฉพาะ API ตัวใดตัวหนึ่ง
2. **เรียกหลัง `validate_dates()`** — ถ้าวันที่ผิดลำดับ (end < start) ให้ error เรื่องวันที่ก่อน ข้อความจะชัดกว่า
3. **ใช้ query เดียวหา conflict** ด้วยเงื่อนไข interval overlap แบบรวมปลาย:
   `other.start <= self.end AND other.end >= self.start` + กรอง machine, `name != self.name`, `docstatus = 0`,
   `status IN (Draft, Open, In Progress)` + `LIMIT 1` — ฐานข้อมูลทำงานนี้ได้ดีกว่า Python (มี index บน `machine`)
4. **ตรวจเฉพาะเมื่อจำเป็น** — มีวันที่ครบ และ (ใบใหม่ หรือ machine/วันที่เปลี่ยน) ลด query และ lock ที่ไม่จำเป็นตอน save อื่น ๆ
   (เช่น ช่างกรอก findings)
5. **ล็อกแถว Machine (`for_update=True`) ก่อนตรวจ** — ปัญหา check-then-insert: สอง transaction ตรวจพร้อมกัน
   ต่างคนต่างไม่เห็นใบของอีกฝั่ง (ยังไม่ commit) แล้ว insert ทั้งคู่ การล็อกแถวเครื่องจักรทำให้ transaction ที่สองรอ
   จน transaction แรก commit แล้วจึงเห็นใบใหม่ ข้อแลกเปลี่ยน: การ save ใบงานของเครื่องเดียวกันถูกทำทีละรายการ (ยอมรับได้)
6. **exception เฉพาะ + 409 Conflict** — client (Vue) แยกกรณีนี้ได้จาก `exc_type`; ข้อความบอกชื่อใบที่ชน

## ตัวอย่างคำตอบที่ผิด

### ผิดแบบที่ 1 — เทียบใน Python

```python
for other in frappe.get_all("Maintenance Work Order", filters={"machine": self.machine}, fields=["*"]):
    if other.planned_start_date <= self.planned_end_date and ...
```

ดึงทุกใบของเครื่อง (รวมประวัติหลายปี) ทุกครั้งที่ save, ลืมกรอง docstatus/status, ลืมตัดตัวเอง → save ใบเดิมไม่ได้

### ผิดแบบที่ 2 — เงื่อนไข overlap ผิด

```python
.where(WorkOrder.planned_start_date.between(self.planned_start_date, self.planned_end_date))
```

จับได้แค่กรณีใบอื่น "เริ่ม" ในช่วงของเรา พลาดกรณีใบอื่นครอบช่วงของเราทั้งหมด (10–20 vs 12–13)
test `test_range_inside_another_range_is_rejected` จับได้

### ผิดแบบที่ 3 — ใช้ `<` แทน `<=`

ทำให้ช่วง 10–12 กับ 12–14 ผ่าน ทั้งที่ช่างต้องอยู่ที่เครื่องทั้งสองงานในวันที่ 12 (ธุรกิจกำหนดว่าวันที่เป็นแบบรวมปลาย)

### ผิดแบบที่ 4 — ตรวจใน API `create_work_order` อย่างเดียว

ผู้จัดการแก้วันที่ใน Desk แล้วชนกันได้ — test `test_moving_dates_into_another_range_is_rejected` (save ตรงผ่าน ORM) จับได้

## Code review checklist

- [ ] กฎอยู่ใน controller, เรียกจาก `validate()`
- [ ] query เดียว, เงื่อนไข inclusive ถูก, ตัดตัวเอง, นับเฉพาะ active
- [ ] มีการล็อก + คอมเมนต์อธิบาย race condition
- [ ] exception ใหม่ใน `exceptions.py`, 409
- [ ] baseline suite ยังผ่าน

## เกณฑ์ให้คะแนน (10)

| ส่วน | คะแนน |
| --- | --- |
| Exercise test ผ่าน | 4 |
| เงื่อนไข overlap + การกรองสถานะถูกต้อง | 2 |
| อธิบาย/ป้องกัน race condition | 2 |
| ตำแหน่งของกฎ (controller) + exception ที่ถูกต้อง | 2 |
