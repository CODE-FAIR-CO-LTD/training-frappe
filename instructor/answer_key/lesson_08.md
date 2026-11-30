# Answer Key — Lesson 08: Workflow and Document Lifecycle

> สำหรับผู้สอนเท่านั้น

## คำตอบคำถามทบทวน

**1. ทำไมไม่ใช้ docstatus อย่างเดียวเป็นสถานะใบสั่งงาน?**
docstatus มีแค่ 3 ค่า (0/1/2) แต่ธุรกิจต้องแยก Draft (กำลังวางแผน), Open (ปล่อยให้ช่างแล้ว รอเริ่ม) และ In Progress (กำลังซ่อม) ซึ่งทั้งสามยัง **ต้องแก้ไขได้** (docstatus 0) ทั้งหมด — docstatus แยกสามสถานะนี้ไม่ได้ และการแยกมีผลจริง: ช่างกด Start ได้เฉพาะ Open, Machine เปลี่ยนเป็น Under Maintenance เมื่อ In Progress, report นับงาน Open/In Progress แยกกัน

**2. ข้อดีของการให้ Rejected เป็น docstatus 1**
การตัดสินใจ (ทั้งอนุมัติและปฏิเสธ) เป็น "หลักฐาน" — ล็อกไว้ไม่ให้ใครแก้ problem description หรือ review comment ย้อนหลัง, Frappe บังคับการล็อกให้เองโดยไม่ต้องเขียนโค้ด, `reviewed_by`/`reviewed_date` ถูกตั้งใน `before_submit` ทั้งสองกรณีด้วยโค้ดชุดเดียว และผู้ขอต้องสร้างคำขอใหม่ถ้าต้องการยื่นซ้ำ (มีประวัติชัดเจน)

**3. "Only Allow Edit For" บังคับบน server หรือไม่?**
**ไม่** (ตรวจสอบแล้วใน Frappe v16: `validate_workflow()` ไม่ตรวจ `allow_edit`) มันแค่ทำให้ฟอร์มใน Desk เป็น read-only สำหรับ role อื่น การป้องกันจริงในระบบนี้: **permlevel 1** สำหรับ field ของผู้จัดการ (`labor_rate`, `assigned_technician`, `planned_*`, `work_description`, `machine`, `maintenance_type`, `maintenance_request`) — Frappe รีเซ็ตค่ากลับเมื่อผู้ใช้ไม่มีสิทธิ์ permlevel 1 (`validate_higher_perm_levels`), **has_permission hook** (ช่างแก้ได้เฉพาะงานของตัวเอง), **docstatus 1** หลัง Complete, และกฎใน controller

**4. การโจมตี "save status = Completed โดยไม่ submit"**
`validate_workflow()` ตรวจเพียงว่า transition In Progress → Completed มีอยู่และ role ของช่างอนุญาต — ซึ่งจริง จึงปล่อยผ่าน แต่มันไม่ตรวจว่า docstatus ที่จะถูกบันทึก (0) ตรงกับ doc_status ของสถานะปลายทาง (1) ผลคือเอกสาร "Completed" ที่ยังแก้ได้ และ `before_submit`/`on_submit` ไม่ทำงาน (ไม่ตรวจข้อมูลครบ, Machine ไม่ถูกอัปเดต) โค้ดที่จับคือใน `MaintenanceWorkOrder.validate_status_change()`:
```python
expected_docstatus = STATUS_DOCSTATUS[self.status]
if self.docstatus != expected_docstatus:
    frappe.throw(..., exc=InvalidStatusTransitionError)
```
test: `test_saving_completed_status_without_submit_is_rejected`

**5. transition 0 → 1 เรียกอะไร ลำดับ hooks?**
`apply_workflow` → `doc.submit()` → `_submit()` ตั้ง docstatus = 1 แล้ว `save()` ลำดับ: `before_validate` → `validate` → `before_submit` → (Frappe `_validate`: mandatory, selects, non_negative, `validate_workflow`) → DB update → `on_update` → `on_submit` → `on_change` จากนั้น apply_workflow เพิ่ม Comment "Workflow"

**6. ทำไม Cancellation Reason อยู่ใน `before_cancel` และต้อง `allow_on_submit`?**
ตอน cancel Frappe เรียกเฉพาะ `before_cancel` / `on_cancel` — **ไม่เรียก `validate()`** กฎที่อยู่ใน validate จึงไม่ทำงาน และเอกสารที่จะ cancel ได้ต้อง submit แล้ว (docstatus 1) ซึ่งปกติแก้ไม่ได้ field เหตุผลจึงต้อง `allow_on_submit: 1` เพื่อให้ผู้จัดการกรอกผ่าน "Update after submit" ก่อนกด Cancel (permlevel 1 ทำให้เฉพาะผู้จัดการกรอกได้)

**7. Amend ต่างจากแก้เอกสารเดิมอย่างไร? ทำไมต้องบังคับ Draft?**
Amend สร้าง **เอกสารใหม่** (ชื่อ `...-1`, `amended_from` ชี้ใบเดิม) ใบเดิมยังเป็น Cancelled เพื่อ audit trail ข้อมูลถูกคัดลอกจากใบเดิม — ถ้าไม่บังคับ status ใน `before_insert` ใบใหม่อาจติด "Cancelled"/"Completed" มา (โดยเฉพาะผ่าน API หรือ `copy_doc` ใน test ที่คัดลอกทุก field) ทำให้ `validate_workflow` ปฏิเสธ ("transition not allowed from Draft to Cancelled") หรือเกิดสถานะผิด การบังคับ Draft ยังกัน API client ที่ POST `{"status": "Approved"}` ด้วย

**8. Self approval เปรียบเทียบกับ field ไหน? controller ตรวจเพิ่มอะไร?**
Frappe `has_approval_access()` เปรียบเทียบผู้กดกับ `doc.owner` (ผู้สร้างเอกสาร) ยกเว้น Administrator controller ตรวจ `requested_by` ใน `validate_review_decision()` ด้วย เพราะผู้จัดการอาจสร้างคำขอ "แทน" operator (owner = ผู้จัดการ, requested_by = operator) หรือกลับกัน — segregation of duties ควรผูกกับ "คนที่ขอ" ตามธุรกิจ ไม่ใช่แค่คนที่คลิกสร้าง นอกจากนี้การตรวจใน controller ยังทำงานแม้มีคน submit โดยไม่ผ่าน `apply_workflow`

**9. Fixtures ตอน migrate / แก้ Workflow บน production**
`bench migrate` เรียก `sync_fixtures` ซึ่ง import ไฟล์ใน `fixtures/` ด้วย `force=True` (ลบแล้วสร้างใหม่) การแก้ Workflow ผ่าน Desk บน production จะ **ถูกทับ** ในการ deploy/migrate ครั้งถัดไป วิธีที่ถูก: แก้บน dev → `bench export-fixtures --app factory_training` → commit → PR → deploy

**10. เพิ่มสถานะ "On Hold"**
ไฟล์ที่ต้องแก้: `maintenance_work_order.json` (options ของ `status`), `fixtures/workflow_state.json` (state ใหม่), `fixtures/workflow_action_master.json` (action เช่น "Hold", "Resume"), `fixtures/workflow.json` (state + transitions + roles), `constants.py` (`WorkOrderStatus.ON_HOLD`, actions), `maintenance_work_order.py` (`ALLOWED_TRANSITIONS`: In Progress ↔ On Hold, `STATUS_DOCSTATUS`: On Hold = **0** เพราะงานยังไม่เสร็จและต้องแก้ไขได้), พิจารณา `WorkOrderStatus.ACTIVE` (On Hold ยังนับเป็นงานค้าง → กระทบ `Machine.validate_status_change`, report workload), Machine status ระหว่าง On Hold, tests ใหม่, เอกสาร WORKFLOW_GUIDE ถ้าผู้เรียนตอบ docstatus 1 ให้ถามกลับว่า "ช่างจะกลับมาบันทึกต่อได้อย่างไร"

## เฉลยแบบฝึกสั้น

**ข้อ 2 — allow_edit:** `d.save()` สำเร็จและ priority เปลี่ยน (ภายใน transaction) เพราะ `allow_edit` ไม่ถูกตรวจบน server และ operator มีสิทธิ์ write แบบ If Owner ถ้าธุรกิจต้องการห้ามแก้เมื่อ Open ควรเขียนใน controller `validate()` เช่น "ถ้า status เดิมเป็น Open และผู้ใช้ไม่ใช่ Maintenance Manager ห้ามเปลี่ยน field ที่กำหนด" (เปรียบเทียบกับ `get_doc_before_save()`) หรือย้าย field ไป permlevel ที่สูงขึ้น (แต่ permlevel ไม่ผูกกับสถานะ) ให้คะแนนถ้าระบุว่าต้องเป็นกฎฝั่ง server

**ข้อ 3 — fixtures:** ข้อความกลับเป็นค่าเดิมเพราะ migrate import `fixtures/workflow.json` ทับ (delete + insert)

## ปัญหาที่ผู้เรียนมักเจอระหว่าง Step

- ไม่เห็นปุ่ม Actions: ผู้ใช้ไม่มี role ที่อนุญาตใน transition ของสถานะปัจจุบัน (เช่น operator เปิดคำขอที่ Open) — นั่นคือพฤติกรรมที่ถูก
- ปุ่ม "Create Work Order" ไม่ขึ้น: ต้อง login เป็น Maintenance Manager และคำขอต้อง Approved
- Step 4.4 ช่างไม่เห็นใบสั่งงาน: ยังไม่ได้ Release หรือเลือกช่างอีกคน
- Step 5: กด Cancel ก่อน Update เหตุผล → error ที่ตั้งใจ ให้ผู้เรียนอธิบายว่าทำไมต้อง Update ก่อน
- Step 6(ข) ได้ `DuplicateMaintenanceRequestError` แทน self approval: CMP-002 มีคำขอ Open อยู่แล้ว (จากการทดลองก่อนหน้า) ให้เปลี่ยนเครื่องจักร
