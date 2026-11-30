# Lesson 04: Frappe ORM

> ระยะเวลาโดยประมาณ: 5–6 ชั่วโมง · ต้องผ่านก่อน: [Lesson 03](lesson_03.md)
> อ่านประกอบ: [DATABASE_DESIGN.md](../DATABASE_DESIGN.md)

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ คุณจะสามารถ:

1. โหลด สร้าง แก้ไข submit cancel และลบ document ด้วย ORM (`frappe.get_doc`, `frappe.new_doc`, `insert`, `save`, `submit`, `cancel`, `reload`, `frappe.delete_doc`)
2. อ่านข้อมูลหลายแถวอย่างถูกต้องด้วย `frappe.get_list` และอธิบายความต่างกับ `frappe.get_all` (**permissions!**)
3. ใช้ `frappe.db.get_value`, `frappe.db.exists`, `frappe.db.count`, `frappe.db.get_single_value` สำหรับการอ่านแบบเบา
4. อธิบายว่าทำไม `frappe.db.set_value` / `doc.db_set` จึง "อันตราย" และใช้เมื่อไรได้
5. เขียน filters แบบต่าง ๆ (`=`, `in`, `like`, `between`, `is set`, `or_filters`) และแบ่งหน้า (`start`, `page_length`)
6. เขียน query พื้นฐานด้วย `frappe.qb` (Query Builder) และรู้ข้อจำกัดเรื่องสิทธิ์
7. เข้าใจ transaction: ใคร commit, ทำไมไม่ควร commit เอง และ `for_update` ใช้ทำอะไร

---

## 2. แนวคิด (Concepts)

### 2.1 สองชั้นของการเข้าถึงข้อมูล

```mermaid
flowchart TB
    subgraph DOC["Document API (ช้ากว่า แต่ปลอดภัย)"]
        GD[frappe.get_doc / new_doc] --> CTRL[controller hooks<br/>validate, before_save ...]
        CTRL --> PERM[permission checks]
        PERM --> DB1[(DB)]
    end
    subgraph DB["Database API (เร็ว แต่ข้ามกฎ)"]
        GV[frappe.db.get_value / exists / count] --> DB2[(DB)]
        SV[frappe.db.set_value / doc.db_set] --> DB2
        QB[frappe.qb ...] --> DB2
    end
    subgraph LIST["List API"]
        GL[frappe.get_list<br/>ตรวจสิทธิ์] --> DB3[(DB)]
        GA[frappe.get_all<br/>ไม่ตรวจสิทธิ์] --> DB3
    end
```

หลักการเลือก:

| ต้องการ... | ใช้ | เพราะ |
|---|---|---|
| เปลี่ยนข้อมูลตามกฎธุรกิจ | `doc.save()` / `doc.insert()` / `doc.submit()` | controller + permission + version history ทำงาน |
| อ่านค่า 1–2 field เร็ว ๆ | `frappe.db.get_value()` | query เดียว ไม่สร้าง object |
| อ่านหลายแถว **ในนามผู้ใช้** (API, report, UI) | `frappe.get_list()` | ใช้ Role Permission, User Permission, `permission_query_conditions` |
| อ่านหลายแถว **ในงานระบบ** (scheduler, migration) | `frappe.get_all()` | ไม่มี user ที่มีความหมาย หรือคุณตรวจสิทธิ์เองแล้ว |
| aggregate / join / CASE | `frappe.qb` หรือ `frappe.qb.get_query(..., ignore_permissions=False)` | SQL ที่ซับซ้อนแต่ยังปลอดภัยจาก SQL injection |

### 2.2 `frappe.get_doc` และ `frappe.new_doc`

```python
doc = frappe.get_doc("Machine", "CNC-001")              # โหลดจากฐานข้อมูล (ไม่ตรวจ read permission!)
doc = frappe.get_doc({"doctype": "Machine", ...})        # สร้าง object ใหม่จาก dict (ยังไม่บันทึก)
doc = frappe.new_doc("Maintenance Request")             # object ใหม่ + ใส่ค่า default ให้ทันที
```

ข้อควรรู้:
- `frappe.get_doc(doctype, name)` **ไม่ตรวจสิทธิ์ read** ถ้าโค้ดของคุณจะคืนข้อมูลให้ผู้ใช้ ให้เรียก
  `doc.check_permission("read")` เอง (ดู `_get_for_action()` ใน `services/maintenance_service.py`)
- `frappe.new_doc()` ใส่ default จาก DocType ให้ตั้งแต่ตอนสร้าง object (เช่น `status = "Draft"`, `request_date = today`)
  ส่วน `frappe.get_doc(dict)` จะได้ default ตอน `insert()`
- `doc.insert()` ตรวจสิทธิ์ `create` และ `doc.save()` ตรวจสิทธิ์ `write` เสมอ (ยกเว้นตั้ง `ignore_permissions`)

### 2.3 `frappe.get_list` vs `frappe.get_all`

พารามิเตอร์เหมือนกันทุกอย่าง ต่างกันข้อเดียว: **`get_list` ใช้สิทธิ์ของ user ปัจจุบัน, `get_all` ไม่ใช้**
(`get_all` = `get_list(..., ignore_permissions=True)`)

ผลจริงบน sample data เมื่อ login เป็น `ft.tech1@example.com`:

```python
frappe.set_user("ft.tech1@example.com")
frappe.get_list("Maintenance Work Order", pluck="name", order_by="name asc")
# ['MWO-2026-00001', 'MWO-2026-00004', 'MWO-2026-00006']        ← เฉพาะงานที่ assign ให้ tech1
frappe.get_all("Maintenance Work Order", pluck="name", order_by="name asc")
# ['MWO-2026-00001', ..., 'MWO-2026-00006']                       ← ทุกงาน! (ข้อมูลรั่ว)
```

ถ้าเขียน API ที่ใช้ `get_all` แล้วส่งผลให้ผู้ใช้ — นั่นคือช่องโหว่ความปลอดภัย (Lesson 06)

### 2.4 การอ่านแบบเบา

```python
frappe.db.get_value("Machine", "CNC-001", "machine_name")                     # 'CNC Lathe 1'
frappe.db.get_value("Machine", "CNC-001", ["machine_name", "next_maintenance_date"], as_dict=True)
# {'machine_name': 'CNC Lathe 1', 'next_maintenance_date': datetime.date(2027, 2, 14)}
frappe.db.get_value("Maintenance Request", {"machine": "CNC-001", "status": "Open"}, "name")  # filter แทน name ได้
frappe.db.exists("Machine", "CNC-001")    # 'CNC-001'   (คืนชื่อ ถ้ามี)
frappe.db.exists("Machine", "XYZ-999")    # None
frappe.db.count("Maintenance Request", {"status": "Approved"})
frappe.db.get_single_value("Maintenance Settings", "default_labor_rate")    # 350.0
```

ฟังก์ชันใน `frappe.db.*` **ไม่ตรวจสิทธิ์** เหมาะกับการใช้ภายใน controller/service (เช่น `validate_duplicate_request`
ต้องรู้ว่ามี request ซ้ำอยู่ ถึงแม้ผู้ใช้จะมองไม่เห็นก็ตาม)

### 2.5 `frappe.db.set_value` — ทางลัดที่ข้ามทุกอย่าง

```python
frappe.db.set_value("Machine", "CNC-001", "next_maintenance_date", "2025-10-26")
```

คำสั่งนี้ `UPDATE` ตรงลงฐานข้อมูล **ไม่เรียก controller, ไม่ตรวจสิทธิ์, ไม่ตรวจ mandatory/select/link,
ไม่บันทึก version** ทดลองจริงบน sample data:

| วิธี | ผล |
|---|---|
| `frappe.db.set_value(... "next_maintenance_date", <ก่อน last_maintenance_date>)` | **สำเร็จ** — ข้อมูลผิดกฎถูกเขียนลงไป |
| `doc.next_maintenance_date = <ค่าเดียวกัน>; doc.save()` | `ValidationError: Next Maintenance Date must be after the Last Maintenance Date.` |

ใช้ได้เมื่อ: field ระบบที่ไม่มีกฎ (เช่น counter), migration/patch ที่ควบคุมเอง, หรือ test ที่ต้องเตรียมสถานะ
(ตัวอย่างใน test: `frappe.db.set_value("Spare Part", part, "standard_cost", 999)` เพื่อจำลองว่าราคามาสเตอร์เปลี่ยน)
`doc.db_set(field, value)` มีพฤติกรรมเดียวกัน (ข้าม validation) แต่เรียกจาก object

### 2.6 Lifecycle methods ของ document

```python
doc.insert()     # ใหม่ → บันทึก (before_insert, validate, ...)
doc.save()       # แก้ → บันทึก (validate, before_save, on_update)
doc.submit()     # docstatus 0 → 1 (validate, before_submit, on_submit)
doc.cancel()     # docstatus 1 → 2 (before_cancel, on_cancel)
doc.reload()     # โหลดค่าล่าสุดจาก DB ทิ้งค่าในหน่วยความจำ
frappe.delete_doc("Spare Part", "TEST-01")   # ลบ (ตรวจว่าไม่มีใคร link อยู่; ลบเอกสาร submitted ไม่ได้)
```

> ในแอปนี้ `Maintenance Request` และ `Maintenance Work Order` มี Workflow — ให้เปลี่ยนสถานะผ่าน
> `frappe.model.workflow.apply_workflow(doc, "Approve")` หรือ service functions แทนการเรียก `submit()` ตรง ๆ
> (ถ้าเรียกตรง controller จะปฏิเสธถ้า status ไม่สอดคล้อง — Lesson 03 ขั้นที่ 4)

### 2.7 Child table ผ่าน ORM

```python
wo = frappe.get_doc("Maintenance Work Order", "MWO-2026-00001")
wo.parts                       # list ของ document ลูก
row = wo.parts[0]
row.doctype, row.parent, row.parentfield, row.idx
# ('Maintenance Work Order Part', 'MWO-2026-00001', 'parts', 1)
wo.append("parts", {"spare_part": "BRG-6205", "quantity": 1})   # เพิ่มแถว (บันทึกเมื่อ wo.save())
```

### 2.8 Filters

```python
frappe.get_all("Machine", filters={"status": "Active"})                                  # =
frappe.get_all("Machine", filters={"status": ["in", ["Inactive", "Retired"]]})           # in
frappe.get_all("Spare Part", filters={"part_name": ["like", "%Filter%"]})                # like
frappe.get_all("Machine", filters={"next_maintenance_date": ["between", ["2026-12-01", "2026-12-31"]]})
frappe.get_all("Maintenance Work Order", filters={"assigned_technician": ["is", "set"]})  # IS NOT NULL / ''
frappe.get_all("Maintenance Work Order",
               or_filters={"status": "Open", "total_cost": [">", 5000]})                  # OR
frappe.get_list("Machine", pluck="name", order_by="name asc", start=2, page_length=3)    # แบ่งหน้า
```

> ระวัง `between` บน **Datetime** column: `["between", ["2026-11-01", "2026-11-30"]]` จะหยุดที่ `2026-11-30 00:00:00`
> และตกหล่นข้อมูลทั้งวันสุดท้าย แอปนี้จึงมี `datetime_range_filter()` ใน
> [`queries/maintenance_queries.py`](../../factory_training/maintenance_management/queries/maintenance_queries.py)

### 2.9 Aggregate ใน Frappe v16

Frappe v16 **ไม่ยอมรับ SQL function ที่เขียนเป็น string** ใน `fields` อีกต่อไป (ป้องกัน SQL injection):

```python
frappe.get_all("Maintenance Request", fields=["status", "count(name) as total"], group_by="status")
# ValidationError: SQL functions are not allowed as strings in SELECT: count(name) as total.
#                  Use dict syntax like {'COUNT': '*'} instead.

frappe.get_all("Maintenance Request", fields=["status", {"COUNT": "*", "as": "total"}],
               group_by="status", order_by="status asc")
# [{'status': 'Approved', 'total': 5}, {'status': 'Draft', 'total': 1}, ...]
```

เอกสาร/บทความออนไลน์ที่เขียนสำหรับเวอร์ชันเก่ายังใช้แบบ string — ใช้กับ v16 ไม่ได้

### 2.10 Query Builder (`frappe.qb`)

```python
from frappe.query_builder.functions import Count

MR = frappe.qb.DocType("Maintenance Request")
query = (
    frappe.qb.from_(MR)
    .select(MR.status, Count(MR.name).as_("total"))
    .groupby(MR.status)
    .orderby(MR.status)
)
query.get_sql()
# SELECT `status`,COUNT(`name`) `total` FROM `tabMaintenance Request` GROUP BY `status` ORDER BY `status`
query.run(as_dict=True)
```

- `frappe.qb.from_(...)` **ไม่ใช้สิทธิ์ของผู้ใช้** — เหมือน `get_all`
- `frappe.qb.get_query("Maintenance Work Order", fields=[...], filters={...}, ignore_permissions=False)`
  สร้าง query ที่ **ใส่เงื่อนไขสิทธิ์ให้แล้ว** แล้วต่อ `.join()`, `.select()`, `.groupby()` ได้ตามปกติ
  ดูตัวอย่างจริงใน `get_cost_by_machine()` และ `get_technician_workload()`
- ค่าที่ผู้ใช้ส่งมาถูก parameterize ให้อัตโนมัติ — ห้ามต่อ string เข้า SQL เอง

### 2.11 Transaction: ใคร commit?

| สถานการณ์ | ใคร commit |
|---|---|
| HTTP request (Desk, REST API) | Frappe commit เมื่อ request สำเร็จ (POST/PUT/DELETE), rollback เมื่อมี exception |
| Background job | Frappe commit เมื่อ job จบสำเร็จ |
| `bench execute ...` / `bench console` | **คุณ** ต้อง `frappe.db.commit()` เอง (ดู `create_sample_data()` ใน `setup/sample_data.py`) |
| Test (`IntegrationTestCase`) | ไม่ commit — rollback เมื่อจบ test class |

จึงเป็นกฎของหลักสูตรว่า **ห้าม `frappe.db.commit()` ใน controller / service / API** —
ถ้า commit กลางทาง แล้วขั้นต่อไป fail ข้อมูลครึ่งเดียวจะถูกบันทึกถาวร

`for_update=True` (`frappe.get_doc(..., for_update=True)` หรือ `frappe.db.get_value(..., for_update=True)`)
ทำ `SELECT ... FOR UPDATE` = ล็อกแถวนั้นจนจบ transaction ใช้ป้องกัน race condition
ตัวอย่างจริง: `create_work_order()` ล็อกแถว Maintenance Request ก่อนตรวจว่ามี Work Order อยู่แล้วหรือยัง
(ถ้าสอง manager กดพร้อมกัน คนที่สองจะรอ แล้วเจอ Work Order ของคนแรก — ไม่สร้างซ้ำ)

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

- [`services/maintenance_service.py`](../../factory_training/maintenance_management/services/maintenance_service.py) — `new_doc`, `insert`, `save`, `check_permission`, `for_update`
- [`services/maintenance_cost_service.py`](../../factory_training/maintenance_management/services/maintenance_cost_service.py) — `set_unit_costs_from_master()` อ่านราคาทุก part ด้วย query เดียว
- [`queries/maintenance_queries.py`](../../factory_training/maintenance_management/queries/maintenance_queries.py) — `frappe.qb`, `frappe.qb.get_query(..., ignore_permissions=False)`
- [`doctype/maintenance_request/maintenance_request.py`](../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py) — `frappe.db.get_value`, `frappe.qb` ใน `validate_duplicate_request()`
- [`setup/sample_data.py`](../../factory_training/setup/sample_data.py) — ตัวอย่างที่ commit ถูกที่ (command-line entry point)
- `apps/frappe/frappe/__init__.py` (`get_list`, `get_all`), `apps/frappe/frappe/database/database.py` (`get_value`, `set_value`)

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

ทุกขั้นทำใน `bench --site factory-training.localhost console` และ **จบด้วย `frappe.db.rollback()`**
เพื่อไม่ให้ข้อมูลฝึกเปลี่ยน ตัวเลขในผลลัพธ์อาจต่างจากที่แสดงถ้ามีคนเพิ่มข้อมูลไปแล้ว — ให้ดู "รูปแบบ" ของผลลัพธ์

### ขั้นที่ 1 — โหลดและสำรวจ document

```python
wo = frappe.get_doc("Maintenance Work Order", "MWO-2026-00001")
wo.name, wo.status, wo.docstatus, wo.total_cost
# ('MWO-2026-00001', 'Completed', 1, 2275.0)
[(p.spare_part, p.quantity, p.amount) for p in wo.parts]
# [('BRG-6205', 2.0, 240.0), ('GRS-EP2', 0.5, 110.0)]
wo.as_dict()["machine"]
```

ตรวจผลคำนวณด้วยตัวเอง: labor 5.5 ชม. × 350 = 1,925 + parts 240 + 110 = 350 → รวม 2,275 ✔

### ขั้นที่ 2 — `new_doc` กับ default

```python
mr = frappe.new_doc("Maintenance Request")
mr.status, mr.priority, mr.request_date, mr.naming_series
# ('Draft', 'Medium', '2026-11-30', 'MR-.YYYY.-')   ← วันที่ = วันนี้ของคุณ
```

### ขั้นที่ 3 — เปรียบเทียบ `get_list` / `get_all` ในบทบาทต่าง ๆ

```python
frappe.set_user("ft.operator1@example.com")
frappe.get_list("Maintenance Request", pluck="name", order_by="name asc")
# เฉพาะ request ที่ operator1 สร้าง (If Owner) เช่น ['MR-2026-00001', 'MR-2026-00002', 'MR-2026-00004', ...]

frappe.set_user("ft.operator2@example.com")
frappe.get_list("Machine", pluck="name", order_by="name asc")
# ['CMP-001', 'PRS-001', 'PRS-002']   ← User Permission: Plant B เท่านั้น

frappe.set_user("ft.tech1@example.com")
len(frappe.get_list("Maintenance Work Order")), len(frappe.get_all("Maintenance Work Order"))
# (3, 6)  (หรือใกล้เคียง)

frappe.set_user("Administrator")
```

### ขั้นที่ 4 — ทดสอบว่า `set_value` ข้ามกฎจริง

```python
from frappe.utils import add_days, today
frappe.db.set_value("Machine", "CNC-001", "next_maintenance_date", add_days(today(), -400))
frappe.db.get_value("Machine", "CNC-001", "next_maintenance_date")    # ค่าผิดกฎถูกเขียนแล้ว!

m = frappe.get_doc("Machine", "CNC-001")
m.next_maintenance_date = add_days(today(), -400)
m.save()
# ValidationError: Next Maintenance Date must be after the Last Maintenance Date.

frappe.db.rollback()
frappe.db.get_value("Machine", "CNC-001", "next_maintenance_date")    # กลับเป็นค่าเดิม
```

### ขั้นที่ 5 — Insert → Save → Delete

```python
p = frappe.get_doc({"doctype": "Spare Part", "part_code": " l04-test ", "part_name": "Lesson 4 Part", "standard_cost": 10})
p.insert()
p.name                         # 'L04-TEST'
p.standard_cost = 12; p.save()
frappe.db.get_value("Spare Part", "L04-TEST", "standard_cost")   # 12.0
frappe.delete_doc("Spare Part", "L04-TEST")
frappe.db.exists("Spare Part", "L04-TEST")                        # None
frappe.db.rollback()
```

### ขั้นที่ 6 — Query Builder

```python
from frappe.query_builder.functions import Count, Sum
WO = frappe.qb.DocType("Maintenance Work Order")
(frappe.qb.from_(WO)
    .select(WO.machine, Count(WO.name).as_("orders"), Sum(WO.total_cost).as_("cost"))
    .where(WO.docstatus == 1)
    .groupby(WO.machine)
    .run(as_dict=True))
# [{'machine': 'CNC-001', 'orders': 1, 'cost': 2275.0}, {'machine': 'PRS-001', 'orders': 1, 'cost': 7650.0}]
```

ลองเทียบกับฟังก์ชันจริง (ซึ่งใช้ `get_query` เพื่อใส่สิทธิ์ และ join ชื่อเครื่อง):

```python
from factory_training.maintenance_management.queries.maintenance_queries import get_cost_by_machine
get_cost_by_machine()
```

---

## 5. แบบฝึกหัด (Practical Exercises)

### Drill 4.1 — เลือก API ให้ถูก
สำหรับแต่ละโจทย์ เขียนโค้ด 1–2 บรรทัด และบอกว่าทำไมเลือกวิธีนั้น:
1. หา `machine_category` ของเครื่อง `PRS-001`
2. นับ Work Order ที่ `In Progress`
3. รายชื่อ Spare Part ที่ `is_active = 0` สำหรับแสดงใน API ให้ผู้ใช้
4. ตรวจว่ามี Factory Location ชื่อ "Plant C" หรือยัง

**ผลลัพธ์ที่คาดหวัง:** (1) `frappe.db.get_value("Machine", "PRS-001", "machine_category")` → `'Hydraulic Press'`
(2) `frappe.db.count(...)` (3) `frappe.get_list(...)` เพราะเป็นข้อมูลที่ส่งให้ผู้ใช้ (4) `frappe.db.exists(...)` → `None`

### Drill 4.2 — แบ่งหน้า
เขียนโค้ดดึง Machine ทีละ 3 รายการเรียงตามชื่อ หน้า 1, 2, 3

**ผลลัพธ์ที่คาดหวัง:** ใช้ `start=0/3/6, page_length=3` หน้าแรก `['CMP-001', 'CMP-002', 'CNC-001']`, หน้าสาม มีเพียง 2 รายการ (`PRS-002`, `RBT-001`)

### Drill 4.3 — หา N+1
อ่าน `set_unit_costs_from_master()` ใน `maintenance_cost_service.py` แล้วเขียนเวอร์ชัน "ช้า" ที่เรียก
`frappe.db.get_value("Spare Part", row.spare_part, "standard_cost")` ทีละแถว อธิบายว่าถ้า work order มี 30 แถว
แต่ละเวอร์ชันส่ง query กี่ครั้ง

**ผลลัพธ์ที่คาดหวัง:** เวอร์ชันช้า 30 query, เวอร์ชันจริง 1 query (`frappe.get_all(..., filters={"name": ["in", part_names]})`)
— Lesson 11 / EX17 จะวัดด้วย `assertQueryCount`

### Drill 4.4 — aggregate แบบ v16
นับ Maintenance Request แยกตาม `priority` ด้วย `frappe.get_all` (dict syntax) และด้วย `frappe.qb` ให้ผลตรงกัน

**ผลลัพธ์ที่คาดหวัง:** list ของ dict `{'priority': ..., 'total': ...}` จากทั้งสองวิธีเท่ากัน

### แบบฝึกหัดหลัก
- ทบทวน [EX04](practice/ex04-category-default-technician.md): ใช้ `frappe.db.get_value` ดึง `default_technician` จาก Machine Category
  — อธิบายใน PR ว่าทำไมใช้ `get_value` แทน `get_doc`

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- รันขั้นที่ 1–6 ได้ และอธิบายผลลัพธ์ทุกบรรทัด
- ตอบได้ทันทีว่าเมื่อไรใช้ `get_doc` / `get_value` / `get_list` / `get_all` / `qb`
- เห็นด้วยตาตัวเองว่า `set_value` ข้าม validation และ `get_all` ข้ามสิทธิ์
- ทำ Drill 4.1–4.4 ครบ

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ผลเสีย | ทางที่ถูก |
|---|---|---|
| ใช้ `frappe.get_all` ใน API ที่คืนข้อมูลให้ผู้ใช้ | ผู้ใช้เห็นข้อมูลที่ไม่มีสิทธิ์ | `frappe.get_list` หรือ `qb.get_query(..., ignore_permissions=False)` |
| `frappe.get_doc` ใน loop ทีละแถว | N+1 queries ช้ามากเมื่อข้อมูลเยอะ | ดึงครั้งเดียวด้วย `get_all(..., filters={"name": ["in", names]})` |
| ใช้ `frappe.db.set_value` แทน `save()` เพราะ "เร็วกว่า" | ข้าม validation, permission, version history | `doc.save()` เว้นแต่มีเหตุผลชัดเจน |
| `frappe.db.commit()` ในโค้ดธุรกิจ | ข้อมูลครึ่งทางถูก commit เมื่อขั้นถัดไป fail | ให้ Frappe จัดการ transaction |
| ต่อ string เข้า SQL (`f"... where name = '{name}'"`) | SQL injection | `frappe.qb`, filters, หรือ `frappe.db.sql(query, values)` |
| `fields=["count(name) as total"]` บน v16 | `ValidationError` | `{"COUNT": "*", "as": "total"}` หรือ `frappe.qb.functions` |
| `between` วันที่บน Datetime | ตกหล่นข้อมูลวันสุดท้าย | ใส่เวลา `23:59:59.999999` (ดู `datetime_range_filter`) |
| เชื่อค่าใน object หลัง exception | object ในหน่วยความจำไม่ตรงกับ DB | `doc.reload()` |
| ลืม `frappe.set_user("Administrator")` หลังทดลองใน console | คำสั่งถัดไปทำงานด้วยสิทธิ์ผู้ใช้อื่น งงว่าทำไม PermissionError | คืนค่า user ทุกครั้ง |

---

## 8. คำถามทบทวน (Knowledge Check)

> คำตอบอยู่ที่ `instructor/answer_key/lesson_04.md`

1. `frappe.get_list` กับ `frappe.get_all` ต่างกันอย่างไร? ยกตัวอย่างสถานการณ์ที่ต้องใช้แต่ละตัวจากโค้ดในแอปนี้
2. `frappe.get_doc("Machine", "CNC-001")` ตรวจสิทธิ์ read หรือไม่? ถ้าไม่ เราต้องทำอะไรเมื่อจะส่งข้อมูลนี้ให้ผู้ใช้?
3. ทำไม `frappe.db.set_value` จึงทำให้ `next_maintenance_date` ผิดกฎได้ แต่ `doc.save()` ทำไม่ได้? บอกมาอย่างน้อย 3 สิ่งที่ `set_value` ข้าม
4. ใน `validate_duplicate_request()` ทำไมจึงใช้ query ที่ไม่ตรวจสิทธิ์ (`frappe.qb`) ทั้งที่ผู้ใช้อาจมองไม่เห็น request ของคนอื่น?
5. เขียน filters สำหรับ "Work Order ที่มี technician แล้ว และ status เป็น Open หรือ In Progress"
6. ทำไม Frappe v16 จึงห้าม `fields=["sum(total_cost) as cost"]`? เขียนแบบที่ถูกต้อง
7. ถ้าเขียนสคริปต์ `bench execute` ที่สร้าง Machine 10 เครื่องแต่ลืม `frappe.db.commit()` จะเกิดอะไรขึ้น? แล้วทำไมใน service function เราห้าม commit?
8. `for_update=True` ใน `create_work_order()` ป้องกันปัญหาอะไร? ถ้าไม่มี อธิบายลำดับเหตุการณ์ที่ทำให้เกิด Work Order ซ้ำ
9. `frappe.qb.from_(...)` กับ `frappe.qb.get_query(..., ignore_permissions=False)` ต่างกันอย่างไรในแง่ความปลอดภัย?

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] ทำขั้นที่ 1–6 ครบ และจบทุก session ด้วย `frappe.db.rollback()`
- [ ] Drill 4.1–4.4 ถูกต้อง พร้อมเหตุผล
- [ ] อธิบายความเสี่ยงของ `get_all`, `set_value`, `commit` ได้ชัดเจน
- [ ] เขียน Query Builder ที่มี `where`, `groupby`, aggregate ได้
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 7 จาก 9 ข้อ
