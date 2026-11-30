# EX12 — เฉลย: Script Report "Spare Part Usage"

> สำหรับผู้สอนเท่านั้น — อย่าส่งไฟล์นี้ให้ผู้เรียน

## ไฟล์ของเฉลย

ทั้งหมดเป็นไฟล์ใหม่ (ไม่แก้ baseline):

```
files/factory_training/maintenance_management/report/spare_part_usage/
├── __init__.py
├── spare_part_usage.json   # Script Report, ref_doctype Maintenance Work Order, roles Manager/Auditor/System Manager
├── spare_part_usage.js     # filters: from_date, to_date, spare_part
└── spare_part_usage.py     # execute() -> columns, data, None, chart
```

ตรวจเฉลย:

```bash
cp -R instructor/solutions/ex12/files/. ./
bench --site ft-test.localhost migrate          # สร้าง Report record จาก JSON
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex12_spare_part_usage_report
```

## แนวคิดของคำตอบที่ถูก (และเหตุผล)

1. **JOIN 3 ตาราง แล้ว GROUP BY ในฐานข้อมูล**
   `Maintenance Work Order Part` (แถวอะไหล่) ⨝ `Maintenance Work Order` (ได้ `docstatus`, `actual_end_date`)
   ⨝ `Spare Part` (ได้ `part_name`, `unit_of_measure` ปัจจุบัน) แล้ว `SUM(quantity)`, `SUM(amount)`,
   `COUNT(DISTINCT work_order)` — ฐานข้อมูลคืนแถวเท่าจำนวนอะไหล่ ไม่ใช่เท่าจำนวนบรรทัดในใบงานทั้งหมด
2. **`docstatus = 1` เท่านั้น** — ใบ Draft/In Progress ยังแก้ไขได้ ตัวเลขยังไม่ final; ใบ Cancelled ต้องไม่นับ
   (ถ้าใช้ `status = "Completed"` ก็ได้ผลเหมือนกันในระบบนี้ แต่ `docstatus` คือสัญญาของ framework ว่า "ล็อกแล้ว")
3. **ช่วงวันที่บน Datetime ต้องรวมทั้งวัน `to_date`** (`<= "<to_date> 23:59:59.999999"`) — test
   `test_date_filter_uses_the_completion_date` จับกรณี `to_date = วันนี้`
4. **COUNT DISTINCT** — ใบงานเดียวอาจมีอะไหล่ตัวเดียวกันหลายบรรทัด ถ้า `COUNT(*)` ตัวเลข "Work Orders" จะเกินจริง
5. **Permissions** — `frappe.qb.from_()` ไม่ใส่ permission ให้ เฉลยจึงจำกัด Roles ของ report ให้เฉพาะคนที่เห็นทุกใบงานได้อยู่แล้ว
   (`frappe.desk.query_report.run` ตรวจ role ของ report ให้) และเขียนคอมเมนต์ว่าถ้าเปิดให้ช่าง ต้องสร้างฝั่ง Work Order
   ด้วย `frappe.qb.get_query(..., ignore_permissions=False)`

## ขั้นตอนที่ผู้เรียนควรทำ

1. สร้าง Report ใน Desk (developer mode) → Frappe สร้างโฟลเดอร์ + ไฟล์ให้ (ได้ JSON ที่ถูกรูปแบบ)
2. เขียน `get_columns()` ตาม fieldname ในโจทย์
3. เขียน query ทีละขั้น รันใน `bench console` ดูผลก่อน (`print(query.get_sql())` ช่วยมาก)
4. เพิ่ม filters ใน `.js` และเงื่อนไขใน `.py`
5. เพิ่ม chart
6. `bench migrate` (ถ้าแก้ JSON มือ ต้องเปลี่ยน `modified`) แล้วรัน test

## ตัวอย่างคำตอบที่ผิด และทำไมผิด

### ผิดแบบที่ 1 — loop ใน Python (N+1)

```python
def get_data(filters):
    rows = {}
    for wo in frappe.get_all("Maintenance Work Order", filters={"docstatus": 1}, pluck="name"):
        doc = frappe.get_doc("Maintenance Work Order", wo)          # 1+ query ต่อใบงาน
        for part in doc.parts:
            row = rows.setdefault(part.spare_part, {...})
            row["total_quantity"] += part.quantity
            ...
```

ผลลัพธ์อาจถูก แต่ใบงาน 5,000 ใบ = หลายพัน query + โหลด document เต็ม ๆ ทุกใบ → report timeout
และยังข้าม filter วันที่ได้ง่าย ให้คะแนนส่วน "query efficiency" = 0 และให้ทำ EX17 ประกอบ

### ผิดแบบที่ 2 — ลืม docstatus

```python
.where(WorkOrder.status != "Cancelled")
```

นับใบ Draft/Open/In Progress ด้วย → ตัวเลขเปลี่ยนไปมาตามงานที่ยังไม่เสร็จ ฝ่ายจัดซื้อสั่งของผิด
test `test_parts_of_unfinished_work_orders_are_not_counted` จะ fail

### ผิดแบบที่ 3 — `between` กับวันที่ล้วน

```python
.where(WorkOrder.actual_end_date[filters.from_date:filters.to_date])   # หรือ between(from, to)
```

ตัดข้อมูลของวัน `to_date` ทั้งวัน (หยุดที่ 00:00:00) — bug ที่หาเจอยากที่สุดใน report ทุกระบบ

### ผิดแบบที่ 4 — `COUNT(WorkOrder.name)` ไม่ distinct

ได้จำนวน "บรรทัด" ไม่ใช่จำนวน "ใบงาน"

## Code review checklist เฉพาะข้อนี้

- [ ] ไม่มี query ใน loop
- [ ] กรอง `docstatus = 1`, วันที่รวมทั้งวัน, `COUNT DISTINCT`
- [ ] Roles ของ report ถูกต้อง และ PR อธิบายเรื่อง row-level permission
- [ ] fieldname ตรงกับโจทย์, มี chart, label แปลได้ (`_()`)
- [ ] ไม่ใช้ raw SQL string โดยไม่จำเป็น

## เกณฑ์ให้คะแนน (แนะนำ 10 คะแนน)

| ส่วน | คะแนน |
| --- | --- |
| Exercise test ผ่านทั้งหมด | 4 |
| Query ถูกต้องและมีประสิทธิภาพ (GROUP BY, ไม่มี N+1) | 3 |
| Report metadata/roles/filters ถูกต้อง | 2 |
| คุณภาพโค้ด + คำอธิบายใน PR | 1 |
