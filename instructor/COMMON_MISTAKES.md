# Common Mistakes — ข้อผิดพลาดที่ Junior Developer มักทำใน Frappe

> **สำหรับผู้สอน** ใช้ประกอบการ review และการสอนซ่อมเสริม
> หลายข้อในเอกสารนี้ **เกิดขึ้นจริงตอนสร้างแอป Factory Training** (ระบุด้วยป้าย 🔎 *เจอจริง*) จึงยกตัวอย่างจากโค้ดจริงได้
> อ้างอิง Frappe 16.61.0 และ frappe-ui 1.2.0

แต่ละข้อมีหัวข้อเดียวกัน: **อาการ** → **โค้ดผิด** → **โค้ดถูก** → **ทำไม** → **ตรวจจับอย่างไร**

## สารบัญ

| หมวด | ข้อ |
|---|---|
| DocType และ Controller | [M01](#m01) [M02](#m02) [M03](#m03) [M04](#m04) [M05](#m05) [M06](#m06) |
| Workflow และ docstatus | [M07](#m07) [M08](#m08) [M09](#m09) |
| Permission และ Security | [M10](#m10) [M11](#m11) [M12](#m12) [M13](#m13) [M14](#m14) |
| Transaction และ ORM | [M15](#m15) [M16](#m16) |
| Query และ Report | [M17](#m17) [M18](#m18) [M19](#m19) [M20](#m20) [M21](#m21) |
| Hooks และ Background jobs | [M22](#m22) [M23](#m23) [M24](#m24) [M25](#m25) |
| Deployment / Environment | [M26](#m26) [M27](#m27) [M28](#m28) [M29](#m29) [M30](#m30) |
| Testing | [M31](#m31) [M32](#m32) [M33](#m33) [M34](#m34) |
| Frontend | [M35](#m35) [M36](#m36) |

---

## DocType และ Controller

### <a id="m01"></a>M01 — Normalize ค่าที่ใช้ตั้งชื่อเอกสารใน `validate()` (ช้าเกินไป)

**อาการ:** มี Machine ชื่อ `cnc-001` และ `CNC-001` เป็นสองเอกสาร หรือ name กับ `machine_code` ไม่ตรงกัน

```python
# ❌
def validate(self):
    self.machine_code = self.machine_code.strip().upper()
```
```python
# ✅ machine.py
def before_insert(self):
    self.machine_code = normalize_code(self.machine_code)
```
**ทำไม:** ลำดับใน `Document.insert()` คือ `before_insert` → **ตั้งชื่อ (autoname)** → `validate` → `before_save` → INSERT
ถ้า DocType ใช้ `autoname: field:machine_code` ชื่อถูกสร้างก่อน `validate()` จะทำงาน
**ตรวจจับ:** test `test_machine_code_is_normalized_and_becomes_the_name`

### <a id="m02"></a>M02 — เขียน Python ตรวจสิ่งที่ DocType ประกาศได้อยู่แล้ว

**อาการ:** controller มี `if not self.part_name: frappe.throw(...)`, `if self.standard_cost < 0: ...`, ตรวจ unique ด้วย `frappe.db.exists`

```python
# ❌ spare_part.py
def validate(self):
    if self.standard_cost < 0:
        frappe.throw("Cost cannot be negative")
    if frappe.db.exists("Spare Part", {"part_code": self.part_code, "name": ["!=", self.name]}):
        frappe.throw("Duplicate")
```
```json
// ✅ spare_part.json
{"fieldname": "standard_cost", "fieldtype": "Currency", "non_negative": 1},
{"fieldname": "part_code", "fieldtype": "Data", "reqd": 1, "unique": 1}
```
**ทำไม:** กฎแบบ declarative ทำงานทุกช่องทาง (Desk, REST, Data Import) แสดงผลใน UI ได้ทันที และ `unique` บังคับด้วย index ใน DB จึงกัน race condition ได้ ส่วน `exists()` ใน Python กันไม่ได้
**ตรวจจับ:** review — ดู comment หัวไฟล์ `spare_part.py` ที่อธิบายว่าอะไร "ไม่" อยู่ในไฟล์นี้

### <a id="m03"></a>M03 — คิดว่า `read_only` ป้องกันการเขียนจาก API

**อาการ:** operator ส่ง `{"requested_by": "someone.else@..."}` หรือ technician ส่ง `unit_cost: 0` แล้วค่านั้นถูกบันทึก

```python
# ❌ เชื่อค่าที่ส่งมาถ้ามี
if not self.requested_by:
    self.requested_by = frappe.session.user
```
```python
# ✅ maintenance_request.py — set_requested_by()
if not self.requested_by or not is_maintenance_manager():
    self.requested_by = frappe.session.user
```
**ทำไม:** `read_only` เป็น property ของ **UI** server รับค่าทุก field ที่ส่งมา ค่าที่ระบบเป็นผู้กำหนดต้องเขียนทับฝั่ง server เสมอ (ดู `set_unit_costs_from_master()` ที่เขียนทับ `unit_cost` ของแถวใหม่)
**ตรวจจับ:** `test_requested_by_is_always_the_current_user`, `test_unit_cost_sent_by_the_client_is_ignored`

### <a id="m04"></a>M04 — กฎธุรกิจอยู่ใน form script หรือ Vue เท่านั้น

**อาการ:** ใน Desk ทำผิดกฎไม่ได้ แต่ผ่าน `curl` หรือ Postman ทำได้

```javascript
// ❌ maintenance_work_order.js
validate(frm) { if (!frm.doc.findings) frappe.throw("Findings required"); }
```
```python
# ✅ maintenance_work_order.py — before_submit() → validate_completion_requirements()
```
**ทำไม:** JS ทำงานบน browser ซึ่งผู้ใช้ควบคุมได้ทั้งหมด JS มีไว้ทำ UX (filter dropdown, คำนวณ preview) ไม่ใช่บังคับกฎ
**ตรวจจับ:** test ที่เรียก service/API ตรงโดยไม่ผ่าน UI

### <a id="m05"></a>M05 — ไม่รู้ว่า `validate()` ของเราทำงานก่อน check ของ framework 🔎 *เจอจริง*

**อาการ:** test เขียน `assertRaises(frappe.NonNegativeError)` กับ quantity ติดลบ แต่ได้ `ValidationError` จากข้อความของเราแทน

**ทำไม:** ใน `Document._save()` ลำดับคือ `run_before_save_methods()` (`validate`, `before_save`) **ก่อน** `_validate()` ของ framework (mandatory, `non_negative`, select options, workflow)
กฎ "quantity > 0" ของเราจึงรายงานก่อน ซึ่งไม่ผิด แต่ test ต้อง assert ให้ตรงกับพฤติกรรมจริง (`NonNegativeError` เป็น subclass ของ `ValidationError`)
**ตรวจจับ:** `test_negative_quantity_is_rejected` (มี comment อธิบาย)

### <a id="m06"></a>M06 — คาดหวัง `MandatoryError` กับ field ที่ใช้ตั้งชื่อ 🔎 *เจอจริง*

**อาการ:** `assertRaises(frappe.MandatoryError)` แต่ได้ `ValidationError: Location Name is required`

**ทำไม:** `autoname: field:location_name` ตั้งชื่อ **ก่อน** mandatory check ถ้า field ว่าง ขั้นตอนตั้งชื่อจะ throw ก่อน
**ตรวจจับ:** `test_location_name_is_mandatory` (ใน `test_factory_location.py`)

---

## Workflow และ docstatus

### <a id="m07"></a>M07 — สับสน `status` กับ `docstatus`

**อาการ:** work order `status = "Completed"` แต่ยังแก้ไขได้ (docstatus 0) หรือ `docstatus = 2` แต่ status ยังเป็น "Completed"

```python
# ❌
doc.status = "Completed"
doc.save()
```
```python
# ✅ ผ่าน workflow ซึ่ง map state → doc_status แล้วเรียก submit() ให้
apply_workflow(doc, "Complete")
```
**ทำไม:** `docstatus` (0 Draft / 1 Submitted / 2 Cancelled) คือการล็อกเอกสาร ส่วน `status` คือสถานะงาน ทั้งสองต้องสอดคล้องกันตาม `STATUS_DOCSTATUS` ใน controller ซึ่งจะ throw `InvalidStatusTransitionError` ถ้าไม่ตรง
**ตรวจจับ:** `test_saving_completed_status_without_submit_is_rejected`, `test_direct_submit_cannot_skip_in_progress`

### <a id="m08"></a>M08 — `apply_workflow()` ทำค่าที่เพิ่งตั้งหาย / ส่งชื่อแทน Document 🔎 *เจอจริง*

```python
# ❌ ค่า review_comment หาย
doc.review_comment = "Need photos"
apply_workflow(doc, "Request More Info")

# ❌ orjson.JSONDecodeError
apply_workflow("MR-2026-00001", "Approve")
```
```python
# ✅ services/maintenance_service.py
_save_field_if_given(doc, "review_comment", review_comment)   # save ก่อน
doc = apply_workflow(doc, RequestAction.APPROVE)              # ส่ง Document
```
**ทำไม:** `apply_workflow()` เรียก `frappe.get_doc(frappe.parse_json(doc))` แล้ว `doc.load_from_db()` จึงโหลดใหม่จาก DB และรับ Document, dict หรือ JSON เท่านั้น ส่งชื่อ string แล้วจะ parse ไม่ได้
**ตรวจจับ:** test ของ EX11 / EX15 และ helper `run_action()` ใน `tests/test_workflow.py`

### <a id="m09"></a>M09 — คิดว่า Workflow "Only Allow Edit For" ป้องกันฝั่ง server 🔎 *เจอจริง*

**อาการ:** ตั้ง `allow_edit = Maintenance Manager` ให้ state "Draft" แล้วคิดว่า technician แก้ไม่ได้ แต่ผ่าน API แก้ได้

**ทำไม:** ใน v16 `allow_edit` ทำให้ form ใน Desk เป็น read-only **เท่านั้น** `validate_workflow()` ฝั่ง server ตรวจแค่ว่า transition ถูกต้องสำหรับ role ไม่ได้ตรวจว่าใครแก้ field ได้
การป้องกัน field ฝั่ง server ต้องใช้ **permlevel** (เช่น `labor_rate`, `assigned_technician` อยู่ที่ permlevel 1) และกฎใน controller
**ตรวจจับ:** `test_technician_cannot_change_manager_fields`

---

## Permission และ Security

### <a id="m10"></a>M10 — `has_permission` hook คืน `None` 🔎 *เจอจริง (ตอนอ่าน source)*

**อาการ:** หลังเพิ่ม hook ผู้ใช้ **ทุกคน** (รวม manager) เปิดเอกสารไม่ได้ (PermissionError)

```python
# ❌
def has_work_order_permission(doc, ptype=None, user=None, debug=False):
    if is_restricted_technician(user):
        return doc.get_db_value("assigned_technician") == user
    # ตกท้ายฟังก์ชัน = return None
```
```python
# ✅
    return True
```
**ทำไม:** `frappe.permissions.has_controller_permissions()` ทำ `if not controller_permission: return False` ดังนั้น `None` = ปฏิเสธ hook "ปฏิเสธได้อย่างเดียว ให้สิทธิ์เพิ่มไม่ได้" ต้อง return `True` เมื่อกฎไม่เกี่ยว
**ตรวจจับ:** `test_manager_reads_all_requests`, `test_auditor_lists_all_work_orders`

### <a id="m11"></a>M11 — `has_permission` hook ตัดสินจากค่าใน memory 🔎 *เจอจริง — ช่องโหว่ที่แก้แล้ว*

**อาการ:** technician A แก้ work order ของ technician B ได้ ด้วยการส่ง `assigned_technician = A` มาพร้อม field อื่น

```python
# ❌ (เวอร์ชันแรกของ permissions.py)
return doc.assigned_technician == user
```
```python
# ✅ permissions.py
if doc.is_new():
    return doc.assigned_technician == user
return doc.get_db_value("assigned_technician") == user
```
**ทำไม:** `frappe.desk.form.save.savedocs` และ `frappe.client.save` สร้าง document จาก JSON ของ client **ก่อน** ตรวจสิทธิ์ แม้ Frappe จะ reset field permlevel 1 ทีหลัง แต่ field อื่น (findings, parts) ถูกบันทึกไปแล้ว
(REST v1 `PUT /api/resource` ใน v16 ตรวจ `write` ก่อน `doc.update(data)` จึงไม่โดน แต่เราต้องป้องกันทุกช่องทาง)
**ตรวจจับ:** regression test `test_technician_cannot_take_over_a_work_order_by_sending_their_own_name` ซึ่งเรายืนยันแล้วว่า **fail** กับโค้ดเก่าและ pass กับโค้ดใหม่

### <a id="m12"></a>M12 — มีแค่ `has_permission` แต่ไม่มี `permission_query_conditions` (หรือกลับกัน)

**อาการ:** technician เปิดงานคนอื่นด้วย URL ตรงไม่ได้ แต่ **เห็นในรายการ** list view หรือใน report (หรือกลับกัน: list ถูกกรอง แต่เดาชื่อเอกสารแล้วเปิดได้)

**ทำไม:** `has_permission` ใช้กับเอกสาร "ทีละตัว" ส่วน `permission_query_conditions` เพิ่ม WHERE ให้ query แบบ list (`frappe.get_list`, list view, `/api/resource`, `frappe.qb.get_query(..., ignore_permissions=False)`) ต้องมีทั้งคู่ใน `hooks.py`
**ตรวจจับ:** `test_technician_lists_only_assigned_work_orders` + `test_technician_cannot_open_unassigned_work_order_by_name`

### <a id="m13"></a>M13 — `ignore_permissions=True` เพื่อ "แก้" PermissionError

```python
# ❌ ใน service ที่ผู้ใช้เรียกผ่าน API
doc.save(ignore_permissions=True)
```
**ทำไม:** PermissionError คือระบบบอกว่า "ผู้ใช้คนนี้ไม่ควรทำ" การปิดการตรวจทำให้ทุกคนทำได้ ใช้ได้เฉพาะการกระทำ **ของระบบ** ที่เป็นผลจากการกระทำที่อนุญาตแล้ว พร้อม comment อธิบาย เช่น `Machine._save_as_system()`
**ตรวจจับ:** test ที่รันเป็น role ที่ไม่มีสิทธิ์ (`test_operator_cannot_approve`, `test_technician_cannot_create_or_assign_work_orders`) — ถ้าใช้ `ignore_permissions` test พวกนี้จะ fail

### <a id="m14"></a>M14 — SQL injection จาก f-string

```python
# ❌
frappe.db.sql(f"select name from `tabMachine` where machine_name like '%{txt}%'")
```
```python
# ✅ queries/link_queries.py — technician_query()
search = f"%{txt}%"
frappe.qb.from_(User)...where(User.name.like(search))       # Query Builder สร้าง parameter ให้
```
**ทำไม:** input ถูกต่อเป็นส่วนหนึ่งของ SQL โดยตรง ถ้าจำเป็นต้องสร้าง SQL string (เช่นใน `permission_query_conditions`) ให้ใช้ `frappe.db.escape()` แบบ `work_order_query_conditions()`
**ตรวจจับ:** review (ค้นหา `frappe.db.sql(f"`) และ `ruff` จะไม่จับให้

---

## Transaction และ ORM

### <a id="m15"></a>M15 — `frappe.db.commit()` ใน service / controller / test

```python
# ❌
def approve(...):
    doc.save()
    frappe.db.commit()
    apply_workflow(doc, "Approve")   # ถ้าพังตรงนี้ save ข้างบนถูก commit ไปแล้ว
```
```python
# ✅ services/maintenance_service.py
@atomic
def approve_maintenance_request(request_name, review_comment=None): ...
```
**ทำไม:** Frappe commit ให้เมื่อ request หรือ job จบอย่างสำเร็จ และ rollback เมื่อมี exception ส่วน `@atomic` ใช้ savepoint ให้การกระทำหนึ่ง "ทั้งหมดหรือไม่มีเลย" แม้ caller จะ catch exception ไว้ (เช่น loop หรือ test) ที่เดียวที่ commit เองได้คือ entry point ที่ไม่มีใคร commit ให้ เช่น `bench execute` ใน `setup/sample_data.py`
**ตรวจจับ:** `test_failed_completion_does_not_keep_partial_changes`, `test_failed_assignment_also_undoes_the_work_order_insert`

### <a id="m16"></a>M16 — ใช้ `frappe.db.set_value()` แก้ข้อมูลธุรกิจ

```python
# ❌
frappe.db.set_value("Machine", wo.machine, "last_maintenance_date", today())
```
```python
# ✅ maintenance_work_order.py — on_submit()
frappe.get_doc(MACHINE, self.machine).record_completed_maintenance(self.actual_end_date, finished_work_order=self.name)
```
**ทำไม:** `set_value` ข้าม `validate()` (กฎวันที่ของ Machine), ไม่สร้าง Version, ไม่คำนวณ `next_maintenance_date` และกระจาย logic ของ Machine ไปไว้ในไฟล์อื่น ให้เรียก method ของเอกสารเจ้าของข้อมูล
**ตรวจจับ:** `test_full_lifecycle_updates_the_machine`

---

## Query และ Report

### <a id="m17"></a>M17 — N+1 queries

```python
# ❌
for wo in frappe.get_all("Maintenance Work Order", filters={"machine": m}, pluck="name"):
    parts = frappe.get_all("Maintenance Work Order Part", filters={"parent": wo}, fields=["*"])
```
```python
# ✅ queries/maintenance_queries.py — get_machine_history(): 2 queries ไม่ว่ามีกี่ work order
.where(Part.parent.isin([wo.name for wo in work_orders]))
```
**ทำไม:** จำนวน query โตตามจำนวนข้อมูล และแต่ละ query มี network round-trip
**ตรวจจับ:** `self.assertQueryCount(4)` ใน `test_machine_history_does_not_run_one_query_per_work_order`

### <a id="m18"></a>M18 — SQL function เป็น string ใน `fields` (v16) 🔎 *เจอจริง (ตอนอ่าน source)*

```python
# ❌ v16: ValidationError "SQL functions are not allowed as strings in SELECT"
frappe.get_all("Maintenance Work Order", fields=["status", "count(name) as count"], group_by="status")
```
```python
# ✅ queries/maintenance_queries.py — count_by_status()
frappe.qb.get_query(doctype, fields=["status", {"COUNT": "*", "as": "count"}], group_by="status", ignore_permissions=False)
```
**ทำไม:** query engine ของ v16 ตรวจ field เพื่อกัน SQL injection ตัวอย่างเก่าบนอินเทอร์เน็ตจำนวนมากใช้แบบ string ซึ่งใช้ไม่ได้แล้ว
**ตรวจจับ:** error ตอนรัน และ review โค้ดที่ copy มาจากเวอร์ชันเก่า

### <a id="m19"></a>M19 — `between` บน Datetime ตัดข้อมูลวันสุดท้าย 🔎 *เจอจริง*

```python
# ❌ งานที่ปิดตอน 2026-11-30 15:00 หายไปจากรายงาน
filters["actual_end_date"] = ["between", ["2026-11-01", "2026-11-30"]]
```
```python
# ✅
if date_filter := datetime_range_filter(from_date, to_date):
    filters["actual_end_date"] = date_filter      # ["between", ["... 00:00:00", "... 23:59:59.999999"]]
```
**ทำไม:** `"2026-11-30"` เมื่อเทียบกับ Datetime หมายถึง `2026-11-30 00:00:00`
**ตรวจจับ:** test report ที่สร้างข้อมูล "วันนี้" แล้วกรอง `to_date = today()` (เช่น `test_cost_by_machine_aggregates_completed_work`)

### <a id="m20"></a>M20 — Query Report ให้ role ที่ควรเห็นแค่บางแถว

**อาการ:** technician เปิด Query Report แล้วเห็นคำขอซ่อมของทุกคน

**ทำไม:** Query Report คือ SQL ดิบ ไม่มี Role/User Permission หรือ `permission_query_conditions` กับแถวเลย ใน baseline จึงให้ "Maintenance Request Summary" กับ Manager, Auditor และ System Manager เท่านั้น ถ้าต้องให้ role ที่ถูกจำกัด ให้เขียนเป็น Script Report ที่ใช้ `frappe.qb.get_query(..., ignore_permissions=False)` (ดู "Work Order Status Report")
**ตรวจจับ:** `test_query_report_is_not_available_to_technicians`, `test_work_order_status_report_respects_row_level_permissions`

### <a id="m21"></a>M21 — อ่าน Query Report ผลลัพธ์เป็น list / ตั้ง label แปลก ๆ 🔎 *เจอจริง*

**อาการ:** `KeyError: 0` เมื่ออ่าน `result["result"][0][2]` หรือได้ fieldname `high_/_urgent`

**ทำไม:** `frappe.desk.query_report.run()` คืนแถวเป็น dict ที่ key คือ label ที่ scrub แล้ว (`"Total Requests:Int:120"` → `total_requests`) label ที่มี `/` จะได้ key ที่อ่านยาก จึงเปลี่ยนเป็น "High or Urgent"
**ตรวจจับ:** `test_request_summary_query_report`

---

## Hooks และ Background jobs

### <a id="m22"></a>M22 — Enqueue โดยไม่ใช้ `enqueue_after_commit=True`

```python
# ❌
def on_submit(self):
    frappe.enqueue("...notify_request_decision", request_name=self.name)
```
```python
# ✅ maintenance_request.py — on_submit()
frappe.enqueue("...notify_request_decision", queue="short", enqueue_after_commit=True, request_name=self.name)
```
**ทำไม:** worker อาจรันก่อน transaction commit (อ่านได้ข้อมูลเก่า) หรือ request rollback ทีหลัง ทำให้มีการแจ้งเตือนเรื่องที่ไม่เคยเกิดขึ้น
**ตรวจจับ:** `test_approval_queues_the_notification_after_commit`

### <a id="m23"></a>M23 — Job อ่าน "ใครเป็นคนทำ" จาก DB ตอนรัน 🔎 *เจอจริง*

**อาการ:** การแจ้งเตือน "ถูกมอบหมายงาน" ไม่ถูกส่ง หรือแสดงผู้ส่งผิดคน

```python
# ❌ เวอร์ชันแรกของ notify_technician_assignment
from_user = frappe.db.get_value("Maintenance Work Order", name, "modified_by")
```
```python
# ✅ ส่งเป็น argument ตอน enqueue
frappe.enqueue(..., work_order_name=self.name, assigned_by=frappe.session.user)
```
**ทำไม:** job รัน **ทีหลัง** และอ่าน DB ตอนนั้น ซึ่งอาจถูกแก้ไปแล้ว (ใน sample data `modified_by` กลายเป็น technician ที่ปิดงาน และ Frappe ไม่สร้าง notification ถ้า `for_user == from_user`)
**ตรวจจับ:** `test_release_queues_the_technician_notification` (ตรวจ `assigned_by`)

### <a id="m24"></a>M24 — Scheduler ทำงานหนักเอง / แจ้งเตือนซ้ำทุกวัน

```python
# ❌ hooks.py daily → ฟังก์ชันนี้วนส่ง notification ทุกเครื่องเอง ไม่มี dedupe
def daily():
    for m in frappe.get_all("Machine", ...):
        make_notification_logs({...}, managers)
```
```python
# ✅ jobs/maintenance_reminders.py
frappe.enqueue(..., queue="long", job_id=f"factory_training::maintenance_reminders::{today()}", deduplicate=True, machine_names=[...])
# และ notification ใช้ dedupe_on=["document_type", "document_name", "subject"]
```
**ทำไม:** scheduler รัน event ของทุกแอปต่อกัน งานช้าจะดีเลย์งานอื่น ส่วน dedupe ทำให้ job รันซ้ำได้โดยไม่ spam และควรใช้ savepoint + `frappe.log_error()` ต่อรายการ เพื่อไม่ให้รายการเดียวที่พังทำให้ทั้งหมดหยุด
**ตรวจจับ:** `test_job_creates_one_notification_per_manager_and_deduplicates`, `test_one_failing_machine_is_logged_and_does_not_stop_the_others`

### <a id="m25"></a>M25 — แก้ไฟล์ใน Frappe core แทนการใช้ hook

```python
# ❌ แก้ apps/frappe/frappe/core/doctype/user/user.py
```
```python
# ✅ hooks.py
doc_events = {"User": {"on_update": "factory_training.maintenance_management.events.user.on_user_update"}}
```
**ทำไม:** การแก้จะหายเมื่อ `bench update` และกระทบทุกแอปใน bench ใช้ `doc_events` กับ DocType ของแอปอื่น แต่ DocType ของเราเองใช้ controller
**ตรวจจับ:** `git status` ใน `apps/frappe` ต้องสะอาด และ `test_disabling_a_technician_with_open_work_queues_a_manager_notification`

---

## Deployment / Environment

### <a id="m26"></a>M26 — ไม่ restart worker หลัง install-app หรือแก้โค้ด 🔎 *เจอจริง*

**อาการ:** notification ไม่มา, ใน RQ failed registry มี `ModuleNotFoundError: No module named 'factory_training'`

**ทำไม:** process ของ worker เริ่มก่อนติดตั้งแอป จึงไม่เห็นแพ็กเกจใหม่ (และ worker ที่รันอยู่ก็ใช้โค้ดเก่าหลังแก้ไฟล์)
**แก้:** `bench restart` หรือใน Frappe Manager:
`docker restart fm__factory-training_localhost__short-worker fm__factory-training_localhost__long-worker fm__factory-training_localhost__schedule`
job ที่ fail แล้วสามารถ requeue ได้จาก RQ `FailedJobRegistry`
**ตรวจจับ:** Desk → **RQ Job** / **Error Log** หรือ `bench doctor`

### <a id="m27"></a>M27 — แก้ JSON ด้วยมือแล้ว `migrate` ไม่เห็นผล 🔎 *เจอจริง*

**อาการ:** แก้ label ใน report JSON แล้ว test ยังเห็นค่าเก่า

**ทำไม:** `bench migrate` import ไฟล์ JSON มาตรฐาน (DocType, Report ฯลฯ) ใหม่ก็ต่อเมื่อ `modified` ในไฟล์ใหม่กว่าใน DB
**แก้:** แก้ผ่าน Desk ใน developer mode (Frappe export ให้และอัปเดต `modified`) หรือ bump `modified` ด้วยมือ
**ตรวจจับ:** review diff ของ JSON ว่า `modified` เปลี่ยนด้วย

### <a id="m28"></a>M28 — แก้ record ที่เป็น fixture ใน Desk

**อาการ:** เพิ่ม transition ใน Workflow ผ่าน Desk แล้วหายหลัง `migrate` หรือเพื่อนในทีมไม่ได้ transition นั้น

**ทำไม:** `factory_training/fixtures/*.json` ถูก import ใหม่ (ลบแล้ว insert) ทุกครั้งที่ migrate fixture คือ "config ที่แอปเป็นเจ้าของ"
**แก้:** แก้ใน Desk แล้ว `bench --site <site> export-fixtures --app factory_training` แล้ว commit JSON
**ตรวจจับ:** review ว่า PR ที่เปลี่ยน workflow มีการแก้ `fixtures/workflow.json`

### <a id="m29"></a>M29 — เปลี่ยนชื่อ module แล้ว install ไม่ได้ 🔎 *เจอจริง*

**อาการ:** `ModuleNotFoundError: No module named 'factory_training.factory_training'` ตอน `install-app`

**ทำไม:** `bench new-app` สร้าง module ชื่อเดียวกับแอป เมื่อเราเปลี่ยน `modules.txt` เป็น "Maintenance Management" module map เก่ายัง cache อยู่ใน Redis
**แก้:** `bench --site <site> clear-cache` แล้ว install ใหม่

### <a id="m30"></a>M30 — คาดหวังอีเมลแจ้งเตือนโดยไม่ตั้ง Email Account 🔎 *เจอจริง*

**อาการ:** Error Log มี "Failed to send notification email" ทั้งที่ notification (กระดิ่ง) ทำงาน

**ทำไม:** Notification Log ส่งอีเมลด้วยถ้ามี outgoing Email Account บน dev ที่ใช้ Frappe Manager ให้ตั้ง SMTP ไปที่ Mailpit (ดูได้ที่ `http://factory-training.localhost/mailpit`)

**อีก 2 เรื่องของ environment ที่ควรรู้**
- `fm shell <bench> -c "... --help"` crash (`KeyError: 'services'`) ให้ส่งคำสั่งผ่าน stdin หรือ `docker exec` แทน
- GET request ถูก rollback เสมอ ถ้าหน้า www ต้องบันทึกอะไร (เช่น CSRF token ใน `www/maintenance.py`) ต้องตั้ง `frappe.local.flags.commit = True`

---

## Testing

### <a id="m31"></a>M31 — Test รันเป็น Administrator หรือพึ่ง sample data

```python
# ❌
wo = frappe.get_doc("Maintenance Work Order", "MWO-2026-00001")
with self.assertRaises(frappe.PermissionError):
    apply_workflow(wo, "Cancel")          # Administrator ทำได้ → test fail หรือแย่กว่า: ถูกเขียนให้ผ่านโดยไม่ตรวจอะไร
```
```python
# ✅ tests/test_workflow.py
work_order = self.make_completed_work_order()
with self.set_user(self.technician), self.assertRaises((frappe.PermissionError, WorkflowTransitionError)):
    run_action(MAINTENANCE_WORK_ORDER, work_order.name, WorkOrderAction.CANCEL)
```
**ทำไม:** Administrator ข้ามการตรวจสิทธิ์และ permlevel ส่วน sample data ไม่มีบน `ft-test.localhost` และ test ต้องรันซ้ำได้ทุกที่
**ตรวจจับ:** รัน suite บน test site สะอาด และค้นหาชื่อเอกสารแบบ hard-code ใน test

### <a id="m32"></a>M32 — Test งาน `enqueue_after_commit` ด้วยการรอผล 🔎 *เจอจริง*

**อาการ:** test รอ Notification Log แต่ไม่มีวันมา

**ทำไม:** job ที่ `enqueue_after_commit=True` ถูกส่งเมื่อ transaction commit แต่ IntegrationTestCase ไม่ commit (rollback ตอนจบ class) job จึงไม่ถูก enqueue เลย
**แก้:** แยกเป็น 2 test คือ (1) `patch("frappe.enqueue")` แล้วตรวจ argument (2) เรียก job function ตรง ๆ แล้วตรวจผล (ดู `test_jobs.py`)

### <a id="m33"></a>M33 — Test การ amend ด้วย `frappe.copy_doc()` แบบปกติ 🔎 *เจอจริง*

**อาการ:** test ของ amended document ได้ docstatus ผิด หรือ field `no_copy` ติดมาด้วย

**ทำไม:** ใน test (`frappe.in_test`) `copy_doc()` **ไม่ล้าง** `docstatus` และค่า default `ignore_no_copy=True` จะ copy field `no_copy` มาด้วย ซึ่งต่างจากปุ่ม Amend ใน Desk
**แก้:** `frappe.copy_doc(doc, ignore_no_copy=False)` แล้วตั้ง `docstatus = 0` และ `amended_from` เอง (ดู `test_amended_work_order_starts_as_draft`)

### <a id="m34"></a>M34 — Test ที่ไม่เคย fail

**อาการ:** test ผ่านทั้งที่ลบโค้ดฟีเจอร์ออกแล้ว เช่น assert แค่ว่า "ไม่มี exception" หรือ `assertRaises(Exception)` ที่จับ error อะไรก็ได้

**แก้:** assert ค่าที่เจาะจงหรือ exception class ที่เจาะจง (`DuplicateWorkOrderError`, `IncompleteWorkOrderError`) และทุก regression test ควรยืนยันว่า **fail กับโค้ดเก่า** (เราทำแบบนี้กับ M11)
**ตรวจจับ:** EX19 ใช้ buggy variants เพื่อวัดเรื่องนี้โดยตรง

---

## Frontend

### <a id="m35"></a>M35 — ใช้ `useCall` กับ URL แบบ v1 หรือสับสน `call()` กับ `useCall()`

**อาการ:** `useCall` ได้ `data === null` ตลอด ทั้งที่ Network tab แสดง 200 และมี `{"message": ...}`

```typescript
// ❌
useCall({ url: '/api/method/factory_training.api.dashboard.get_summary' })
```
```typescript
// ✅ frappe-ui 1.2.0: useCall / useList / useDoc / useNewDoc / useDoctype ใช้ REST v2 ({ data } / { errors })
useCall({ url: '/api/v2/method/factory_training.api.dashboard.get_summary' })
// ส่วน call() POST ไป /api/method/... (v1) แล้วคืนค่า message ให้
await call('factory_training.api.maintenance_work_order.start_maintenance', { work_order: name })
```
**ทำไม:** `useCall` อ่าน `response.data` ซึ่ง v1 ไม่มี (v1 ส่ง `message`) ตรวจจาก source ใน `node_modules/frappe-ui/src/data-fetching/useCall/useCall.ts`
**ตรวจจับ:** review + เปิดหน้าจริงดู loading/empty state

### <a id="m36"></a>M36 — ซ่อนปุ่มแทนการตรวจสิทธิ์ / คิดว่า `useList.next()` เปลี่ยนหน้า

- **ซ่อนปุ่ม** เป็น UX ที่ดี แต่ถ้า API ไม่ตรวจสิทธิ์ ผู้ใช้เรียก API ตรงได้ ซึ่งเหมือน M04
- **`useList.next()`** ใน frappe-ui 1.2.0 **ต่อท้าย** แถวใหม่เข้ากับแถวเดิม (load more) ไม่ได้แทนที่ด้วยหน้าใหม่ (ดู `handleAfterFetch` ใน `node_modules/frappe-ui/src/data-fetching/useList/useList.ts`)
  จึงควรออกแบบ UI เป็นปุ่ม "Load more" ที่ผูกกับ `hasNextPage` ไม่ใช่ปุ่มเลขหน้า
