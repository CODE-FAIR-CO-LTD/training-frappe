# เฉลย Lesson 06: Permission and Security

> สำหรับผู้สอนเท่านั้น

---

### 1. ทำไมซ่อนปุ่ม "Approve" ไม่พอ? เขาจะพยายามอย่างไร และอะไรหยุดไว้?

**คำตอบ:** ผู้ใช้เรียก API ตรงได้ เช่น `POST /api/method/factory_training.api.maintenance_request.approve_request`,
`POST /api/method/frappe.model.workflow.apply_workflow`, หรือ `PUT /api/resource/Maintenance Request/MR-...` พร้อม
`{"status": "Approved"}` สิ่งที่หยุด: (1) Role Permission — Maintenance User ไม่มี `submit` (`_get_for_action(..., "submit")` → 403)
(2) Workflow — transition "Approve" อนุญาตเฉพาะ Maintenance Manager (3) controller — `status = Approved` ต้องคู่กับ docstatus 1
(`InvalidStatusTransitionError`) ทุกชั้นอยู่ฝั่ง server

- แข็งแรง: ระบุได้มากกว่าหนึ่งเส้นทางโจมตีและบอกชั้นที่หยุดแต่ละเส้นทาง

### 2. `permission_query_conditions` vs `has_permission` — ถ้ามีอย่างเดียว?

**คำตอบ:** query conditions ทำงานกับ **การดึงหลายแถว** (list view, `get_list`, REST list, report ที่ใช้ get_query)
`has_permission` ทำงานกับ **document เดียว** (เปิด form, get/save/submit, REST get by name, `check_permission`)
มีแค่ query conditions → เปิดเอกสารของคนอื่นได้ถ้ารู้ชื่อ (ชื่อเรียงลำดับเดาง่าย MWO-2026-00002)
มีแค่ has_permission → list/report แสดงงานของคนอื่น (อย่างน้อยชื่อ/สถานะ/ต้นทุน)

### 3. v16: hook คืน `None` → ?

**คำตอบ:** ถูกตีความว่า **ปฏิเสธ** `has_controller_permissions()` วนทุก hook และ `if not controller_permission: return bool(controller_permission)`
→ `bool(None)` = `False` ผลคือผู้ใช้ทุกคนที่ hook ไม่ return True จะเข้าเอกสารนั้นไม่ได้ จึงต้อง `return True` อย่างชัดเจน
(และ hook "เพิ่มสิทธิ์" ไม่ได้ — ทำได้แค่ปฏิเสธสิทธิ์ที่ Role Permission ให้ไว้)

### 4. ทำไม technician ต้องมี submit และปิดความเสี่ยงอย่างไร?

**คำตอบ:** Workflow action "Complete" (In Progress → Completed, doc_status 1) เรียก `doc.submit()` ในนามผู้กด
ถ้าไม่มีสิทธิ์ submit ช่างจะปิดงานไม่ได้ ความเสี่ยง: ช่างเรียก `submit()` ตรง ๆ จาก Open (ข้าม Start) หรือ submit โดยไม่กรอกข้อมูล
ปิดด้วย: `STATUS_DOCSTATUS`/`ALLOWED_TRANSITIONS` ใน `validate_status_change()` (status ต้องสอดคล้องกับ docstatus และเปลี่ยนตามลำดับ),
`validate_completion_requirements()` ใน `before_submit`, และ has_permission hook (เฉพาะงานที่ได้รับมอบหมาย)
test: `test_direct_submit_cannot_skip_in_progress`

### 5. permlevel ทำงานอย่างไร? ทำไม `assign_technician()` ตรวจ `has_permlevel_access_to()` อีก?

**คำตอบ:** ตอน save `validate_higher_perm_levels()` → `reset_values_if_no_permlevel_access()` คืนค่าของ field ระดับที่ผู้ใช้ไม่มีสิทธิ์ write
กลับเป็นค่าเดิม **อย่างเงียบ ๆ** (ไม่มี error) — ช่างส่ง `labor_rate = 1` จะได้ 200 แต่ค่าไม่เปลี่ยน
service ตรวจซ้ำเพราะต้องการ **error ที่ชัดเจน** ให้ผู้เรียก API: ถ้าไม่ตรวจ ช่างเรียก `assign_technician` แล้วได้ "สำเร็จ"
แต่ technician ไม่เปลี่ยนจริง → สับสนและ log ผิด (เป็นการตรวจเพื่อ UX ของ API ไม่ใช่ชั้นความปลอดภัยเพิ่ม)

### 6. อธิบายบั๊ก 2.7 — ทำไม permlevel คืนค่าแล้วยังไม่พอ?

**คำตอบ:** hook เวอร์ชันแรกตัดสินจาก `doc.assigned_technician` ในหน่วยความจำ ซึ่งในเส้นทาง savedocs/`frappe.client.save` มาจาก JSON
ของ client ช่าง B ส่ง `assigned_technician = B` → hook อนุญาต → permlevel คืน `assigned_technician` เป็น A จริง
แต่ field ระดับ 0 อื่น (findings, solution, labor_hours, parts) ถูกบันทึกตามที่ B ส่ง → B แก้งานของ A ได้
การคืนค่า permlevel ปกป้องแค่ field ระดับ 1 ไม่ได้ทำให้ "การตัดสินสิทธิ์" ย้อนกลับ
แก้: hook ใช้ `doc.get_db_value("assigned_technician")` (ค่าที่เก็บจริง) + regression test ที่ fail กับโค้ดเก่า

- แข็งแรง: ระบุ "ลำดับเหตุการณ์" ได้ และสรุปหลักการ "อย่าตัดสินสิทธิ์จากข้อมูลที่ผู้ถูกตรวจควบคุมได้"

### 7. User Permission บน Factory Location ของ operator2 มีผลกับ Maintenance Request ไหม? เรียก API ให้เครื่อง Plant A ได้ไหม?

**คำตอบ:** **ไม่มีผลโดยตรง** — User Permission กรองเฉพาะ DocType ที่มี Link field ชี้ไปยัง DocType ที่ถูกจำกัด (Factory Location)
Maintenance Request link ไป Machine จึงไม่ถูกกรอง ผลที่มีคือ dropdown ของช่อง Machine (`search_link` ใช้ `get_list`
ซึ่งกรอง Machine ตาม location) แสดงเฉพาะเครื่องใน Plant B
**แต่ API ไม่ถูกกัน**: เราทดสอบแล้วว่า operator2 `insert()` request ให้ `CNC-002` (Plant A) **สำเร็จ**
(ทดสอบใน transaction แล้ว rollback) เพราะ `has_user_permission` ตรวจ Link field ของเอกสาร — field `machine` ชี้ไป Machine
ซึ่งไม่มี User Permission ของตัวเอง
วิธีปิด: (ก) เพิ่ม field `location` ใน Maintenance Request ที่ `fetch_from: machine.location` (read_only) →
User Permission บน Factory Location จะมีผลกับ request ทั้งตอนสร้างและตอน list หรือ (ข) ตรวจใน controller ว่า
ผู้ใช้มีสิทธิ์อ่าน Machine ที่เลือก (`frappe.has_permission("Machine", "read", self.machine)`)
ซึ่งใช้ User Permission ของ Machine (location) ด้วย
**แอปเลือกวิธี (ข) แล้ว** ใน `MaintenanceRequest.validate_machine()` (ตรวจเมื่อสร้างหรือเปลี่ยน machine เท่านั้น)
พร้อม regression test `test_user_permission_also_applies_when_reporting_a_machine_through_the_api` — ปัจจุบัน API ตอบ
`PermissionError` ให้ผู้เรียนอธิบายข้อดี/ข้อเสียของ (ก) กับ (ข): (ก) กรอง list ด้วยแต่ต้องเพิ่ม field + migrate,
(ข) ไม่เปลี่ยน schema แต่ list ของ request ไม่ถูกกรองตาม location

- อ่อน: "มีผล เพราะ apply_to_all_doctypes"
- แข็งแรง: แยก "กรอง dropdown" กับ "บังคับฝั่ง server" ได้ และเสนอวิธีปิดที่ใช้กลไกของ Frappe

### 8. If Owner ใช้ field อะไร? ข้อจำกัดกับ request ที่ manager สร้างแทน?

**คำตอบ:** ใช้ `owner` (ผู้สร้างเอกสาร) ไม่ใช่ `requested_by` request ที่ manager สร้างแทน operator มี `owner = manager`
operator จึงมองไม่เห็น request ที่ระบุชื่อตัวเองเป็นผู้แจ้ง แก้ได้ด้วย `permission_query_conditions` + `has_permission` บน
Maintenance Request ที่ใช้ `requested_by` (แทนหรือร่วมกับ If Owner) หรือ share document ให้ operator

### 9. เมื่อไร `ignore_permissions` ถูกต้อง? ยกตัวอย่าง 2 จุด

**คำตอบ:** เมื่อเป็น **ผลข้างเคียงที่ระบบทำแทน** หลังจากผู้ใช้ผ่านการตรวจสิทธิ์ของ action หลักแล้ว และผู้ใช้ไม่ควรมีสิทธิ์นั้นโดยตรง
ตัวอย่าง: `Machine._save_as_system()` (ช่างปิดงาน → ระบบอัปเดตวันที่ของเครื่อง), Notification Log ที่
`make_notification_logs()` insert ด้วย `ignore_permissions=True`, `setup/sample_data.py` / `install.py` (งานติดตั้ง ไม่มีผู้ใช้จริง)
ไม่ถูกต้อง: ใส่ใน API เพื่อ "แก้" PermissionError

### 10. ทำไม Query Report "Maintenance Request Summary" ให้แค่ Manager/Auditor/System Manager?

**คำตอบ:** Query Report รัน SQL ดิบจาก JSON (`frappe.db.sql(report.query, filters)`) — **ไม่มี** Role/User Permission
หรือ `permission_query_conditions` ระดับแถว ถ้าให้ Maintenance User ใช้ เขาจะเห็นสถิติของ request ทุกคน (ขัดกับ If Owner)
จึงจำกัดเฉพาะ role ที่มีสิทธิ์เห็นทุกแถวอยู่แล้ว ถ้าต้องการให้ทุก role ใช้ ต้องเขียนเป็น Script Report ที่ใช้ query แบบ permission-aware
(test: `test_query_report_is_not_available_to_technicians`)

---

## หมายเหตุสำหรับผู้สอน
- ขั้นที่ 5 (ethical hacking) ให้ทำบน site ฝึกเท่านั้น เน้นว่าการทดสอบเจาะระบบต้องได้รับอนุญาตและทำใน environment ของตัวเอง
- Drill 6.2 สร้าง "aha moment" ได้ดี: ผู้เรียนเห็น test พังเป็นแถวเมื่อ hook คืน None ให้ revert ทุกครั้ง
- สัญญาณผู้เรียนที่ยังไม่เข้าใจ: ตอบทุกปัญหาด้วย "เพิ่ม `ignore_permissions`" หรือ "ซ่อนปุ่ม" → ทบทวน 2.1, 2.7
