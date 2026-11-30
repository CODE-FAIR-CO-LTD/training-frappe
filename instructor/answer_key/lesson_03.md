# เฉลย Lesson 03: Python Controllers

> สำหรับผู้สอนเท่านั้น

---

### 1. Frappe รู้ได้อย่างไรว่าใช้ class `MaintenanceRequest` กับ DocType `Maintenance Request`?

**คำตอบ:** จากธรรมเนียมการตั้งชื่อ: module ของ DocType → package (`factory_training.maintenance_management`),
ชื่อ DocType scrub → โฟลเดอร์/ไฟล์ `doctype/maintenance_request/maintenance_request.py`, และชื่อ class = ชื่อ DocType
ตัดช่องว่าง (`MaintenanceRequest`) Frappe import module นั้นแล้วหา class (ดู `frappe.model.base_document.get_controller`)
(app อื่นเปลี่ยน class ได้ด้วย hook `override_doctype_class`)

### 2. ทำไม normalize `machine_code` ต้องอยู่ใน `before_insert` ไม่ใช่ `validate`?

**คำตอบ:** ลำดับใน `insert()`: `before_insert` → **ตั้งชื่อ** (`set_new_name`, ใช้ `field:machine_code`) → `validate`
ถ้า normalize ใน `validate` ชื่อเอกสารถูกสร้างจากค่าที่ยังไม่ normalize (`" cnc-001 "`) ไปแล้ว
ผล: `name` ≠ `machine_code` และสร้างรหัสซ้ำได้โดยสะกดต่างกัน

- แข็งแรง: อ้างลำดับจริงใน `frappe/model/document.py::insert()` และยกผลกระทบต่อ uniqueness

### 3. ถ้าย้าย `request_number = self.name` ไป `before_insert` จะเกิดอะไร?

**คำตอบ:** ใน `before_insert` ยังไม่มีชื่อ (`self.name` เป็น `None` หรือ hash ชั่วคราว) → `request_number` จะว่างหรือผิด
`before_save` ทำงานหลังตั้งชื่อแล้ว จึงได้ `MR-2026-xxxxx` ที่ถูกต้อง (และทำซ้ำทุกครั้งที่ save ซึ่งไม่เสียหายเพราะชื่อไม่เปลี่ยน)

### 4. ทำไม `reviewed_by` / `reviewed_date` ตั้งใน `before_submit` แทน API `approve_request`?

**คำตอบ:** การตัดสินใจ (submit) เกิดได้หลายช่องทาง: ปุ่ม Workflow ใน Desk, API, script, test
ถ้าตั้งใน API ปุ่ม "Approve" ใน Desk จะไม่ได้ค่า → ข้อมูล audit หาย ใน controller ทำงานทุกช่องทาง
และค่ามาจาก `frappe.session.user` บน server — client ปลอมไม่ได้

- แข็งแรง: ใช้คำว่า "กฎที่ต้องจริงเสมอ" / "single source of truth" และพูดถึง audit trail

### 5. กฎ "ห้ามยกเลิกถ้ามี work order ค้าง" ใน `validate` จะทำงานตอนยกเลิกไหม?

**คำตอบ:** **ไม่ทำงาน** เพราะ cancel ไม่เรียก `validate` (`run_before_save_methods()` สำหรับ action `cancel` เรียกแค่
`before_cancel` และ `_save()` ข้าม `_validate()` เมื่อ `_action == "cancel"`) จึงต้องอยู่ใน `before_cancel` ตามที่แอปทำ

### 6. Workflow ตรวจ transition vs `ALLOWED_TRANSITIONS` + `STATUS_DOCSTATUS` — ทำไมต้องมีทั้งคู่?

**คำตอบ:** Workflow ตอบ "**ใคร** (role ไหน) ทำ action ไหนได้ ในสถานะไหน" และสร้างปุ่มใน Desk แต่เป็น configuration
ที่ผู้ดูแลแก้ใน UI ได้ และไม่ตรวจบางเส้นทาง (เช่น save `status` ใหม่ด้วย docstatus เดิม หรือ `submit()` ตรง ๆ ในสถานะที่ไม่ควร)
ตารางใน controller ตอบ "**อะไร** เป็นไปได้ในเชิงธุรกิจ" และผูก status กับ docstatus ให้สอดคล้องเสมอ —
เป็น invariant ที่โค้ดอื่น (report, query) พึ่งพาได้ ตัวอย่างที่กันได้: บันทึก `status = "Approved"` โดยไม่ submit,
เรียก `submit()` บน request ที่ยัง Open

- อ่อน: "กันไว้สองชั้นเผื่อ"
- แข็งแรง: แยก "who" vs "what" และยกตัวอย่าง bypass จริงที่ controller กันได้ (test `test_status_cannot_be_set_to_approved_without_submitting`)

### 7. ทำไม `Machine._save_as_system()` ใช้ `ignore_permissions + save()` แทน `frappe.db.set_value()`?

**คำตอบ:** ช่างที่ปิดงานไม่มีสิทธิ์ write บน Machine (และไม่ควรมี) แต่ระบบต้องอัปเดตวันที่ซ่อมเป็นผลข้างเคียงของ action ที่ได้รับอนุญาต
`ignore_permissions` ข้ามเฉพาะการตรวจสิทธิ์ ขณะที่ `save()` ยังเรียก `Machine.validate()` (กฎวันที่), บันทึก version
และอัปเดต `modified` ส่วน `set_value` ข้ามทุกอย่างรวม validation → อาจเขียนข้อมูลผิดกฎได้

### 8. ถ้า `on_submit` ของ Work Order (ที่แก้ Machine) เกิด exception ข้อมูล Work Order จะเป็นอย่างไร?

**คำตอบ:** ทั้งหมดอยู่ใน transaction เดียว exception ทำให้ Frappe rollback (ใน HTTP request) → Work Order ยังไม่ถูก submit
(docstatus กลับเป็น 0) และ Machine ไม่ถูกแก้ ถ้าเรียกผ่าน service `complete_maintenance()` ที่มี `@atomic`
savepoint จะ rollback ส่วนของ action นี้ให้แม้ผู้เรียกจะ catch exception เอง

- แข็งแรง: แยกกรณี HTTP request (rollback ทั้ง request) กับกรณีที่โค้ด catch exception (ต้องใช้ savepoint)

### 9. ทำไม `test_negative_quantity_is_rejected` คาด `ValidationError` ไม่ใช่ `NonNegativeError`?

**คำตอบ:** `validate()` ของ controller ทำงาน **ก่อน** การตรวจของ framework (`_validate()` → `_validate_non_negative`)
`validate_parts()` ตรวจ `quantity <= 0` ก่อนและโยน `ValidationError` ของเราเอง จึงมาก่อน `NonNegativeError`
(`NonNegativeError` เป็น subclass ของ `ValidationError` การ assert ระดับแม่จึงถูกต้องทั้งสองกรณี)

---

## หมายเหตุสำหรับผู้สอน
- ให้ผู้เรียนวาด lifecycle ของ submit จากความจำ ถ้าลืมว่า `on_update` ทำงานก่อน `on_submit` ให้เปิด `run_post_save_methods()` อ่านด้วยกัน
- EX06: คำตอบที่ดีตั้ง `due_date` ใน `validate` หรือ `before_save` (คำนวณใหม่เมื่อ priority/request_date เปลี่ยน) และไม่เชื่อค่าจาก client
  คำตอบที่อ่อนตั้งใน `before_insert` อย่างเดียว (priority แก้ทีหลังแล้ว due_date ไม่ตาม) หรือคำนวณใน JS
