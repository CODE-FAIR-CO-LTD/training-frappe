# เฉลย Lesson 04: Frappe ORM

> สำหรับผู้สอนเท่านั้น

---

### 1. `get_list` vs `get_all` — ยกตัวอย่างจากแอป

**คำตอบ:** `get_list` ใช้สิทธิ์ของผู้ใช้ปัจจุบัน (Role/User Permission, If Owner, `permission_query_conditions`)
`get_all` ข้ามทั้งหมด (`ignore_permissions=True`)
- `get_all` ที่ถูกที่: `create_maintenance_reminders()` (job ระบบ ไม่มีผู้ใช้จริง), `set_unit_costs_from_master()`
  (อ่านราคามาสเตอร์ภายในการคำนวณ ไม่ได้ส่งข้อมูลให้ผู้ใช้), `events/user.py` (หา work order ค้างของ technician ที่ถูกปิดบัญชี)
- `get_list` / permission-aware: test สิทธิ์, report ที่ใช้ `qb.get_query(..., ignore_permissions=False)`, list ใน REST API

- แข็งแรง: ใช้หลัก "ข้อมูลนี้จะถูกส่งให้ผู้ใช้ไหม?" เป็นเกณฑ์

### 2. `frappe.get_doc("Machine", "CNC-001")` ตรวจสิทธิ์ read ไหม?

**คำตอบ:** **ไม่ตรวจ** ถ้าจะคืนข้อมูลให้ผู้ใช้ต้องเรียก `doc.check_permission("read")` (ซึ่ง raise `PermissionError`)
หรือ `frappe.has_permission(doctype, "read", doc, throw=True)` ในแอปดู `_get_for_action()` ใน `maintenance_service.py`
(REST API `/api/resource/X/name` ตรวจให้เองแล้ว — ปัญหาอยู่ที่ API ที่เราเขียนเอง)

### 3. ทำไม `set_value` ทำให้ข้อมูลผิดกฎได้? บอก 3 สิ่งที่มันข้าม

**คำตอบ:** `frappe.db.set_value` ทำ `UPDATE` ตรง ไม่สร้าง Document object จึงข้าม: controller hooks (`validate` —
กฎวันที่), permission check, framework checks (mandatory, select, link, non_negative), version history (track_changes),
`on_update`/realtime notify ทดลองจริง: ตั้ง `next_maintenance_date` ย้อนหลังสำเร็จ แต่ `doc.save()` ได้ `ValidationError`

### 4. ทำไม `validate_duplicate_request()` ใช้ query ที่ไม่ตรวจสิทธิ์?

**คำตอบ:** กฎ "ห้ามแจ้งซ้ำ" ต้องดูข้อมูล **ทั้งระบบ** — operator คนหนึ่งมองไม่เห็น request ของ operator อื่น (If Owner)
ถ้าใช้ query ที่ตรวจสิทธิ์ ระบบจะไม่เจอ request ที่ซ้ำแล้วปล่อยให้สร้างซ้ำได้ การตรวจกฎธุรกิจจึงใช้มุมมองของระบบ
ข้อความ error แสดงแค่ชื่อเอกสารที่ซ้ำ (ข้อมูลรั่วน้อยมากและเป็นการตัดสินใจทางธุรกิจที่ยอมรับได้)

- แข็งแรง: แยก "query เพื่อแสดงผลให้ผู้ใช้" กับ "query เพื่อบังคับกฎ" และพูดถึง trade-off เรื่องการเปิดเผยชื่อเอกสาร

### 5. filters: มี technician แล้ว และ status เป็น Open หรือ In Progress

```python
frappe.get_list("Maintenance Work Order", filters={
    "assigned_technician": ["is", "set"],
    "status": ["in", ["Open", "In Progress"]],
})
```
(รับแบบ list-of-lists ได้เช่นกัน: `[["assigned_technician", "is", "set"], ["status", "in", [...]]]`)

### 6. ทำไม v16 ห้าม `fields=["sum(total_cost) as cost"]`? เขียนแบบถูก

**คำตอบ:** ป้องกัน SQL injection — string ใน fields อาจมาจาก client (เช่น REST API `fields=`) query engine ของ v16
จึงยอมรับเฉพาะชื่อ field และ dict syntax ที่ตรวจได้:

```python
frappe.get_all("Maintenance Work Order", fields=["machine", {"SUM": "total_cost", "as": "cost"}],
               filters={"docstatus": 1}, group_by="machine")
```
หรือ Query Builder: `Sum(WO.total_cost).as_("cost")`

### 7. `bench execute` ลืม commit — เกิดอะไร? ทำไม service ห้าม commit?

**คำตอบ:** คำสั่ง command-line ไม่มี "จบ request" ที่ Frappe จะ commit ให้ → ข้อมูลไม่ถูกบันทึก (rollback เมื่อปิด connection)
จึงต้อง `frappe.db.commit()` ที่ entry point (ดู `create_sample_data()`) ส่วน service ถูกเรียกภายใน request/job ที่
**ผู้เรียกเป็นเจ้าของ transaction** ถ้า service commit กลางทาง แล้วขั้นต่อไป fail ข้อมูลครึ่งเดียวจะค้างถาวร และ
savepoint/`@atomic` จะใช้ไม่ได้

### 8. `for_update=True` ใน `create_work_order()` กันอะไร?

**คำตอบ:** race condition ของการสร้าง Work Order ซ้ำ ลำดับเหตุการณ์ถ้าไม่มี lock:
1. Manager A อ่าน: ยังไม่มี WO ของ MR-1 2. Manager B อ่าน: ยังไม่มี WO ของ MR-1
3. A insert WO-1 4. B insert WO-2 → ซ้ำ (controller ของ B ตรวจซ้ำแล้ว แต่ A ยังไม่ commit B จึงมองไม่เห็น)
`SELECT ... FOR UPDATE` บนแถว MR-1 ทำให้ B รอจน A commit แล้วจึงอ่าน → เจอ WO-1 → คืน `created=False`
(test: `test_create_work_order_locks_the_request_row`)

- แข็งแรง: อธิบายได้ว่าทำไมการตรวจซ้ำใน controller อย่างเดียวไม่พอภายใต้ concurrency (transaction isolation)

### 9. `qb.from_()` vs `qb.get_query(..., ignore_permissions=False)`

**คำตอบ:** `qb.from_()` สร้าง SQL ตามที่เขียนทุกตัวอักษร **ไม่มีเงื่อนไขสิทธิ์** — เหมาะกับงานระบบ
`qb.get_query(..., ignore_permissions=False)` เติม Role Permission, User Permission และ `permission_query_conditions`
เข้าไปใน WHERE ให้ แล้วต่อ join/aggregate ได้ เหมาะกับ report/dashboard ที่ผู้ใช้เห็น
(ตัวอย่าง: technician รัน "Work Order Status Report" เห็นเฉพาะงานของตัวเอง — test `test_work_order_status_report_respects_row_level_permissions`)

---

## หมายเหตุสำหรับผู้สอน
- Drill 4.2: หน้า 3 ของ Machine (เรียงชื่อ) บน sample data = `['PRS-002', 'RBT-001']` ถ้าข้อมูลถูกเพิ่ม ผลจะต่าง — ตรวจตรรกะ `start`
- สังเกตผู้เรียนที่ลืม `frappe.set_user("Administrator")` หลัง drill — เป็นโอกาสดีอธิบายว่า session user คือ global state
