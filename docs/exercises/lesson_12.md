# Lesson 12: Final Capstone Project — Safety Inspection

> ระยะเวลา: 5 วันทำงาน (ทำคนเดียว หรือคู่ตามที่ผู้สอนกำหนด)
> ต้องผ่าน Lesson 01–11 แล้ว แนะนำให้ทำ **EX20 (Preventive Maintenance Plan)** เป็นการวอร์มอัปก่อน เพราะใช้ทักษะเกือบทั้งหมดในขนาดที่เล็กกว่า

---

## 1. วัตถุประสงค์ (Learning Objectives)

โปรเจกต์นี้วัดว่าคุณ **สร้างฟีเจอร์ ERP ขนาดเล็กได้เองตั้งแต่ต้นจนจบ** อย่างที่ junior developer ในทีมต้องทำได้:

1. แปลงความต้องการทางธุรกิจเป็น data model (DocType, Child Table, Link, Naming)
2. วางกฎทางธุรกิจให้ถูก layer (DocType JSON / Controller / Service / API) พร้อมเหตุผล
3. ออกแบบ Workflow และ mapping status ↔ docstatus ที่สอดคล้องกันเสมอ
4. กำหนดสิทธิ์ทั้งระดับ role, field (permlevel) และแถว (row-level) และบังคับบน server
5. สร้าง custom API ที่ idempotent, report ที่ permission-aware และ background job / scheduler ที่ปลอดภัย
6. เขียน automated tests ที่พิสูจน์กฎทุกข้อ
7. ทำงานแบบทีม: feature branch, Pull Request, code review ตาม [docs/GIT_WORKFLOW.md](../GIT_WORKFLOW.md) และ [docs/CODE_REVIEW_CHECKLIST.md](../CODE_REVIEW_CHECKLIST.md)

**กติกาสำคัญ:** โปรเจกต์นี้ต้องเป็นงานของคุณเอง ใช้แอป Factory Maintenance เป็น "ตัวอย่างอ้างอิง" ได้ (อ่าน, เลียนแบบรูปแบบ) แต่ต้องอธิบายได้ทุกบรรทัดที่เขียน ผู้สอนจะถามเหตุผลระหว่าง code review และ demo

---

## 2. แนวคิด (Concepts) — โจทย์ทางธุรกิจ

### 2.1 เรื่องราว

โรงงานต้องตรวจความปลอดภัยของเครื่องจักรเป็นระยะ (การ์ดป้องกัน, ปุ่มหยุดฉุกเฉิน, สายดิน, ป้ายเตือน ฯลฯ) ปัจจุบันใช้กระดาษ ทำให้:

- ไม่รู้ว่าเครื่องไหน "ไม่ได้ตรวจมานานแล้ว"
- เมื่อพบจุดอันตราย (critical) ไม่มีการสั่งซ่อมต่ออย่างเป็นระบบ
- ผู้ตรวจสอบ (auditor) ขอดูหลักฐานย้อนหลังไม่ได้

ผู้บริหารต้องการโมดูล **Safety Inspection** ที่ทำงานร่วมกับระบบซ่อมบำรุงเดิม

### 2.2 ผู้ใช้และบทบาท

| Role | ทำอะไรได้ |
|---|---|
| **Safety Officer** (role ใหม่) | สร้างและกรอกผลการตรวจ, ส่ง (submit) ผลการตรวจของตัวเอง, เห็นเฉพาะการตรวจของตัวเอง |
| Maintenance Manager | เห็นการตรวจทั้งหมด, review ผลที่ส่งแล้ว, ยกเลิกการตรวจ (ต้องมีเหตุผล), จัดการ template |
| Maintenance Auditor | อ่านการตรวจและรายงานทั้งหมด แก้ไขอะไรไม่ได้ |
| Maintenance Technician / Maintenance User | ไม่จำเป็นต้องเข้าถึงโมดูลนี้ |

### 2.3 ข้อมูลที่ต้องเก็บ (ขั้นต่ำ — ออกแบบรายละเอียดเอง)

1. **Safety Checklist Template** — แม่แบบรายการตรวจ: ชื่อแม่แบบ (ไม่ซ้ำ), ใช้กับ Machine Category ไหน (ไม่บังคับ), เปิด/ปิดใช้งาน และ **child table** รายการตรวจ (ข้อความรายการ, เป็นข้อ critical หรือไม่, คำแนะนำการตรวจ)
2. **Safety Inspection** (submittable) — เลขที่เอกสารแบบ naming series (เช่น `SI-.YYYY.-`), เครื่องจักร, แม่แบบที่ใช้, วันที่ตรวจ, ผู้ตรวจ, **child table** ผลการตรวจรายข้อ (รายการ, critical?, ผล Pass / Fail / N/A, หมายเหตุ), ผลรวม (overall result), จำนวนข้อ critical ที่ไม่ผ่าน, ข้อมูลการ review (ผู้ review, วันที่, ความเห็น), คำขอซ่อมที่เกิดตามมา (follow-up Maintenance Request), สถานะ
3. **Maintenance Settings** — เพิ่มค่าตั้ง "ต้องตรวจทุกกี่วัน" (เช่น 30 วัน)

### 2.4 Workflow ที่ต้องการ

```mermaid
stateDiagram-v2
    direction LR
    Draft --> Submitted: Submit Inspection (Safety Officer)
    Submitted --> Reviewed: Review (Maintenance Manager)
    Submitted --> Cancelled: Cancel (Maintenance Manager)
    Reviewed --> Cancelled: Cancel (Maintenance Manager)
```

- Draft แก้ไขได้; Submitted และ Reviewed **ล็อก** ผลการตรวจ; Cancelled เก็บไว้เพื่อ audit
- คุณต้องกำหนด docstatus ของแต่ละสถานะเอง และอธิบายว่าทำไม (คำใบ้: Submitted → Reviewed เป็นการเปลี่ยนบนเอกสารที่ submit แล้ว — field ไหนต้องแก้ได้หลัง submit?)
- ต้องมี controller invariants ที่ป้องกันการ "ข้ามขั้น" แบบเดียวกับ `ALLOWED_TRANSITIONS` / `STATUS_DOCSTATUS` ของแอปหลัก

### 2.5 กฎทางธุรกิจ (Business Rules)

| ID | กฎ |
|---|---|
| BR-01 | เมื่อเริ่มการตรวจ รายการตรวจต้องถูกคัดลอกจากแม่แบบโดยอัตโนมัติ (ผู้ตรวจไม่ต้องพิมพ์รายการเอง) และแม่แบบต้อง active |
| BR-02 | ห้ามตรวจเครื่องจักรที่ Retired |
| BR-03 | วันที่ตรวจต้องไม่อยู่ในอนาคต |
| BR-04 | เครื่องจักรหนึ่งเครื่องมีการตรวจที่ไม่ถูกยกเลิกได้ไม่เกินหนึ่งใบต่อวัน |
| BR-05 | ส่งผล (submit) ไม่ได้จนกว่าทุกข้อจะมีผล และข้อที่ Fail ต้องมีหมายเหตุ |
| BR-06 | ผลรวม = Fail ถ้ามีข้อ critical ใดไม่ผ่าน; จำนวนข้อ critical ที่ไม่ผ่านต้องคำนวณโดย server เสมอ (client ส่งค่ามาแก้ไม่ได้) |
| BR-07 | ผู้ตรวจ (inspector) ถูกตั้งโดย server เป็นผู้ใช้ปัจจุบัน; ผู้ review ต้องไม่ใช่ผู้ตรวจคนเดียวกัน |
| BR-08 | เมื่อส่งผลที่มีข้อ critical ไม่ผ่าน ระบบต้องสร้าง **Maintenance Request** (priority Urgent, รายละเอียดระบุข้อที่ไม่ผ่าน) **หนึ่งใบเท่านั้น** แล้วผูกไว้กับการตรวจ ถ้าเครื่องนั้นมีคำขอที่ Open อยู่แล้ว ให้ผูกกับคำขอเดิมแทนการสร้างใหม่ และแจ้งผู้จัดการ **หลัง commit** |
| BR-09 | การยกเลิกต้องมีเหตุผล |
| BR-10 | status กับ docstatus ต้องสอดคล้องกันเสมอ ไม่ว่าเอกสารจะถูกบันทึกจากช่องทางไหน |

### 2.6 API ที่ต้องมี

| Method | HTTP | ทำอะไร |
|---|---|---|
| `factory_training.api.safety_inspection.start_inspection(machine, template)` | POST | สร้างการตรวจแบบ Draft พร้อมรายการจากแม่แบบ; **idempotent**: ถ้าวันนี้มี Draft ของเครื่องนี้โดยผู้ใช้คนนี้อยู่แล้ว ให้คืนใบเดิม |
| `factory_training.api.safety_inspection.get_inspection_summary(from_date, to_date)` | GET | สรุปต่อเครื่องจักร: จำนวนการตรวจ, จำนวนที่ Fail, วันที่ตรวจล่าสุด — ต้อง permission-aware |

ทั้งสอง API ต้อง thin (เรียก service), ตรวจสิทธิ์, มี response ที่คาดเดาได้ และมีตัวอย่าง curl ในเอกสารของคุณ

### 2.7 สิทธิ์ (Permissions)

- ทำ permission matrix ของทุก DocType ใหม่ × ทุก role (read/write/create/submit/cancel/permlevel)
- Safety Officer เห็นเฉพาะการตรวจของตัวเอง — ต้องได้ผลทั้งใน **list** และเมื่อ **เปิดเอกสารด้วยชื่อ** (คิดให้ดีว่าควรใช้ If Owner หรือ hook และต้องตัดสินจากค่าที่เก็บใน database — ดูบทเรียนเรื่องช่องโหว่ใน Lesson 06/11)
- ความเห็นการ review แก้ได้เฉพาะ Maintenance Manager (คิดถึง permlevel)

### 2.8 Report, Scheduler และ Frontend

- **Script Report "Safety Inspection Summary"**: ต่อเครื่องจักร — จำนวนการตรวจ, Fail, critical failures, วันที่ตรวจล่าสุด, "เลยกำหนดตรวจ" หรือไม่ (ตาม Maintenance Settings), มี chart, permission-aware
- **Scheduler**: งานรายวันหาเครื่องจักร (ที่ยังใช้งาน) ซึ่งไม่ได้ตรวจเกินจำนวนวันที่ตั้งไว้ แล้วแจ้ง Safety Officers — ห้ามแจ้งซ้ำสำหรับเหตุการณ์เดิม, error ของเครื่องหนึ่งต้องไม่หยุดเครื่องอื่น
- **(ไม่บังคับ, คะแนนส่วน Frontend)** หน้า Vue `/maintenance/inspections` สำหรับเริ่มการตรวจและกรอกผล ใช้ frappe-ui 1.2.0 ตาม Lesson 09

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files — ใช้เป็นแบบอย่าง)

| ต้องการทำ | ดูตัวอย่างที่ |
|---|---|
| DocType + child table + fetch_from | `maintenance_management/doctype/maintenance_work_order/` และ `maintenance_work_order_part/` |
| naming series + `request_number` | `maintenance_management/doctype/maintenance_request/maintenance_request.json` |
| controller invariants, `before_submit`, `before_cancel` | `maintenance_request.py`, `maintenance_work_order.py` |
| Workflow fixtures + export | `factory_training/fixtures/workflow.json`, `hooks.py` (`fixtures`) |
| service + `@atomic` + idempotency + `for_update` | `maintenance_management/services/maintenance_service.py` |
| API บาง + response คงที่ | `factory_training/api/*.py`, `api/_responses.py` |
| row-level permission | `maintenance_management/permissions.py`, `hooks.py` |
| job หลัง commit, scheduler, dedupe, error log | `jobs/notifications.py`, `jobs/maintenance_reminders.py` |
| Script Report permission-aware | `report/work_order_status_report/` |
| test helpers และรูปแบบ test | `maintenance_management/tests/utils.py`, `tests/*.py` |
| Single DocType settings | `doctype/maintenance_settings/` |

เอกสารที่เกี่ยวข้อง: [ARCHITECTURE.md](../ARCHITECTURE.md), [PERMISSION_GUIDE.md](../PERMISSION_GUIDE.md), [WORKFLOW_GUIDE.md](../WORKFLOW_GUIDE.md), [TESTING_GUIDE.md](../TESTING_GUIDE.md), [API_DOCUMENTATION.md](../API_DOCUMENTATION.md), [GIT_WORKFLOW.md](../GIT_WORKFLOW.md)

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step — milestones และ Pull Requests)

ทำงานบน branch แยกต่อ milestone เปิด PR ไปที่ branch หลักของทีม (ตามที่ผู้สอนกำหนด) และให้เพื่อน/ผู้สอน review ก่อน merge ทุก PR ต้องมี: คำอธิบาย, วิธีทดสอบ, ผล `run-tests` และ checklist จาก [CODE_REVIEW_CHECKLIST.md](../CODE_REVIEW_CHECKLIST.md)

### Day 0 (ครึ่งวัน) — ออกแบบก่อนเขียนโค้ด

เขียนไฟล์ `docs/capstone/SAFETY_INSPECTION_DESIGN.md` ใน branch ของคุณ ประกอบด้วย:

1. ER diagram (Mermaid) ของ DocType ใหม่และความสัมพันธ์กับ Machine, Machine Category, Maintenance Request, User
2. ตาราง field ของทุก DocType (fieldname, type, reqd, unique, permlevel, read_only, allow_on_submit)
3. state diagram + ตาราง status ↔ docstatus
4. permission matrix
5. ตาราง "กฎ BR-xx อยู่ที่ไหน (JSON / Controller / Service / API) เพราะอะไร"
6. API contract (request/response ตัวอย่าง)
7. รายการ test scenarios ที่จะเขียน

ส่งให้ผู้สอนตรวจ design ก่อนเริ่ม Day 1 (เปิดเป็น PR ที่มีแค่เอกสารก็ได้)

### Day 1 — Data model

- branch: `feature/safety-inspection-doctypes`
- สร้าง role, DocTypes ทั้งหมด (ผ่าน Desk ใน developer mode แล้วตรวจไฟล์ JSON ที่ถูกสร้างก่อน commit), เพิ่ม field ใน Maintenance Settings
- test แรก: naming, mandatory, unique, child table บันทึกได้
- PR #1

### Day 2 — Controller rules

- branch: `feature/safety-inspection-rules`
- BR-01 ถึง BR-07 และ BR-10 ใน controller/service พร้อม test ของทุกกฎ (รวม "client ส่ง overall result มาเอง ต้องถูกคำนวณทับ")
- PR #2

### Day 3 — Workflow, permissions, API

- branch: `feature/safety-inspection-workflow-api`
- Workflow fixture + export, permission ทั้งสามระดับ, API ทั้งสองตัว + test ของสิทธิ์และ unauthorized access (Guest, role ผิด, Safety Officer คนอื่น)
- PR #3

### Day 4 — Integration กับระบบเดิม, scheduler, report

- branch: `feature/safety-inspection-follow-up`
- BR-08 (สร้าง/ผูก Maintenance Request หนึ่งใบ, แจ้งเตือนหลัง commit), BR-09, scheduler job, Script Report + tests (รวม test ว่าสร้าง follow-up request แค่ใบเดียวแม้ submit ถูกเรียกซ้ำ/ส่งผลซ้ำ และกรณีมีคำขอ Open อยู่แล้ว)
- PR #4

### Day 5 — ขัดเกลาและ demo

- (ไม่บังคับ) Vue page
- อัปเดตเอกสาร design ให้ตรงกับที่ทำจริง, เพิ่มตัวอย่าง curl ของ API, เขียน "วิธี demo" ทีละขั้น
- รัน `ruff check` / `ruff format` และ baseline + test ของคุณทั้งหมดบน `ft-test.localhost` ต้องผ่าน
- PR #5 และ demo 15 นาทีให้ผู้สอน (ดูหัวข้อ 6)

---

## 5. แบบฝึกหัด (Practical Exercises)

| ID | บทบาทในโปรเจกต์ | ไฟล์ |
|---|---|---|
| EX20 | วอร์มอัป: Preventive Maintenance Plan end-to-end (DocType, daily job สร้าง Preventive Work Order, API, permissions, tests) | [ex20-preventive-maintenance-plan.md](practice/ex20-preventive-maintenance-plan.md) |
| Capstone | Safety Inspection ตามโจทย์บทนี้ | — |

แบบฝึกก่อนเริ่ม (ครึ่งชั่วโมง): อ่าน BR-01 ถึง BR-10 แล้วเขียน "test name" ภาษาอังกฤษหนึ่งชื่อต่อกฎ เช่น `test_submit_requires_a_result_for_every_item` — นี่จะเป็นรายการ test ขั้นต่ำของคุณ

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output / Deliverables)

1. **โค้ด** ใน `factory_training` (DocTypes, controllers, service, API, permissions, fixtures, job, report) ผ่าน `ruff check`
2. **Automated tests** ครอบคลุม BR-01–BR-10, API, permission (รวม unauthorized), workflow transitions ที่อนุญาตและไม่อนุญาต, report, scheduler job — และ baseline suite เดิมยังผ่านทั้งหมด:
   ```bash
   bench --site ft-test.localhost run-tests --app factory_training
   ```
3. **เอกสาร** `docs/capstone/SAFETY_INSPECTION_DESIGN.md` (ภาษาไทย) + ตัวอย่าง curl
4. **Pull Requests** อย่างน้อย 4 PR ที่มี review comments และการแก้ตาม review
5. **Demo** (15 นาที) ในนามผู้ใช้จริงอย่างน้อย 3 role:
   - Safety Officer เริ่มการตรวจ (API หรือ Desk) → กรอกผล → ลองส่งโดยกรอกไม่ครบ (ต้องถูกปฏิเสธ) → ส่งผลที่มีข้อ critical ไม่ผ่าน
   - แสดง Maintenance Request ที่ถูกสร้าง/ผูกอัตโนมัติ และ notification ของผู้จัดการ
   - Maintenance Manager review; แสดงว่า Safety Officer อีกคนมองไม่เห็นการตรวจนี้
   - เปิด Script Report และรัน scheduler job ด้วยมือ
   - รัน test suite ให้ดู

### Acceptance criteria (ต้องผ่านทั้งหมด)

- [ ] กฎ BR-01 ถึง BR-10 ทำงานบน server (ทดลองผ่าน REST/console ได้ ไม่ใช่แค่ใน Desk)
- [ ] ไม่มีการแก้ไฟล์ใน `apps/frappe` และไม่มี `frappe.db.commit()` ใน controller/service/API
- [ ] status ↔ docstatus สอดคล้องเสมอ, Amend ได้เอกสาร Draft ใหม่
- [ ] Safety Officer เห็น/แก้เฉพาะของตัวเอง ทั้ง list และเปิดตามชื่อ
- [ ] follow-up Maintenance Request ไม่ถูกสร้างซ้ำ
- [ ] API idempotent และ GET/POST ถูกต้อง
- [ ] Report และ API สรุปผลเคารพสิทธิ์
- [ ] scheduler ไม่แจ้งซ้ำ และ log error ต่อรายการ
- [ ] test ทั้งหมดผ่าน บน site ใหม่ที่ไม่มี sample data
- [ ] ทุก PR ผ่าน review และอธิบายเหตุผลการออกแบบได้

### การให้คะแนน

ผู้สอนใช้ [instructor/EVALUATION_RUBRIC.md](../../instructor/EVALUATION_RUBRIC.md) (100 คะแนน) ซึ่งแบ่งเป็น: Frappe Fundamentals 10, DocType and Data Modeling 15, Python Controller 15, API Implementation 15, Permission and Security 15, Frontend Integration 10, Testing 10, Code Quality and Git Workflow 10 — ระดับ 90–100 พร้อมทำงาน junior อย่างอิสระ, 75–89 ต้องการคำแนะนำเล็กน้อย, 60–74 ต้องฝึกเพิ่ม, ต่ำกว่า 60 ทบทวนบทเรียนพื้นฐาน (ถ้าไม่ทำ Vue page คะแนน Frontend จะประเมินจากการอธิบาย/ใช้ API จาก frontend ตามที่ผู้สอนกำหนด)

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ทำไมผิด |
|---|---|
| เริ่มเขียนโค้ดโดยไม่มี design | เสียเวลาแก้ data model กลางทาง; รีวิวเหตุผลไม่ได้ |
| คำนวณ overall result ใน JS (form script) อย่างเดียว | client แก้ค่าได้ (ผิด BR-06) |
| ใช้ Workflow "Only Allow Edit For" เป็นการป้องกันการแก้ไข | ไม่บังคับบน server |
| ตั้ง Reviewed เป็น docstatus 0 หรือให้ Submitted → Draft | ผลการตรวจที่ส่งแล้วถูกแก้ได้ / Workflow บันทึกไม่ได้ |
| สร้าง Maintenance Request ใน `validate()` | ถูกสร้างซ้ำทุกครั้งที่ save และสร้างก่อนรู้ว่าบันทึกสำเร็จ |
| ไม่จัดการกรณีเครื่องมีคำขอ Open อยู่แล้ว | `DuplicateMaintenanceRequestError` ทำให้ submit การตรวจไม่ได้ |
| แจ้งเตือนโดยไม่ `enqueue_after_commit=True` | แจ้งสิ่งที่ถูก rollback |
| row-level permission แค่ใน list (query conditions) | เปิดด้วยชื่อเอกสารได้ |
| has_permission hook ตัดสินจากค่าใน memory | client ส่งค่าปลอมมาได้ |
| test รันเป็น Administrator อย่างเดียว / พึ่ง sample data | ไม่พิสูจน์สิทธิ์ / fail บน site ใหม่ |
| PR ใหญ่ก้อนเดียวตอนวันสุดท้าย | review ไม่ได้จริง, เสียคะแนน Git workflow |

---

## 8. คำถามทบทวน (Knowledge Check — เตรียมตอบระหว่าง demo)

1. ทำไมคุณเลือก docstatus แบบนี้ให้แต่ละสถานะของ Safety Inspection? field ไหนต้องเป็น `allow_on_submit` และเพราะอะไร?
2. กฎ BR-08 ควรทำงานใน hook ไหนของ lifecycle? ทำไมไม่ใช่ `validate()` หรือ `before_submit()`?
3. คุณป้องกันการสร้าง follow-up Maintenance Request ซ้ำอย่างไร ถ้ามีการเรียกพร้อมกันสองครั้ง?
4. Safety Officer ไม่มีสิทธิ์สร้าง Maintenance Request — แล้วระบบสร้างคำขอในขั้นตอน submit ได้อย่างไร? การตัดสินใจนี้ปลอดภัยเพราะอะไร?
5. ถ้า admin เพิ่ม transition ใหม่ใน Workflow ผ่าน Desk โดยไม่แก้โค้ด จะเกิดอะไรขึ้นกับระบบของคุณ? นั่นเป็นสิ่งที่ดีหรือไม่?
6. อธิบายเส้นทางของ request `start_inspection` ตั้งแต่ HTTP จนถึง database พร้อมระบุว่ากฎข้อไหนถูกตรวจที่ layer ใด
7. Report ของคุณใช้ query แบบไหน และพิสูจน์ใน test อย่างไรว่า Safety Officer เห็นเฉพาะข้อมูลของตัวเอง?
8. ถ้าต้องเพิ่มฟีเจอร์ "แนบรูปภาพหลักฐานต่อข้อที่ Fail" ต้องแก้ส่วนไหนบ้าง?

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] Design document ผ่านการตรวจจากผู้สอนก่อนเริ่มเขียนโค้ด
- [ ] Acceptance criteria ในหัวข้อ 6 ผ่านทั้งหมด
- [ ] PR อย่างน้อย 4 รายการผ่าน review
- [ ] Demo สำเร็จและตอบคำถามเหตุผลการออกแบบได้
- [ ] ได้ระดับคะแนนตาม Evaluation Rubric ที่ผู้สอนกำหนดเป็นเกณฑ์ผ่าน (แนะนำ: 75 ขึ้นไป = "Good understanding"; 90+ = พร้อมทำงาน junior อย่างอิสระ)
