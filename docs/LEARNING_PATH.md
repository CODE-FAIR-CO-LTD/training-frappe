# เส้นทางการเรียนรู้ (Learning Path) — Factory Maintenance Training Lab

เอกสารนี้คือ "แผนที่" ของหลักสูตรทั้งหมด อ่านไฟล์นี้ก่อนเริ่มบทเรียนแรก เพื่อให้เห็นภาพว่า
แต่ละบทเรียน แบบฝึกหัด โปรเจกต์ Capstone และการสอบปลายหลักสูตรเชื่อมต่อกันอย่างไร

> เป้าหมายของหลักสูตร: เปลี่ยนนักพัฒนาที่ไม่เคยใช้ Frappe มาก่อน ให้เป็น Junior Developer
> ที่ **ออกแบบ เขียน ทดสอบ และดูแล** แอป ERP ขนาดเล็กบน Frappe Framework ได้ด้วยตัวเอง
> และที่สำคัญกว่าการจำคำสั่ง คือ **เข้าใจว่าทำไม Framework ถึงทำงานแบบนี้**

---

## 1. ภาพรวมของหลักสูตร

หลักสูตรใช้แอปจริงหนึ่งตัวเป็นแกนกลาง คือ `factory_training` (โมดูล `Maintenance Management`)
ซึ่งเป็นระบบแจ้งซ่อมและบริหารงานซ่อมบำรุงเครื่องจักรในโรงงาน:

- พนักงาน (Maintenance User) แจ้งปัญหาเครื่องจักรด้วย **Maintenance Request**
- หัวหน้างานซ่อม (Maintenance Manager) อนุมัติ/ปฏิเสธ แล้วสร้าง **Maintenance Work Order**
- ช่าง (Maintenance Technician) เริ่มงาน บันทึกสิ่งที่พบ วิธีแก้ และอะไหล่ที่ใช้ แล้วปิดงาน
- ผู้ตรวจสอบ (Maintenance Auditor) อ่านข้อมูลและรายงานได้ แต่แก้ไขไม่ได้

แอปนี้ **ทำงานได้ครบแล้ว** (Reference Application) และมี automated tests ที่ผ่านทั้งหมด
ในแต่ละบทเรียนคุณจะ (1) อ่านและทดลองโค้ดจริงของแอปนี้เพื่อเข้าใจแนวคิด แล้ว
(2) ทำแบบฝึกหัดที่ **ต่อยอด** ฟีเจอร์ใหม่ลงในแอปเดียวกัน

```mermaid
flowchart LR
    A[อ่าน LEARNING_PATH<br/>+ GETTING_STARTED] --> L1[L01 Introduction]
    L1 --> L2[L02 DocType]
    L2 --> L3[L03 Controllers]
    L3 --> L4[L04 ORM]
    L4 --> CP1{{Checkpoint 1<br/>Data & Controller}}
    CP1 --> L5[L05 Custom APIs]
    L5 --> L6[L06 Permission & Security]
    L6 --> L7[L07 Service Layer]
    L7 --> L8[L08 Workflow & Lifecycle]
    L8 --> CP2{{Checkpoint 2<br/>Backend ครบวงจร}}
    CP2 --> L9[L09 Vue 3 + Frappe UI]
    L9 --> L10[L10 Hooks & Background Jobs]
    L10 --> L11[L11 Reports & Testing]
    L11 --> CP3{{Checkpoint 3<br/>Integration}}
    CP3 --> L12[L12 Capstone<br/>Safety Inspection]
    L12 --> EX[Final Exam<br/>Spare Part Requisition]
    EX --> R[ประเมินตาม Rubric<br/>100 คะแนน]
```

---

## 2. ตารางบทเรียน

เวลาโดยประมาณนับรวมการอ่าน การทำตามขั้นตอน และแบบฝึกหัดของบทนั้น สำหรับผู้เรียนที่เขียน Python ได้
แต่ไม่เคยใช้ Frappe

| บท | หัวข้อ | เนื้อหาหลัก | เวลา (ชม.) | ต้องผ่านก่อน | แบบฝึกหัด |
|---|---|---|---|---|---|
| 01 | [Introduction to Frappe Framework](exercises/lesson_01.md) | Bench, Site, App, Module, DocType, สถาปัตยกรรม, Desk, `bench console` | 4–5 | Python พื้นฐาน, Git พื้นฐาน | [EX01](exercises/practice/ex01-environment-setup.md) |
| 02 | [Creating Your First DocType](exercises/lesson_02.md) | Field types, Naming, Link, Select, Child Table, Single, Database schema | 6–8 | L01 | [EX02](exercises/practice/ex02-machine-warranty-field.md), [EX03](exercises/practice/ex03-machine-downtime-log-doctype.md), [EX05](exercises/practice/ex05-work-order-checklist-child-table.md) |
| 03 | [Python Controllers](exercises/lesson_03.md) | `Document` class, `before_insert` / `validate` / `before_save` / `on_submit` / `before_cancel` / `on_cancel`, Document Lifecycle | 6–8 | L02 | [EX04](exercises/practice/ex04-category-default-technician.md), [EX06](exercises/practice/ex06-request-sla-due-date.md) |
| 04 | [Frappe ORM](exercises/lesson_04.md) | `get_doc`, `get_list` vs `get_all`, `get_value`, `insert`/`save`/`submit`/`cancel`, `frappe.qb`, Transaction | 5–6 | L03 | ORM drills ในบทเรียน (+ ทบทวน EX04) |
| 05 | [Creating Custom APIs](exercises/lesson_05.md) | `@frappe.whitelist`, HTTP methods, type hints, error handling, REST v1/v2, curl/Postman | 5–6 | L04 | [EX07](exercises/practice/ex07-machine-history-api.md), [EX15](exercises/practice/ex15-idempotent-cancel-work-order.md) |
| 06 | [Permission and Security](exercises/lesson_06.md) | Roles, Role Permissions, If Owner, permlevel, User Permissions, permission hooks, API security | 6–7 | L05 | [EX08](exercises/practice/ex08-api-permission-checks.md) |
| 07 | [Business Logic and Service Layer](exercises/lesson_07.md) | Separation of concerns, service functions, idempotency, transaction & savepoint | 6–8 | L06 | [EX09](exercises/practice/ex09-reassign-technician.md), [EX10](exercises/practice/ex10-overtime-labor-cost.md), [EX14](exercises/practice/ex14-prevent-overlapping-work-orders.md), [EX16](exercises/practice/ex16-bulk-assign-with-savepoints.md) |
| 08 | [Workflow and Document Lifecycle](exercises/lesson_08.md) | Workflow states/transitions, Approval, `docstatus` vs `status`, Submit/Cancel/Amend | 5–6 | L07 | [EX11](exercises/practice/ex11-request-more-info-workflow.md) |
| 09 | [Vue 3 and Frappe UI](exercises/lesson_09.md) | Composition API, `call()`, `useCall()`, `useList()`, `useDoc()`, `useNewDoc()` (frappe-ui 1.2.0) | 8–10 | L05, L06 | [EX21](exercises/practice/ex21-vue-my-work-orders-page.md), [EX22](exercises/practice/ex22-vue-request-detail-page.md) |
| 10 | [Hooks and Background Jobs](exercises/lesson_10.md) | `hooks.py`, `doc_events`, `scheduler_events`, `frappe.enqueue`, `enqueue_after_commit`, Error Log | 5–6 | L07 | [EX13](exercises/practice/ex13-machine-total-cost-background-job.md), [EX18](exercises/practice/ex18-overdue-work-order-notifications.md) |
| 11 | [Reports and Testing](exercises/lesson_11.md) | Query Builder, Query Report, Script Report, Unit/Integration Test, N+1 | 7–9 | L08, L10 | [EX12](exercises/practice/ex12-spare-part-usage-report.md), [EX17](exercises/practice/ex17-optimize-slow-query.md), [EX19](exercises/practice/ex19-write-integration-tests.md) |
| 12 | [Final Capstone Project](exercises/lesson_12.md) | ออกแบบและสร้างฟีเจอร์ "Safety Inspection" ครบวงจรด้วยตัวเอง | 12–16 | L01–L11 | [EX20](exercises/practice/ex20-preventive-maintenance-plan.md) + Capstone |

รายการแบบฝึกหัดทั้งหมด 22 ข้อ (ระดับ Beginner → Advanced) อยู่ที่ [docs/exercises/practice/README.md](exercises/practice/README.md)

---

## 3. ตารางเรียนที่แนะนำ (6 สัปดาห์, part-time ~10–12 ชม./สัปดาห์)

| สัปดาห์ | บทเรียน | งานที่ต้องส่ง | Checkpoint |
|---|---|---|---|
| 1 | L01, L02 | EX01, EX02, EX03 (PR แยกกัน) | — |
| 2 | L03, L04 | EX04, EX05, EX06 | **Checkpoint 1**: อธิบาย Document Lifecycle ได้, PR ของ EX02–EX06 ผ่าน review, exercise tests ผ่าน |
| 3 | L05, L06 | EX07, EX08, EX15 | — |
| 4 | L07, L08 | EX09, EX10, EX11, EX14, EX16 (เลือกอย่างน้อย 3 ข้อ) | **Checkpoint 2**: เดินทั้ง flow Request → Work Order → Complete ผ่าน API ด้วย curl ได้ และอธิบายได้ว่าทุกกฎถูกบังคับที่ไหน |
| 5 | L09, L10, L11 | EX12, EX13, EX17, EX18, EX19, EX21, EX22 (เลือกอย่างน้อย 4 ข้อ) | **Checkpoint 3**: test suite ของตัวเองผ่าน, รายงานใหม่ไม่มี N+1 |
| 6 | L12 | Capstone (Safety Inspection) + EX20, จากนั้นสอบ Final Exam | **Final**: สอบปฏิบัติ + ประเมินด้วย Rubric |

ถ้าเรียนเต็มเวลา (full-time) สามารถย่อเหลือ 3 สัปดาห์ได้ โดยรวมสองสัปดาห์ของตารางนี้เป็นหนึ่งสัปดาห์

### Checkpoint คืออะไร
Checkpoint คือการนั่งคุยกับผู้สอน (Instructor) 30–45 นาที ผู้เรียนต้อง:
1. demo งานที่ทำบน site ของตัวเอง
2. อธิบายโค้ดที่เขียน (ผู้สอนจะถามว่า "ทำไมต้องวางกฎนี้ใน controller ไม่ใช่ใน API?" เป็นต้น)
3. ตอบคำถามทบทวน (Knowledge-check) ของบทที่ผ่านมา

ผ่าน Checkpoint แล้วจึงไปส่วนถัดไป ถ้ายังไม่ผ่าน ผู้สอนจะชี้บทที่ต้องทบทวน

---

## 4. องค์ประกอบของหลักสูตรเชื่อมกันอย่างไร

```mermaid
flowchart TB
    subgraph Learn["เรียน (ทำความเข้าใจ)"]
        L[บทเรียน lesson_NN.md] --> D[อ่านโค้ด Reference App<br/>factory_training/]
        L --> G[คู่มือหัวข้อเฉพาะ<br/>docs/*.md]
    end
    subgraph Practice["ฝึก (ลงมือทำ)"]
        E[แบบฝึกหัด EXnn] --> T[Exercise tests<br/>factory_training/exercises/tests]
        E --> PR[Pull Request + Code Review]
    end
    subgraph Prove["พิสูจน์ (ทำได้เอง)"]
        C[Capstone L12] --> F[Final Exam]
        F --> RB[Rubric 100 คะแนน]
    end
    Learn --> Practice --> Prove
```

| องค์ประกอบ | อยู่ที่ไหน | ใช้ทำอะไร |
|---|---|---|
| บทเรียน (Lessons) | `docs/exercises/lesson_01.md` … `lesson_12.md` | อธิบายแนวคิด + ขั้นตอนลงมือทำ + drill สั้น ๆ + คำถามทบทวน |
| คู่มือหัวข้อ (Guides) | `docs/ARCHITECTURE.md`, `docs/PERMISSION_GUIDE.md`, `docs/WORKFLOW_GUIDE.md`, `docs/API_DOCUMENTATION.md`, `docs/TESTING_GUIDE.md` ฯลฯ | เอกสารอ้างอิงเชิงลึก กลับมาอ่านเมื่อทำแบบฝึกหัด |
| แบบฝึกหัด (Practice) | `docs/exercises/practice/exNN-*.md` | โจทย์ต่อยอดแอป มี requirements, hints, acceptance criteria, test scenarios |
| Exercise tests | `factory_training/exercises/tests/test_exNN_*.py` | test ที่ **ตั้งใจให้ fail** จนกว่าคุณจะทำแบบฝึกหัดเสร็จ (ปิดไว้โดย default) |
| Capstone | `docs/exercises/lesson_12.md` | สร้างฟีเจอร์ใหม่ทั้งชุดเอง ไม่มีโค้ดตัวอย่างให้ลอก |
| Final Exam | `docs/FINAL_EXAM.md` | สอบปฏิบัติ: ฟีเจอร์ "Spare Part Requisition" ทำในเวลาจำกัด |
| Rubric | `instructor/EVALUATION_RUBRIC.md` (ผู้สอนใช้) | เกณฑ์ให้คะแนน 100 คะแนน |

### คะแนนประเมิน (สรุป)

ผู้สอนให้คะแนนจาก Capstone + Final Exam + PR ระหว่างหลักสูตร ตามหมวดต่อไปนี้

| หมวด | คะแนน |
|---|---|
| Frappe Fundamentals | 10 |
| DocType and Data Modeling | 15 |
| Python Controller | 15 |
| API Implementation | 15 |
| Permission and Security | 15 |
| Frontend Integration | 10 |
| Testing | 10 |
| Code Quality and Git Workflow | 10 |
| **รวม** | **100** |

| ช่วงคะแนน | ความหมาย |
|---|---|
| 90–100 | พร้อมทำงานเป็น Junior Developer ได้อย่างอิสระ |
| 75–89 | เข้าใจดี ต้องการการดูแลเล็กน้อย |
| 60–74 | ต้องฝึกเพิ่ม |
| ต่ำกว่า 60 | ทบทวนบทเรียนพื้นฐานใหม่ |

> หมายเหตุ: เฉลยแบบฝึกหัดและเฉลยคำถามทบทวนอยู่ในโฟลเดอร์ `instructor/` ซึ่งเป็นของผู้สอน
> ลองทำเองก่อนเสมอ การดูเฉลยก่อนลงมือจะทำให้คุณ "จำ" แต่ไม่ "เข้าใจ"

---

## 5. วิธีทำงาน: หนึ่งแบบฝึกหัด = หนึ่ง Feature Branch = หนึ่ง Pull Request

ทำงานแบบทีมจริงตั้งแต่วันแรก (รายละเอียดเต็มอยู่ใน [GIT_WORKFLOW.md](GIT_WORKFLOW.md))

```mermaid
flowchart LR
    M[main] -->|git switch -c| B[feature/ex02-machine-warranty]
    B --> C[เขียนโค้ด + test<br/>commit เล็ก ๆ หลายครั้ง]
    C --> T[รัน exercise test<br/>+ baseline tests]
    T --> P[push + เปิด PR<br/>ตาม PR template]
    P --> R[Code Review<br/>ตาม CODE_REVIEW_CHECKLIST]
    R -->|แก้ตามคอมเมนต์| C
    R -->|Approve| MG[merge เข้า main]
```

ขั้นตอนต่อหนึ่งแบบฝึกหัด:

```bash
git switch main && git pull
git switch -c feature/ex02-machine-warranty

# ... เขียนโค้ด / แก้ DocType ใน Desk (developer mode) ...

# 1) exercise test ของข้อนี้ต้องผ่าน
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty

# 2) baseline test เดิมต้องยังผ่านทั้งหมด (ห้ามทำของเดิมพัง)
bench --site ft-test.localhost set-config enable_exercise_tests 0
bench --site ft-test.localhost run-tests --app factory_training

# 3) lint (รันบนเครื่องคุณ — ruff มาจาก .venv: source .venv/bin/activate)
ruff check factory_training && ruff format --check factory_training

git add -A && git commit -m "feat(machine): add warranty expiry date with validation"
git push -u origin feature/ex02-machine-warranty
# เปิด Pull Request แล้วกรอก .github/pull_request_template.md
```

ชื่อ branch ที่แนะนำ:

```text
feature/ex02-machine-warranty
feature/ex07-machine-history-api
feature/ex11-request-more-info-workflow
fix/maintenance-cost-calculation
```

---

## 6. วิธีรัน test ที่ต้องรู้ตั้งแต่วันแรก

แอปนี้มี site สองตัวใน bench เดียวกัน:

| Site | ใช้ทำอะไร |
|---|---|
| `factory-training.localhost` | site สำหรับพัฒนา มี sample data ให้ลองกดใน Desk ได้ |
| `ft-test.localhost` | site สำหรับรัน automated tests เท่านั้น (`allow_tests` เปิดอยู่) แยกออกมาเพื่อไม่ให้ test ไปยุ่งกับข้อมูลที่ใช้ฝึก |

```bash
# baseline test ทั้งแอป (ต้องผ่านเสมอ: 132 tests)
bench --site ft-test.localhost run-tests --app factory_training

# เฉพาะ DocType เดียว
bench --site ft-test.localhost run-tests --doctype "Machine"

# เฉพาะไฟล์ test เดียว
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_workflow

# เปิด/ปิด exercise tests
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
bench --site ft-test.localhost set-config enable_exercise_tests 0
```

**ทำไม exercise tests ถูกปิดไว้?** เพราะมันทดสอบฟีเจอร์ที่ "ยังไม่มี" ใน Reference App
ถ้าเปิดไว้ตลอด baseline suite จะ fail ทันที กลไกเปิด/ปิดอยู่ที่
[`factory_training/exercises/tests/base.py`](../factory_training/exercises/tests/base.py)
(decorator `@exercise("EX02")`) เมื่อปิดอยู่ test เหล่านี้จะแสดงเป็น *skipped* ใน baseline run

ถ้าใช้ Frappe Manager ให้รันคำสั่ง `bench` ข้างบนใน `fm shell factory-training.localhost`
(รายละเอียดการติดตั้งอยู่ใน [GETTING_STARTED.md](GETTING_STARTED.md))

---

## 7. เคล็ดลับการเรียนให้ได้ผล

1. **อ่านโค้ดจริงควบคู่กับบทเรียนเสมอ** — ทุกบทจะบอกว่าไฟล์ไหนเกี่ยวข้อง เปิดไฟล์นั้นใน editor แล้วอ่านคอมเมนต์ (คอมเมนต์ในโค้ดเขียนเพื่อสอน)
2. **ทดลองให้ระบบ "ปฏิเสธ" คุณ** — การเห็น error ที่ระบบโยนกลับมา (เช่น แก้สถานะเองโดยไม่ผ่าน workflow) สอนได้มากกว่าการเห็นมันทำงานถูก
3. **ถาม "ทำไม" ก่อน "อย่างไร"** — ก่อนเขียนโค้ดทุกครั้ง ถามตัวเองว่ากฎนี้ควรอยู่ชั้นไหน: DocType JSON, Controller, Service, API หรือ Frontend
4. **ใช้ Framework ก่อนเขียนเอง (Framework First)** — ถ้า Frappe มีให้แล้ว (mandatory, unique, non_negative, permission, workflow) ให้ใช้ของ Frappe
5. **อ่าน source ของ Frappe เมื่อสงสัย** — โค้ดอยู่ที่ `apps/frappe/frappe/` ใน bench ของคุณ เช่น `frappe/model/document.py` คือหัวใจของ Document Lifecycle
6. **อย่าแก้ไฟล์ใน `apps/frappe`** — ทุกการปรับแต่งทำผ่าน app ของเรา (hooks, controller, fixtures)

แหล่งอ้างอิงภายนอก: Frappe Framework documentation (https://docs.frappe.io/framework) —
ระวังว่าเอกสารออนไลน์บางหน้าเขียนสำหรับเวอร์ชันเก่า ให้ยึดพฤติกรรมของ Frappe **16.61.0**
ที่ติดตั้งอยู่ใน bench เป็นหลัก (หลักสูตรนี้ตรวจสอบกับเวอร์ชันนี้แล้ว)
