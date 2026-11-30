# เอกสารประกอบ Factory Maintenance Training Lab

ยินดีต้อนรับสู่หลักสูตรฝึก **Frappe Framework** สำหรับ developer ที่ไม่เคยใช้ Frappe มาก่อน
ตลอดหลักสูตรเราใช้ระบบจริงหนึ่งระบบเป็นตัวอย่าง: **ระบบจัดการงานซ่อมบำรุงเครื่องจักรในโรงงาน** (Frappe app `factory_training`)

- พนักงาน (Maintenance User) แจ้งปัญหาเครื่องจักร → **Maintenance Request**
- หัวหน้าซ่อมบำรุง (Maintenance Manager) พิจารณา อนุมัติ และสร้าง **Maintenance Work Order** มอบหมายช่าง
- ช่าง (Maintenance Technician) ทำงาน บันทึกสิ่งที่พบ วิธีแก้ ชั่วโมงแรงงาน และอะไหล่ที่ใช้
- ผู้ตรวจสอบ (Maintenance Auditor) ดูต้นทุนและประวัติเครื่องจักร

เป้าหมายของหลักสูตร: เมื่อจบ คุณสามารถ **ออกแบบ เขียน ทดสอบ และดูแล** Frappe app ขนาดเล็กได้ด้วยตัวเอง และอธิบายได้ว่า *ทำไม* framework ถึงทำงานแบบนี้

> เวอร์ชันที่ใช้: Frappe Framework 16.61.0 · Python 3.14 · Node 24 · frappe-ui 1.2.0 · ไม่ต้องใช้ ERPNext

---

## เริ่มตรงไหนดี

| คุณคือ… | อ่านตามลำดับนี้ |
|---|---|
| **ผู้เรียนใหม่** | [GETTING_STARTED](GETTING_STARTED.md) → [FRAPPE_FUNDAMENTALS](FRAPPE_FUNDAMENTALS.md) → [LEARNING_PATH](LEARNING_PATH.md) → บทเรียนที่ 1–12 ตามลำดับ (อ่าน reference docs ด้านล่างเมื่อบทเรียนอ้างถึง) |
| **Developer ที่รู้ Frappe อยู่แล้ว** | [ARCHITECTURE](ARCHITECTURE.md) → [WORKFLOW_GUIDE](WORKFLOW_GUIDE.md) → [PERMISSION_GUIDE](PERMISSION_GUIDE.md) → [TESTING_GUIDE](TESTING_GUIDE.md) |
| **Frontend developer** | [GETTING_STARTED](GETTING_STARTED.md) → [API_DOCUMENTATION](API_DOCUMENTATION.md) → [FRONTEND_GUIDE](FRONTEND_GUIDE.md) → [บทเรียนที่ 9](exercises/lesson_09.md) |
| **ผู้ดูแลระบบ / DevOps** | [GETTING_STARTED](GETTING_STARTED.md) → [DEPLOYMENT_GUIDE](DEPLOYMENT_GUIDE.md) |
| **ผู้สอน / Reviewer** | [LEARNING_PATH](LEARNING_PATH.md) → [CODE_REVIEW_CHECKLIST](CODE_REVIEW_CHECKLIST.md) → โฟลเดอร์ [`instructor/`](../instructor/) (เฉลย ไม่แจกผู้เรียน) |

---

## Reference docs (เอกสารอ้างอิง)

| เอกสาร | เนื้อหา |
|---|---|
| [GETTING_STARTED.md](GETTING_STARTED.md) | ติดตั้ง (Frappe Manager/Docker หรือ bench ปกติ), สร้าง site, ติดตั้ง app, ข้อมูลตัวอย่าง, ผู้ใช้ฝึก, รัน test, แก้ปัญหาที่พบบ่อย |
| [FRAPPE_FUNDAMENTALS.md](FRAPPE_FUNDAMENTALS.md) | bench / site / app / module, DocType, fieldtype, naming, docstatus, document lifecycle, request lifecycle และ transaction, Framework First, อภิธานศัพท์ |
| [ARCHITECTURE.md](ARCHITECTURE.md) | ชั้นของโค้ดและหน้าที่ (JSON, controller, service, api, queries, permissions, jobs, events, reports), ตาราง "กฎนี้ควรอยู่ที่ไหน", flow ของ `complete_maintenance` |
| [DATABASE_DESIGN.md](DATABASE_DESIGN.md) | ER diagram, ทุก field ของ 8 DocTypes, child table / single storage, index, amend, สิ่งที่ไม่ได้ออกแบบ (stock) |
| [DATABASE_ACCESS.md](DATABASE_ACCESS.md) | DocType ถูกเก็บใน MariaDB อย่างไร (table, column types, child/single, tabSeries, tabVersion) และวิธีต่อ DB โดยตรง: `bench mariadb`, Adminer, GUI client, read-only user |
| [API_DOCUMENTATION.md](API_DOCUMENTATION.md) | REST CRUD มาตรฐาน vs custom API, ตัวอย่าง curl / Postman, request & response จริง, error format |
| [PERMISSION_GUIDE.md](PERMISSION_GUIDE.md) | Role permission matrix, If Owner, User Permission, permlevel, row-level hooks, ช่องโหว่ที่พบและวิธีปิด |
| [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md) | Workflow ของ Request และ Work Order, ความสัมพันธ์ status ↔ docstatus, การ cancel/amend |
| [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) | Vue 3 + TypeScript + frappe-ui 1.2.0 (`call`, `useCall`, `useList`, `useDoc`, `useNewDoc`, `useDoctype`), dev server, build |
| [TESTING_GUIDE.md](TESTING_GUIDE.md) | Frappe test framework v16, test site แยก, controlled test data, ทดสอบ permission / job / transaction, exercise tests |
| [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) | Production ด้วย bench (supervisor, nginx, SSL), deploy/update, backup/restore, monitoring, rollback |
| [GIT_WORKFLOW.md](GIT_WORKFLOW.md) | Branching, feature branch, commit, Pull Request, code review, merge conflict |
| [CODE_REVIEW_CHECKLIST.md](CODE_REVIEW_CHECKLIST.md) | Checklist ที่ใช้ตรวจ PR ทุกตัว |

---

## หลักสูตร (Learning Path)

ภาพรวม ลำดับ และเวลาที่ใช้: [LEARNING_PATH.md](LEARNING_PATH.md)

| บท | หัวข้อ | แบบฝึกหัดหลัก |
|---|---|---|
| [01](exercises/lesson_01.md) | Introduction to Frappe Framework | EX01 |
| [02](exercises/lesson_02.md) | Creating Your First DocType | EX02, EX03, EX05 |
| [03](exercises/lesson_03.md) | Python Controllers | EX04, EX06 |
| [04](exercises/lesson_04.md) | Frappe ORM | แบบฝึกใน console (+EX04) |
| [05](exercises/lesson_05.md) | Creating Custom APIs | EX07, EX15 |
| [06](exercises/lesson_06.md) | Permission and Security | EX08 |
| [07](exercises/lesson_07.md) | Business Logic and Service Layer | EX09, EX10, EX14, EX16 |
| [08](exercises/lesson_08.md) | Workflow and Document Lifecycle | EX11 |
| [09](exercises/lesson_09.md) | Vue 3 and Frappe UI | EX21, EX22 |
| [10](exercises/lesson_10.md) | Hooks and Background Jobs | EX13, EX18 |
| [11](exercises/lesson_11.md) | Reports and Testing | EX12, EX17, EX19 |
| [12](exercises/lesson_12.md) | Final Capstone Project — "Safety Inspection" | EX20 + capstone |

แบบทดสอบปฏิบัติปลายหลักสูตร: [FINAL_EXAM.md](FINAL_EXAM.md) (feature "Spare Part Requisition")

---

## แบบฝึกหัด (Practice Exercises)

รายการทั้งหมดพร้อมคำอธิบายวิธีส่งงาน: [exercises/practice/README.md](exercises/practice/README.md)

| ID | ระดับ | เรื่อง |
|---|---|---|
| [EX01](exercises/practice/ex01-environment-setup.md) | Beginner | ตั้งค่า environment และสำรวจ app |
| [EX02](exercises/practice/ex02-machine-warranty-field.md) | Beginner | เพิ่ม field `warranty_expiry_date` พร้อม validation |
| [EX03](exercises/practice/ex03-machine-downtime-log-doctype.md) | Beginner | สร้าง DocType "Machine Downtime Log" |
| [EX04](exercises/practice/ex04-category-default-technician.md) | Beginner | ช่างประจำ Machine Category เป็นค่าเริ่มต้นของ Work Order |
| [EX05](exercises/practice/ex05-work-order-checklist-child-table.md) | Beginner | Child table checklist ใน Work Order |
| [EX06](exercises/practice/ex06-request-sla-due-date.md) | Intermediate | SLA due date ตาม priority |
| [EX07](exercises/practice/ex07-machine-history-api.md) | Intermediate | GET API ประวัติเครื่องจักร |
| [EX08](exercises/practice/ex08-api-permission-checks.md) | Intermediate | ตรวจสิทธิ์ของ API และ test unauthorized |
| [EX09](exercises/practice/ex09-reassign-technician.md) | Intermediate | เปลี่ยนช่างระหว่างงาน |
| [EX10](exercises/practice/ex10-overtime-labor-cost.md) | Intermediate | ค่าแรงล่วงเวลา |
| [EX11](exercises/practice/ex11-request-more-info-workflow.md) | Intermediate | Workflow transition "Request More Info" |
| [EX12](exercises/practice/ex12-spare-part-usage-report.md) | Intermediate | Script Report "Spare Part Usage" |
| [EX13](exercises/practice/ex13-machine-total-cost-background-job.md) | Intermediate | Background job คำนวณต้นทุนรวมของเครื่อง |
| [EX14](exercises/practice/ex14-prevent-overlapping-work-orders.md) | Advanced | กัน Work Order ช่วงเวลาซ้อนกัน |
| [EX15](exercises/practice/ex15-idempotent-cancel-work-order.md) | Advanced | API cancel แบบ idempotent |
| [EX16](exercises/practice/ex16-bulk-assign-with-savepoints.md) | Advanced | Bulk assign ด้วย savepoint ต่อรายการ |
| [EX17](exercises/practice/ex17-optimize-slow-query.md) | Advanced | แก้ query ช้า (N+1) |
| [EX18](exercises/practice/ex18-overdue-work-order-notifications.md) | Advanced | แจ้งเตือนงานเกินกำหนดรายสัปดาห์ |
| [EX19](exercises/practice/ex19-write-integration-tests.md) | Advanced | เขียน integration tests |
| [EX20](exercises/practice/ex20-preventive-maintenance-plan.md) | Advanced | Preventive Maintenance Plan ครบวงจร |
| [EX21](exercises/practice/ex21-vue-my-work-orders-page.md) | Intermediate | หน้า Vue "My Work Orders" |
| [EX22](exercises/practice/ex22-vue-request-detail-page.md) | Intermediate | หน้า Vue รายละเอียด Maintenance Request + ReviewPanel |

---

## สำหรับผู้สอน (ไม่แจกผู้เรียน)

โฟลเดอร์ [`instructor/`](../instructor/):

| ไฟล์ | เนื้อหา |
|---|---|
| [ANSWER_KEY.md](../instructor/ANSWER_KEY.md) | ดัชนีเฉลยคำถามทบทวนทุกบท (`answer_key/lesson_NN.md`) และเฉลย final exam |
| [EXERCISE_SOLUTIONS.md](../instructor/EXERCISE_SOLUTIONS.md) | ดัชนีเฉลยแบบฝึกหัด (`solutions/exNN/`) พร้อมเหตุผลและตัวอย่างโค้ดที่ผิด |
| [CODE_REVIEW_GUIDE.md](../instructor/CODE_REVIEW_GUIDE.md) | วิธีรีวิวงานผู้เรียน |
| [EVALUATION_RUBRIC.md](../instructor/EVALUATION_RUBRIC.md) | เกณฑ์ประเมิน 100 คะแนน และระดับผลการเรียน |
| [COMMON_MISTAKES.md](../instructor/COMMON_MISTAKES.md) | ข้อผิดพลาดที่พบบ่อยและวิธีอธิบาย |
| [final_exam/GRADING_GUIDE.md](../instructor/final_exam/GRADING_GUIDE.md) | คู่มือให้คะแนน final exam |

---

## โครงสร้าง repository

```text
training-frappe/
├── factory_training/     ← Frappe app (Python package) — ดู ARCHITECTURE.md
├── frontend/             ← Vue 3 frontend (ไม่บังคับ) — ดู FRONTEND_GUIDE.md
├── docs/                 ← เอกสารนี้ (ผู้เรียน, ภาษาไทย)
│   └── exercises/        ← บทเรียน lesson_01–12 และ practice/ (แบบฝึกหัด EX01–EX22)
└── instructor/           ← เฉลยและเกณฑ์ประเมิน (ผู้สอน)
```

## ข้อตกลงในเอกสาร

- เนื้อหาเป็นภาษาไทย ส่วนศัพท์เทคนิค ชื่อ API ชื่อไฟล์ และโค้ดคงเป็นภาษาอังกฤษ
- ทุกคำสั่งในเอกสารผ่านการทดสอบบน Frappe 16.61.0 (ยกเว้นที่ระบุไว้) — ถ้าเจอคำสั่งที่ใช้ไม่ได้ ให้เปิด issue หรือ PR แก้เอกสาร
- site `factory-training.localhost` = site พัฒนาที่มีข้อมูลตัวอย่าง, site `ft-test.localhost` = site สำหรับรัน automated test เท่านั้น
- ข้อมูลตัวอย่างและผู้ใช้ฝึกทั้งหมดเป็นของสมมติ
