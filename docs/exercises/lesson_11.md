# Lesson 11: Reports and Testing

> ระยะเวลาโดยประมาณ: 1.5 วัน (Reports ครึ่งวัน, Testing หนึ่งวัน)
> ก่อนเริ่มบทนี้ควรผ่าน Lesson 04 (ORM), Lesson 06 (Permissions) และ Lesson 10 (Background Jobs)

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ ผู้เรียนจะสามารถ:

**Reports**

1. เลือกประเภท report ได้ถูก: **Report Builder**, **Query Report**, **Script Report** และอธิบายข้อจำกัดด้านสิทธิ์ของแต่ละแบบ
2. เขียน query ด้วย **Frappe Query Builder** (`frappe.qb`) ทั้งแบบไม่ตรวจสิทธิ์ และแบบตรวจสิทธิ์ (`frappe.qb.get_query(..., ignore_permissions=False)`) รวมถึง JOIN, GROUP BY, `Sum`, `Count`, `Case`
3. ทำ aggregation ใน database แทนใน Python และหลีกเลี่ยง **N+1 query**
4. สร้าง Script Report ที่มี columns, data, chart และ report summary

**Testing**

5. อธิบายความต่างของ **Unit test** กับ **Integration test** ใน Frappe (`UnitTestCase`, `IntegrationTestCase`)
6. รัน test ทั้งแอป / ราย DocType / ราย module และอ่านผลลัพธ์ที่ fail ได้
7. เขียน test ที่ใช้ **ข้อมูลควบคุม** (controlled test data), รันในนาม **ผู้ใช้จริง**, ใช้ `assertRaises` กับ exception ที่เจาะจง, ใช้ **mock** และ `assertQueryCount`
8. ใช้ระบบ **exercise tests** (ข้ามโดยค่าเริ่มต้น) ในการทำแบบฝึกหัด

---

## 2. แนวคิด (Concepts) — ส่วน A: Reports

### 2.1 รายงานสามประเภท

| ประเภท | สร้างอย่างไร | ข้อดี | ข้อจำกัดสำคัญ | ใช้เมื่อ |
|---|---|---|---|---|
| **Report Builder** | ใน Desk: list view → เมนู → Report view → Save As (ไม่ต้องเขียนโค้ด) | เร็ว, ผู้ใช้ทำเองได้, **ใช้สิทธิ์ของ list ปกติ** | ทำได้แค่ filter/group by/sum พื้นฐานของ DocType เดียว (+child) | ผู้ใช้ต้องการ "มุมมองตาราง" ที่บันทึกไว้ |
| **Query Report** | SQL ใน JSON (`"query"`) + JS filters | เขียนง่ายถ้ารู้ SQL | **ไม่มี row-level permission** (ไม่ใช้ User Permissions, ไม่ใช้ `permission_query_conditions`), ไม่มี Python logic / chart | รายงานสรุปสำหรับ role ที่เห็นข้อมูลทั้งหมดอยู่แล้ว |
| **Script Report** | Python `execute(filters)` + JS filters | ยืดหยุ่นที่สุด, ตรวจสิทธิ์ได้, มี chart/summary | ต้องเขียนโค้ดและ test | ส่วนใหญ่ของงานจริง |

ไฟล์ของ standard report อยู่ใน `maintenance_management/report/<report_name>/`:

```text
work_order_status_report/
├── __init__.py
├── work_order_status_report.json   # metadata: report_type, ref_doctype, roles, (query สำหรับ Query Report)
├── work_order_status_report.py     # execute(filters) — เฉพาะ Script Report
└── work_order_status_report.js     # filters และ formatter ฝั่ง browser
```

ใครเปิด report ได้? ต้องผ่าน **สองชั้น**: (1) มี role อยู่ใน `roles` ของ report JSON และ (2) มีสิทธิ์ `report` บน `ref_doctype` ข้อมูล **แถวไหน** ที่เห็น ขึ้นกับว่า query ของ report ตรวจสิทธิ์หรือไม่

### 2.2 รายงานทั้ง 5 ของระบบ

| Report | ประเภท | เทคนิคที่สาธิต | Roles |
|---|---|---|---|
| Maintenance Request Summary | Query Report | SQL `SUM(CASE ...)`, `GROUP BY`, filter `%(from_date)s` | Manager, Auditor, System Manager |
| Work Order Status Report | Script Report | `frappe.qb.get_query(..., ignore_permissions=False)`, chart, report summary, JS formatter | Manager, Auditor, Technician, System Manager |
| Machine Maintenance History | Script Report | 2 query ไม่ว่ามีกี่ใบสั่งงาน (ไม่มี N+1) | Manager, Auditor, Technician, System Manager |
| Maintenance Cost by Machine | Script Report | JOIN + `Sum`/`Count` + `groupby`, stacked bar chart, `add_total_row` | Manager, Auditor, System Manager |
| Technician Workload Report | Script Report | conditional aggregation `Sum(Case().when(...))` | Manager, Auditor, System Manager |

สังเกตว่า **Query Report ให้ Technician ไม่ได้** เพราะ SQL ดิบจะแสดงทุกแถว — ช่างจะเห็นคำขอของทุกคน ส่วน Work Order Status Report ให้ช่างได้ เพราะ query ใช้ `ignore_permissions=False` → ช่างเห็นเฉพาะงานของตัวเองอัตโนมัติ (test: `test_work_order_status_report_respects_row_level_permissions`)

### 2.3 Query Report: SQL ใน JSON

[`maintenance_request_summary.json`](../../factory_training/maintenance_management/report/maintenance_request_summary/maintenance_request_summary.json) เก็บ SQL นี้:

```sql
SELECT
	mr.machine AS "Machine:Link/Machine:130",
	mr.machine_name AS "Machine Name:Data:200",
	COUNT(*) AS "Total Requests:Int:120",
	SUM(CASE WHEN mr.status = 'Open' THEN 1 ELSE 0 END) AS "Open:Int:80",
	...
	SUM(CASE WHEN mr.priority IN ('High', 'Urgent') THEN 1 ELSE 0 END) AS "High or Urgent:Int:120"
FROM `tabMaintenance Request` mr
WHERE mr.request_date BETWEEN %(from_date)s AND %(to_date)s
	AND mr.status != 'Cancelled'
GROUP BY mr.machine, mr.machine_name
ORDER BY COUNT(*) DESC, mr.machine
```

- ชื่อ column รูปแบบ `"Label:Fieldtype/Options:Width"` บอก Desk ว่าจะแสดงอย่างไร
- ผลลัพธ์ที่ได้จาก `frappe.desk.query_report.run()` เป็น **dict** ที่ key คือ label แบบ scrub: `"Total Requests"` → `total_requests` (ถ้าตั้ง label `"High / Urgent"` จะกลายเป็น `high_/_urgent` ซึ่งใช้ยาก — เราจึงใช้ "High or Urgent")
- ทุก `%(name)s` ต้องมี filter ใน JS ที่ **มีค่าเสมอ** (`reqd: 1` + `default`) ไม่อย่างนั้น query พัง
- **แก้ JSON ด้วยมือแล้วต้องเปลี่ยน `modified`** — `bench migrate` import JSON ใหม่เฉพาะเมื่อ timestamp เปลี่ยน (เราเจอปัญหานี้จริงตอนเปลี่ยน label)

### 2.4 Query Builder สองแบบ

**แบบที่ 1 — `frappe.qb.from_(...)`** เป็น SQL builder (ใช้ไลบรารี pypika) **ไม่ตรวจสิทธิ์ใด ๆ** เหมาะกับโค้ดระบบ เช่นดึงอะไหล่ทั้งหมดของหลายใบสั่งงาน:

```python
	Part = frappe.qb.DocType(MAINTENANCE_WORK_ORDER_PART)
	parts = (
		frappe.qb.from_(Part)
		.select(Part.parent, Part.spare_part, Part.part_name, Part.quantity, Part.unit_cost, Part.amount)
		.where(Part.parenttype == MAINTENANCE_WORK_ORDER)
		.where(Part.parent.isin([wo.name for wo in work_orders]))
		.orderby(Part.idx)
		.run(as_dict=True)
	)
```

(ปลอดภัยเพราะ `work_orders` ที่ใช้ใน `isin(...)` ผ่านการตรวจสิทธิ์มาแล้วจาก query แรก)

**แบบที่ 2 — `frappe.qb.get_query(doctype, ..., ignore_permissions=False)`** เป็น query engine ของ Frappe v16 ที่ **ใส่เงื่อนไขสิทธิ์ให้** (Role Permissions, User Permissions, `permission_query_conditions` hook) แล้วคืน Query Builder object ที่เราต่อ JOIN / aggregate ได้:

```python
	query = (
		frappe.qb.get_query(
			MAINTENANCE_WORK_ORDER,
			fields=["machine"],
			filters=filters,
			ignore_permissions=False,
		)
		# Extend the permission-aware query with a JOIN and aggregates.
		.join(Machine)
		.on(Machine.name == WorkOrder.machine)
		.select(
			Machine.machine_name,
			Machine.machine_category,
			Count(WorkOrder.name).as_("work_orders"),
			Sum(WorkOrder.total_labor_cost).as_("labor_cost"),
			Sum(WorkOrder.total_parts_cost).as_("parts_cost"),
			Sum(WorkOrder.total_cost).as_("total_cost"),
		)
		.groupby(WorkOrder.machine, Machine.machine_name, Machine.machine_category)
		.orderby(Sum(WorkOrder.total_cost), order=frappe.qb.desc)
	)
```

> **Frappe v16:** ห้ามเขียนฟังก์ชัน SQL เป็น string ใน `fields` เช่น `fields=["count(name) as total"]` จะ error "SQL functions are not allowed as strings in SELECT" ให้ใช้ dict `{"COUNT": "*", "as": "count"}` (ดู `count_by_status()`) หรือฟังก์ชันของ Query Builder (`Count`, `Sum`)

**Conditional aggregation** — นับหลายสถานะในการอ่านตารางรอบเดียว:

```python
	def count_status(status: str, alias: str):
		# SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END) AS open
		return Sum(Case().when(WorkOrder.status == status, 1).else_(0)).as_(alias)
```

### 2.5 กับดักเรื่องวันที่: `between` บน Datetime

`["between", ["2026-11-01", "2026-11-30"]]` บน field ชนิด **Datetime** จะหยุดที่ `2026-11-30 00:00:00` → งานที่เสร็จระหว่างวันสุดท้ายหายไปเงียบ ๆ ระบบนี้จึงมี helper:

```python
def datetime_range_filter(from_date: str | None, to_date: str | None) -> list | None:
	start = f"{from_date} 00:00:00" if from_date else None
	end = f"{to_date} 23:59:59.999999" if to_date else None
	...
```

### 2.6 N+1 query และ `assertQueryCount`

**N+1** คือรูปแบบ "query หนึ่งครั้งเพื่อหา N รายการ แล้ว query อีก N ครั้งในลูป" ทำงานเร็วตอนข้อมูลน้อย แต่ช้าลงเป็นเส้นตรงเมื่อข้อมูลโต `get_machine_history()` ใช้ **2 query เสมอ** (ใบสั่งงาน 1 + อะไหล่ทั้งหมด 1) แล้วจัดกลุ่มใน Python:

```python
	parts_by_work_order: dict[str, list] = {}
	for part in parts:
		parts_by_work_order.setdefault(part.parent, []).append(part)
```

พิสูจน์ด้วย test ([`tests/test_reports.py`](../../factory_training/maintenance_management/tests/test_reports.py)):

```python
	def test_machine_history_does_not_run_one_query_per_work_order(self):
		"""N+1 check: the number of queries must not grow with the number of work orders."""
		machine = self.make_machine().name
		for _ in range(3):
			self.make_completed_work_order(self.make_approved_request(machine))

		with self.set_user(self.manager), self.assertQueryCount(4):
			history = get_machine_history(machine)
```

(ตัวเลข 4 เผื่อ query เล็ก ๆ ที่ระบบสิทธิ์ใช้ ถ้าเขียนแบบ N+1 จะเกิน 4 ทันทีเมื่อมี 3 ใบขึ้นไป)

### 2.7 Dashboard data API

[`api/dashboard.py`](../../factory_training/api/dashboard.py) → `get_dashboard_summary()` รวมตัวเลขจาก query เดียวกับ report แต่ **แต่ละส่วนจะใส่เฉพาะเมื่อผู้ใช้มีสิทธิ์อ่าน**:

```python
	if frappe.has_permission(MAINTENANCE_WORK_ORDER, "read"):
		summary["work_orders_by_status"] = count_by_status(MAINTENANCE_WORK_ORDER)
		...
```

ผลคือ API เดียวให้ตัวเลขที่ต่างกันตามผู้ใช้: ช่างเห็นนับเฉพาะงานของตัวเอง, Maintenance User ไม่ได้ส่วน work order เลย (test: `test_summary_is_permission_aware`, `test_operator_summary_has_no_work_order_section`)

---

## 2. แนวคิด (Concepts) — ส่วน B: Testing

### 2.8 Unit test vs Integration test

| | `UnitTestCase` | `IntegrationTestCase` |
|---|---|---|
| import จาก | `frappe.tests` | `frappe.tests` |
| ใช้ database | ไม่ควร | ใช่ (site จริง) |
| rollback | — | rollback ทั้งหมดเมื่อจบ **แต่ละ test class** |
| เหมาะกับ | ฟังก์ชันคำนวณล้วน ๆ, utils | controller, service, API, permission, workflow, report |

ในแอป Frappe ส่วนใหญ่เป็น integration test เพราะกฎทางธุรกิจผูกกับ DocType, สิทธิ์ และฐานข้อมูล

### 2.9 คำสั่งรัน test

```bash
# ทั้งแอป (baseline — ต้องผ่านทุกครั้งก่อนเปิด PR)
bench --site ft-test.localhost run-tests --app factory_training

# ราย DocType (test ในโฟลเดอร์ doctype)
bench --site ft-test.localhost run-tests --doctype "Maintenance Work Order"

# ราย module
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_reports

# test เดียว
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_reports \
  --test test_cost_by_machine_aggregates_completed_work
```

**ทำไมใช้ site แยก `ft-test.localhost`?** test สร้างและลบข้อมูลจำนวนมาก (และ Frappe อาจ commit test records บางชนิด) site พัฒนาที่มี sample data จึงไม่ควรใช้รัน test site ทดสอบต้องตั้ง `allow_tests` (`bench --site ft-test.localhost set-config allow_tests true`)

### 2.10 ทัวร์ test suite

| ไฟล์ | พิสูจน์อะไร |
|---|---|
| `doctype/machine/test_machine.py` | code normalisation, unique, วันที่, ห้าม retire เครื่องที่มีงานค้าง |
| `doctype/spare_part/test_spare_part.py` | กฎแบบ declarative (`non_negative`, `unique`, `reqd`) |
| `doctype/maintenance_request/test_maintenance_request.py` | requested_by, Draft เสมอ, duplicate request, status ↔ docstatus |
| `doctype/maintenance_work_order/test_maintenance_work_order.py` | ต้นทุน, snapshot ราคา, quantity, วันที่, duplicate work order, ช่าง |
| `tests/test_workflow.py` | ทุก transition, self approval, cancel, amend, idempotency |
| `tests/test_api.py` | response shape, input validation, HTTP methods, Guest, type validation, dashboard |
| `tests/test_permissions.py` | If Owner, row-level ของช่าง, permlevel, User Permission, regression test ช่องโหว่ |
| `tests/test_transactions.py` | savepoint rollback, lock `FOR UPDATE`, duplicate prevention |
| `tests/test_jobs.py` | scheduler, job, dedupe, error logging, doc_events, after-commit |
| `tests/test_reports.py` | ทั้ง 5 reports + N+1 check |

### 2.11 หลักการเขียน test ในโปรเจกต์นี้

ดู [`tests/utils.py`](../../factory_training/maintenance_management/tests/utils.py):

1. **Controlled data** — ทุก test class สร้างผู้ใช้และ master data ของตัวเอง ด้วยชื่อสุ่ม (`unique("TM-")`) ไม่พึ่ง sample data ไม่ชนกัน
2. **ไม่ commit** — `IntegrationTestCase` rollback ให้เมื่อจบ class
3. **ผู้ใช้จริง** — action รันในนามคนที่ทำจริง:
   ```python
   with self.set_user(self.technician):
       service.start_maintenance(work_order.name)
   ```
   Administrator ข้ามการตรวจสิทธิ์เกือบทั้งหมด — test ที่รันเป็น Administrator อย่างเดียวจะไม่เจอบั๊กเรื่องสิทธิ์
4. **Exception ที่เจาะจง** — `assertRaises(IncompleteWorkOrderError)` ดีกว่า `assertRaises(Exception)` เพราะพิสูจน์ว่าพัง "ด้วยเหตุผลที่ถูก"
5. **Helpers ที่อ่านเป็นภาษาธุรกิจ** — `make_approved_request()`, `make_started_work_order()`, `make_completed_work_order()`
6. **Regression test** — เมื่อเจอบั๊ก ให้เขียน test ที่ fail ก่อนแก้ แล้วผ่านหลังแก้ ตัวอย่างจริง: `test_technician_cannot_take_over_a_work_order_by_sending_their_own_name` ซึ่งเราพิสูจน์แล้วว่า **fail** กับโค้ดเวอร์ชันที่มีช่องโหว่ และ **ผ่าน** หลังแก้ `permissions.py`

### 2.12 Mock — แทนที่ส่วนที่ไม่ต้องการให้ทำงานจริง

```python
from unittest.mock import patch

with patch("frappe.enqueue") as enqueue:
    maintenance_reminders.send_upcoming_maintenance_reminders()
enqueue.assert_called_once()
```

ใช้ mock เมื่อ: ต้องการตรวจว่า "จะเรียกอะไร" (job, email), หรือจำลองความล้มเหลว (`side_effect=...`) **อย่า** mock ส่วนที่คุณต้องการทดสอบเอง (เช่น mock controller แล้วบอกว่า validation ผ่าน)

### 2.13 Exercise tests

แบบฝึกหัดส่วนใหญ่มี test อยู่แล้วใน `factory_training/exercises/tests/` ซึ่ง **fail โดยตั้งใจ** จนกว่าคุณจะทำแบบฝึกหัดเสร็จ จึงถูก **ข้าม (skip)** ไว้โดยค่าเริ่มต้นผ่าน decorator `@exercise("EXnn")` ใน [`exercises/tests/base.py`](../../factory_training/exercises/tests/base.py)

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex12_spare_part_usage_report
bench --site ft-test.localhost set-config enable_exercise_tests 0
```

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

| ไฟล์ | บทบาท |
|---|---|
| [`.../report/`](../../factory_training/maintenance_management/report/) | ทั้ง 5 reports (`.json`, `.py`, `.js`) |
| [`.../queries/maintenance_queries.py`](../../factory_training/maintenance_management/queries/maintenance_queries.py) | Query Builder ที่ใช้ร่วมกันระหว่าง report, dashboard และ scheduler |
| [`factory_training/api/dashboard.py`](../../factory_training/api/dashboard.py) | Dashboard data API (`GET`) |
| [`.../tests/utils.py`](../../factory_training/maintenance_management/tests/utils.py) | `MaintenanceTestCase` + helpers |
| [`.../tests/`](../../factory_training/maintenance_management/tests/) และ `doctype/*/test_*.py` | baseline test suite |
| [`factory_training/exercises/tests/base.py`](../../factory_training/exercises/tests/base.py) | gate ของ exercise tests |
| Frappe: `apps/frappe/frappe/database/query.py` | `get_query()` (engine ของ v16) |
| Frappe: `apps/frappe/frappe/tests/classes/integration_test_case.py` | `IntegrationTestCase`, `assertQueryCount` |

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

### Step 1 — เปิดรายงานในนามผู้ใช้ต่างคน

1. Login เป็น `ft.manager@example.com` เปิด `/app/query-report/Work Order Status Report` เห็นใบสั่งงานทุกใบ, chart, summary cards
2. Login เป็น `ft.tech1@example.com` เปิดรายงานเดียวกัน → เห็นเฉพาะงานของตัวเอง
3. ในนาม `ft.tech1@example.com` ลองเปิด `/app/query-report/Maintenance Request Summary` → ไม่มีสิทธิ์ (role ไม่อยู่ในรายงาน)
4. ในนาม `ft.auditor@example.com` เปิด `/app/query-report/Maintenance Cost by Machine` เลือก filter ตั้งแต่ต้นปี → ดูแถว Total ท้ายตาราง (`add_total_row`)
5. เปิด Machine `CNC-001` → ปุ่ม **Maintenance History** → รายงาน Machine Maintenance History พร้อมอะไหล่ที่ใช้

### Step 2 — สร้าง Report Builder report โดยไม่เขียนโค้ด

1. ในนาม `ft.manager@example.com` เปิด `/app/maintenance-work-order/view/report`
2. เลือก columns: Machine, Status, Assigned Technician, Total Cost → Group By: Machine → แสดงผลรวม Total Cost
3. เมนู → **Save As** ชื่อ "My Cost View"
4. เปรียบเทียบ: ถ้าเปิดในนาม `ft.tech1@example.com` จะเห็นข้อมูลอะไร? (คำตอบ: เฉพาะงานของตัวเอง เพราะ Report Builder ใช้สิทธิ์ของ list ปกติ)

### Step 3 — เล่น Query Builder ใน console

```bash
bench --site factory-training.localhost console
```

```python
WO = frappe.qb.DocType("Maintenance Work Order")
from frappe.query_builder.functions import Count, Sum

# (ก) ไม่ตรวจสิทธิ์
(frappe.qb.from_(WO).select(WO.status, Count(WO.name).as_("n")).groupby(WO.status)).run(as_dict=True)

# (ข) ดู SQL ที่ถูกสร้าง
print(frappe.qb.from_(WO).select(WO.status, Count(WO.name)).groupby(WO.status))

# (ค) ตรวจสิทธิ์ ในนามช่าง
frappe.set_user("ft.tech1@example.com")
q = frappe.qb.get_query("Maintenance Work Order", fields=["status", {"COUNT": "*", "as": "n"}],
                        group_by="status", ignore_permissions=False)
print(q)            # สังเกต WHERE ... assigned_technician = 'ft.tech1@example.com'
q.run(as_dict=True)

# (ง) ลองแบบที่ v16 ไม่อนุญาต
frappe.qb.get_query("Maintenance Work Order", fields=["count(name) as n"]).run()
```

ผลลัพธ์ที่คาดหวัง: (ก) นับทุกสถานะ, (ค) SQL มีเงื่อนไขช่างจาก hook `work_order_query_conditions` และนับเฉพาะงานของ tech1, (ง) `ValidationError: SQL functions are not allowed as strings in SELECT ...`

### Step 4 — เรียก report จาก Python (เหมือนที่ test ทำ)

```python
frappe.set_user("ft.manager@example.com")
from frappe.desk.query_report import run
r = run("Maintenance Cost by Machine", filters={"from_date": "2026-01-01", "to_date": frappe.utils.today()})
r["columns"][0], r["result"][:2]
```

ดูว่าแต่ละแถวเป็น dict ที่มี `machine`, `labor_cost`, `parts_cost`, `total_cost`

### Step 5 — รัน test และอ่านผลลัพธ์

```bash
bench --site ft-test.localhost run-tests --app factory_training
```

ผลที่คาดหวัง: บรรทัดสุดท้าย `OK (skipped=...)` — test ของแอปทั้งหมดผ่าน และ exercise tests ถูกข้าม

**ทำให้ test fail โดยตั้งใจ** (เพื่อฝึกอ่าน output): เปิด `services/maintenance_cost_service.py` เปลี่ยน `doc.total_cost = ... total_labor_cost + doc.total_parts_cost` เป็น `... total_labor_cost` (ลืมค่าอะไหล่) แล้วรัน:

```bash
bench --site ft-test.localhost run-tests --doctype "Maintenance Work Order"
```

อ่าน `FAIL: test_costs_are_calculated_from_labor_and_parts` และ `AssertionError: 750.0 != 1551` → ย้อนกลับไปดูว่า test คาดหวังอะไร จากนั้น **แก้กลับ** และรันอีกครั้งให้ผ่าน

### Step 6 — เขียน test แรกของคุณ

เพิ่ม test ใน `tests/test_reports.py` (ใน class `TestReports`) ที่พิสูจน์ว่า Maintenance Cost by Machine **ไม่นับ** ใบสั่งงานที่ยังไม่เสร็จ:

```python
	def test_cost_by_machine_ignores_unfinished_work(self):
		machine = self.make_machine().name
		self.make_started_work_order(self.make_approved_request(machine))   # In Progress
		with self.set_user(self.manager):
			result = run_report("Maintenance Cost by Machine", filters={"from_date": today(), "to_date": today()})
		self.assertNotIn(machine, rows_by(result, "machine"))
```

รันเฉพาะ test นี้ด้วย `--test` แล้วรันทั้ง module ทั้งหมดต้องผ่าน (ถ้าไม่ต้องการเก็บไว้ ให้ลบออกก่อน commit)

---

## 5. แบบฝึกหัด (Practical Exercises)

### แบบฝึกสั้นในบทเรียน

1. **เลือกประเภท report** — สำหรับความต้องการ 4 ข้อต่อไปนี้ เลือก Report Builder / Query Report / Script Report และให้เหตุผล: (ก) ผู้จัดการอยากบันทึกมุมมอง "ใบสั่งงานที่ Open เรียงตามวันที่" (ข) Auditor ต้องการสรุปต้นทุนรายเดือนทั้งโรงงาน (ค) ช่างต้องการรายงานชั่วโมงทำงานของตัวเอง (ง) รายงานที่ต้องคำนวณ "MTBF" จากหลายตาราง
2. **หา N+1** — เขียนฟังก์ชัน `get_parts_for(work_orders)` แบบ N+1 ใน console ก่อน แล้วแปลงเป็น 1 query; วัดด้วย `frappe.db.sql` ที่ถูก spy (ดูตัวอย่างใน `test_create_work_order_locks_the_request_row`)
3. **อ่าน test** — เลือก test 3 ตัวจากไฟล์ต่างกัน อธิบายว่า (ก) เตรียมข้อมูลอะไร (ข) ทำ action อะไรในนามใคร (ค) assert อะไร — รูปแบบ Arrange / Act / Assert

### แบบฝึกหัดหลัก

| ID | ระดับ | หัวข้อ | ไฟล์ |
|---|---|---|---|
| EX12 | Intermediate | Script Report "Spare Part Usage" | [ex12-spare-part-usage-report.md](practice/ex12-spare-part-usage-report.md) |
| EX17 | Advanced | ปรับฟังก์ชันที่ช้า (N+1) ใน `exercises/ex17_slow_query.py` ให้เร็ว พิสูจน์ด้วย `assertQueryCount` | [ex17-optimize-slow-query.md](practice/ex17-optimize-slow-query.md) |
| EX19 | Advanced | เขียน integration tests จาก spec (ผู้สอนตรวจด้วยโค้ดที่มีบั๊กโดยตั้งใจ) | [ex19-write-integration-tests.md](practice/ex19-write-integration-tests.md) |

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- Step 1: ผู้ใช้แต่ละ role เห็นข้อมูลต่างกันตามที่อธิบาย และ technician เปิด Query Report ไม่ได้
- Step 2: Report Builder report ที่บันทึกแล้ว
- Step 3: เห็น SQL ที่มีเงื่อนไขสิทธิ์ และเห็น error ของ v16 ในข้อ (ง)
- Step 5: suite ผ่าน → ทำให้ fail → อ่าน output ได้ → แก้กลับแล้วผ่าน
- Step 6: test ใหม่ผ่าน

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ผลที่เกิด | วิธีที่ถูก |
|---|---|---|
| ให้ Query Report กับ role ที่ควรเห็นข้อมูลบางส่วน | รั่วข้อมูลทุกแถว | Script Report + `ignore_permissions=False` |
| ใช้ `frappe.qb.from_()` ใน report ที่ผู้ใช้หลาย role เปิด | ข้ามสิทธิ์ทั้งหมด | `frappe.qb.get_query(..., ignore_permissions=False)` |
| `fields=["sum(total_cost) as total"]` | error ใน v16 | `{"SUM": "total_cost", "as": "total"}` หรือ `Sum(...)` |
| aggregate ใน Python (`sum(...)` ของทุกแถว) | ดึงข้อมูลเกินจำเป็น ช้า | `GROUP BY` ใน database |
| query ในลูป | N+1 | ดึงครั้งเดียวด้วย `isin` |
| `between` วันที่บน Datetime | ข้อมูลวันสุดท้ายหาย | `datetime_range_filter()` |
| แก้ report JSON แล้วไม่เปลี่ยน `modified` | `migrate` ไม่ import, ยังเห็นของเก่า | เปลี่ยน `modified` หรือแก้ใน Desk (developer mode) |
| test รันเป็น Administrator อย่างเดียว | ไม่เจอบั๊กสิทธิ์ | `with self.set_user(...)` |
| `assertRaises(Exception)` | test ผ่านแม้พังด้วยเหตุผลผิด | ใช้ exception ที่เจาะจง |
| test พึ่ง sample data (`"CNC-001"`) | fail บน site ใหม่ | สร้างข้อมูลเองใน test |
| `frappe.db.commit()` ใน test | ข้อมูลค้างใน site, test ถัดไปพัง | ปล่อยให้ IntegrationTestCase rollback |
| รอ background job ใน test | job ไม่เคยรัน (rollback) | เรียกฟังก์ชันตรง ๆ หรือ mock |

---

## 8. คำถามทบทวน (Knowledge Check)

1. ทำไม Maintenance Request Summary (Query Report) จึงไม่เปิดให้ Maintenance Technician ทั้งที่ช่างมีสิทธิ์อ่าน Maintenance Request?
2. `frappe.qb.from_(...)` กับ `frappe.qb.get_query(..., ignore_permissions=False)` ต่างกันอย่างไร? ยกตัวอย่างสถานการณ์ที่ควรใช้แต่ละแบบ
3. เขียน Query Builder (หรือ SQL) ที่นับใบสั่งงาน Completed และ Cancelled ของแต่ละเครื่องจักรในการอ่านตารางรอบเดียว
4. N+1 query คืออะไร? `get_machine_history()` หลีกเลี่ยงอย่างไร และ test ตัวไหนป้องกันไม่ให้มีคนแก้กลับไปเป็น N+1?
5. ทำไม `["between", ["2026-11-01", "2026-11-30"]]` บน `actual_end_date` จึงให้ผลผิด?
6. `UnitTestCase` กับ `IntegrationTestCase` ต่างกันอย่างไร? ทำไม test ส่วนใหญ่ในแอปนี้เป็น integration test?
7. ทำไม test ต้องสร้างผู้ใช้และข้อมูลของตัวเอง แทนที่จะใช้ sample data?
8. Regression test คืออะไร? อธิบายขั้นตอนที่ถูกต้องเมื่อพบบั๊ก โดยอ้างอิง test เรื่องช่างแย่งงานในแอปนี้
9. เมื่อไรควรใช้ mock และเมื่อไรไม่ควร?
10. Exercise tests ถูกข้ามได้อย่างไร และทำไมจึงต้องข้ามโดยค่าเริ่มต้น?

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] ทำ Step 1–6 ครบ และอธิบายได้ว่าผู้ใช้แต่ละ role เห็นอะไรในแต่ละรายงาน เพราะอะไร
- [ ] แบบฝึกสั้นข้อ 1 ถูกอย่างน้อย 3 จาก 4 ข้อพร้อมเหตุผล
- [ ] ทำ EX12 และ EX17 ผ่าน exercise test, baseline suite ยัง `OK`
- [ ] (แนะนำ) ทำ EX19
- [ ] test ที่เขียน: ใช้ข้อมูลควบคุม, รันในนามผู้ใช้จริง, assert exception ที่เจาะจง, ไม่มี commit
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 8 จาก 10 ข้อ
