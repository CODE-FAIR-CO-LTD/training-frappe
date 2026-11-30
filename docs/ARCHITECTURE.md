# สถาปัตยกรรมของระบบ (Architecture)

เอกสารนี้อธิบายว่าโค้ดของ `factory_training` แบ่งเป็นชั้น (layer) อย่างไร แต่ละชั้นรับผิดชอบอะไร และ **ทำไม** ถึงแบ่งแบบนี้ ไม่มากกว่านี้และไม่น้อยกว่านี้

> หลักการ: **ใช้สิ่งที่ Frappe มีให้ก่อน (Framework First)** แยกชั้นเฉพาะเมื่อมันช่วยให้กฎทางธุรกิจถูกบังคับครบทุกทางเข้า หรือช่วยให้ test ง่ายขึ้น — ไม่สร้าง abstraction เผื่ออนาคต

---

## 1. ภาพรวม

```mermaid
flowchart TB
    subgraph Clients["ทางเข้า (Clients)"]
        Desk["Desk /app<br/>(form script *.js)"]
        Vue["Vue frontend /maintenance<br/>(ไม่บังคับ)"]
        Ext["curl / Postman / ระบบอื่น"]
        Sched["Scheduler"]
    end

    subgraph Frappe["Frappe Framework (ไม่แก้ไข)"]
        REST["REST CRUD<br/>/api/resource, /api/v2/document"]
        WF["Workflow engine<br/>apply_workflow"]
        PERM["Permission engine<br/>Role / If Owner / User Permission / permlevel"]
        ORM["ORM: Document lifecycle"]
        RQ["Background jobs (RQ)"]
    end

    subgraph App["factory_training"]
        API["api/<br/>HTTP boundary (thin)"]
        SVC["services/<br/>business actions (use cases)"]
        CTRL["doctype/*/*.py<br/>controllers (invariants)"]
        JSON["doctype/*/*.json<br/>declarative rules"]
        Q["queries/<br/>read models (Query Builder)"]
        P["permissions.py<br/>row-level rules"]
        J["jobs/<br/>background work"]
        E["events/<br/>doc_events (DocType ของ app อื่น)"]
        R["report/<br/>Query & Script Reports"]
        FX["fixtures/<br/>Workflow config"]
    end

    DB[(MariaDB)]

    Desk --> REST
    Desk --> WF
    Vue --> REST
    Vue --> API
    Ext --> REST
    Ext --> API
    Sched --> J

    API --> SVC
    API --> Q
    SVC --> WF
    SVC --> ORM
    REST --> ORM
    WF --> ORM
    ORM --> CTRL
    ORM --> JSON
    ORM --> PERM
    PERM --> P
    CTRL -->|enqueue_after_commit| RQ
    RQ --> J
    J --> Q
    R --> Q
    FX -.->|import ตอน migrate| WF
    E -.->|hook บน User| ORM
    ORM --> DB
    Q --> DB
```

ประเด็นสำคัญของภาพนี้: **ทุกทางเข้าที่ "เขียน" ข้อมูลต้องผ่าน ORM → controller** ไม่ว่าจะมาจาก Desk, REST CRUD, Workflow button หรือ API ของเรา ดังนั้นกฎที่ต้องจริงเสมอจึงอยู่ใน controller/JSON และถูกบังคับครบทุกทาง

---

## 2. โครงสร้างโฟลเดอร์

```text
training-frappe/                     ← repo root = app root (bench get-app ได้ทันที)
├── pyproject.toml                   ← Python package metadata (flit), ruff config
├── factory_training/                ← Python package ของ app
│   ├── hooks.py                     ← จุดเชื่อมกับ framework ทั้งหมด
│   ├── modules.txt                  ← "Maintenance Management"
│   ├── api/                         ← custom HTTP API (business actions)
│   │   ├── maintenance_request.py   ← create_request, approve_request, reject_request
│   │   ├── maintenance_work_order.py← create_work_order, assign_technician, start/complete_maintenance
│   │   ├── dashboard.py             ← get_summary (GET)
│   │   └── _responses.py            ← รูปแบบ response ที่คงที่
│   ├── maintenance_management/      ← module: domain code ทั้งหมด
│   │   ├── doctype/                 ← 8 DocTypes (JSON + controller + form script + tests)
│   │   ├── services/                ← maintenance_service.py, maintenance_cost_service.py
│   │   ├── queries/                 ← maintenance_queries.py, link_queries.py
│   │   ├── jobs/                    ← maintenance_reminders.py, notifications.py
│   │   ├── events/                  ← user.py (doc_events ของ core User)
│   │   ├── report/                  ← 5 reports
│   │   ├── tests/                   ← integration tests ข้าม DocType + utils.py (test fixtures)
│   │   ├── permissions.py           ← has_permission + permission_query_conditions
│   │   ├── constants.py             ← ชื่อ DocType / Role / Status / Workflow action
│   │   ├── exceptions.py            ← exception class ทางธุรกิจ
│   │   └── utils.py                 ← helper ที่ใช้ซ้ำจริง ≥ 2 ที่
│   ├── fixtures/                    ← workflow.json, workflow_state.json, workflow_action_master.json
│   ├── setup/                       ← install.py (hooks), sample_data.py (ข้อมูลฝึก)
│   ├── exercises/                   ← starter code + exercise tests (skip โดยค่าเริ่มต้น)
│   └── www/maintenance.py           ← หน้า host ของ Vue frontend
├── frontend/                        ← Vue 3 + TypeScript + frappe-ui 1.2.0 (ไม่บังคับ)
├── docs/                            ← เอกสารสำหรับผู้เรียน (ภาษาไทย)
└── instructor/                      ← เฉลยและเกณฑ์ประเมิน (สำหรับผู้สอน)
```

---

## 3. หน้าที่ของแต่ละชั้น

### 3.1 DocType JSON — กฎแบบประกาศ (declarative)

ไฟล์: `maintenance_management/doctype/*/*.json` เช่น [`maintenance_work_order.json`](../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.json)

- **รับผิดชอบ:** โครงสร้างข้อมูล, ชนิด field, `reqd`/`unique`/`non_negative`, ตัวเลือกของ Select, naming, `fetch_from`, `permlevel`, Role Permission
- **ทำไม:** framework บังคับให้ทุกทางเข้าโดยไม่ต้องเขียนโค้ด และคนที่รู้ Frappe อ่านเข้าใจทันที
- **ไม่ควรมี:** อะไรที่ประกาศไม่ได้ (เงื่อนไขข้าม field, ข้าม document)

### 3.2 Controllers — กฎที่ต้องจริงเสมอ (invariants)

ไฟล์: [`machine.py`](../factory_training/maintenance_management/doctype/machine/machine.py), [`maintenance_request.py`](../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py), [`maintenance_work_order.py`](../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py), [`spare_part.py`](../factory_training/maintenance_management/doctype/spare_part/spare_part.py)

- **รับผิดชอบ:** กฎที่ต้องจริง *ไม่ว่าเอกสารจะถูกแก้ด้วยวิธีไหน* เช่น
  - วันที่ซ่อมครั้งถัดไปต้องหลังวันซ่อมล่าสุด (`Machine.validate_dates`)
  - การเปลี่ยน status ต้องเป็นไปตาม `ALLOWED_TRANSITIONS` และ status ต้องสอดคล้องกับ `docstatus` (`STATUS_DOCSTATUS`)
  - ห้ามมี Work Order ซ้ำสำหรับ request เดียว (`validate_duplicate_work_order`)
  - ปิดงานต้องกรอก findings / solution / labor hours (`before_submit`)
  - ผลข้างเคียงที่ต้องเกิดทุกครั้ง: เริ่มงาน → เครื่อง "Under Maintenance" (`on_update`), ปิดงาน → อัปเดตวันที่ของเครื่อง (`on_submit`)
- **ทำไมไม่ไว้ใน service:** ปุ่ม Workflow ใน Desk, REST `PUT`, Data Import **ไม่ผ่าน service ของเรา** ถ้ากฎอยู่ใน service อย่างเดียว ใครก็ข้ามได้
- **"Rich domain model":** เอกสารที่เป็นเจ้าของข้อมูลเป็นเจ้าของกฎ — Work Order บอกแค่ "ซ่อมเสร็จแล้ว" ส่วนการคำนวณวันที่ของเครื่องอยู่ใน `Machine.record_completed_maintenance()`

### 3.3 Services — business action (use case)

ไฟล์: [`services/maintenance_service.py`](../factory_training/maintenance_management/services/maintenance_service.py), [`services/maintenance_cost_service.py`](../factory_training/maintenance_management/services/maintenance_cost_service.py)

Service function หนึ่งตัว = การกระทำทางธุรกิจหนึ่งอย่างที่ผู้ใช้ต้องการ:

| Service | ทำอะไร |
|---|---|
| `create_maintenance_request()` | สร้าง request + ส่งเข้าพิจารณา (workflow "Send for Review") |
| `approve_maintenance_request()` / `reject_maintenance_request()` | บันทึก review comment + workflow "Approve"/"Reject" |
| `create_work_order()` | ล็อกแถวของ request (`for_update=True`), กันสร้างซ้ำ, สร้าง WO, assign (ถ้าระบุ) |
| `assign_technician()` | ตรวจสิทธิ์ permlevel 1, assign, ปล่อยงาน (Draft → Open) |
| `start_maintenance()` / `complete_maintenance()` | workflow "Start" / บันทึกผลงาน + workflow "Complete" (submit) |
| `calculate_maintenance_cost()` (ใน cost service) | คำนวณ amount ของแต่ละแถว, ค่าแรง, ค่าอะไหล่, รวม — ในหน่วยความจำ ไม่ save |

ลักษณะที่ทุก service มีร่วมกัน:

1. **โหลด + ตรวจสิทธิ์ของ action นี้** (`_get_for_action(doctype, name, "submit")`) — ตรวจ *ก่อน* ทางลัด idempotency ดังนั้นผู้ไม่มีสิทธิ์ได้ `PermissionError` เสมอ แม้ action นั้นทำไปแล้ว
2. **Idempotent** — "Approve" request ที่อนุมัติแล้วจะคืนเอกสารเดิมโดยไม่เขียนอะไร; `create_work_order()` ครั้งที่สองคืน WO เดิม (`created=False`) เหตุผล: ผู้ใช้ double-click และ network retry เป็นเรื่องปกติ
3. **เปลี่ยนข้อมูลผ่าน ORM เท่านั้น** (`doc.save()`, `apply_workflow()`) — controller validation จึงทำงานเสมอ service ไม่เคย "ข้าม" controller
4. **`@atomic`** — ครอบด้วย database savepoint: ถ้า action เขียนสองครั้ง (save comment แล้วค่อย apply workflow) แล้วครั้งที่สอง fail ครั้งแรกจะถูก rollback ด้วย ใน HTTP request ปกติ Frappe rollback ทั้ง transaction ให้อยู่แล้ว แต่ถ้าผู้เรียก *จับ* exception แล้วทำต่อ (loop, background job, test) จะเหลือข้อมูลครึ่ง ๆ กลาง ๆ — savepoint ปิดช่องนี้ (มี test: `test_failed_completion_does_not_keep_partial_changes`, `test_failed_assignment_also_undoes_the_work_order_insert`)
5. **ไม่ `frappe.db.commit()`** — ผู้เรียก (request/job) เป็นเจ้าของ transaction
6. **Log** ผ่าน `frappe.logger("factory_training")` → `logs/factory_training.log`

**ทำไม `apply_workflow()` ต้องมี save ก่อน?** `apply_workflow` โหลดเอกสารใหม่จาก database ค่าที่แก้ในหน่วยความจำจะหาย จึงมี `_save_field_if_given()` บันทึกก่อน (gotcha ที่เจอจริง)

### 3.4 `api/` — ขอบเขต HTTP (บางที่สุดเท่าที่ทำได้)

ไฟล์: [`api/maintenance_request.py`](../factory_training/api/maintenance_request.py), [`api/maintenance_work_order.py`](../factory_training/api/maintenance_work_order.py), [`api/dashboard.py`](../factory_training/api/dashboard.py)

หน้าที่ของ handler หนึ่งตัว:
1. รับ parameter (type hints ถูก Frappe validate อัตโนมัติ → `FrappeTypeError`)
2. ตรวจ *รูปร่าง* ของ input ที่ framework ตรวจไม่ได้ (เช่น `_parse_parts()` ตรวจว่า `parts` เป็น list ของ object) — **ไม่ตรวจ business rule ซ้ำ** (quantity > 0 อยู่ใน controller)
3. เรียก service **หนึ่งตัว**
4. คืน dict รูปแบบคงที่จาก [`_responses.py`](../factory_training/api/_responses.py) พร้อม `changed: true/false`

`methods=["POST"]` สำหรับ action ที่เปลี่ยนข้อมูล, `methods=["GET"]` สำหรับ `get_summary`

**ทำไม `api/` อยู่ที่ `factory_training/api/` ไม่ใช่ใน `maintenance_management/`?**
dotted path ของ API คือ *สัญญาสาธารณะ* (public contract) ที่ frontend, Postman collection และระบบภายนอกใช้: `factory_training.api.maintenance_request.approve_request` สั้น คงที่ และไม่ผูกกับการจัดโฟลเดอร์ภายใน ถ้าวันหนึ่งย้าย domain code หรือเพิ่ม module ใหม่ URL ของ API ไม่ต้องเปลี่ยน ส่วนโค้ดที่เป็นเนื้อของธุรกิจ (controller, service, query, job) อยู่ใน module `maintenance_management/` ซึ่งเป็นที่ที่ Frappe คาดหวัง (DocType ต้องอยู่ใต้ module)

### 3.5 `queries/` — การอ่านข้อมูล (read model)

ไฟล์: [`queries/maintenance_queries.py`](../factory_training/maintenance_management/queries/maintenance_queries.py), [`queries/link_queries.py`](../factory_training/maintenance_management/queries/link_queries.py)

- Query ที่ใช้ร่วมกันระหว่าง dashboard API, reports และ scheduled job
- ใช้ **`frappe.qb.get_query(..., ignore_permissions=False)`** เพื่อให้ได้ Query Builder ที่ *ใส่เงื่อนไขสิทธิ์ของผู้ใช้แล้ว* (ช่างที่เปิด dashboard หรือ report เห็นเฉพาะงานของตัวเอง) แล้วต่อ pypika (`join`, `Sum(Case())`, `groupby`) ได้
- ใช้ `frappe.qb.from_()` ตรง ๆ เฉพาะ system code ที่ไม่มีผู้ใช้ (scheduler) หรือข้อมูลที่ไม่ต้องจำกัดสิทธิ์
- ไม่มี N+1: `get_machine_history()` ใช้ 2 query เสมอไม่ว่า Work Order จะมีกี่ใบ (test `assertQueryCount`)
- `datetime_range_filter()` แก้ปัญหา `between` บนคอลัมน์ Datetime ที่ตัดวันสุดท้ายทิ้ง
- `link_queries.technician_query` ใช้กรอง dropdown ของ field `assigned_technician` ใน Desk (UX เท่านั้น controller ยังตรวจซ้ำ)

### 3.6 `permissions.py` — สิทธิ์ระดับแถว

ไฟล์: [`permissions.py`](../factory_training/maintenance_management/permissions.py) ลงทะเบียนใน `hooks.py`:

- `permission_query_conditions` → เติม `WHERE assigned_technician = <ผู้ใช้>` ให้ทุก list query ของช่าง
- `has_permission` → ตรวจตอนเปิด/บันทึกเอกสารทีละใบ **โดยดูค่าที่เก็บใน database** ไม่ใช่ค่าใน request (เราพบช่องโหว่ที่ช่างอาจแก้งานของคนอื่นโดยส่งชื่อตัวเองมา และปิดไว้แล้ว — ดู [PERMISSION_GUIDE.md](PERMISSION_GUIDE.md))
- ต้องมี **ทั้งคู่**: ไม่มีอันแรก → เห็นงานคนอื่นใน list; ไม่มีอันที่สอง → เปิดด้วยการเดาชื่อเอกสารได้

### 3.7 `jobs/` — งานเบื้องหลัง

ไฟล์: [`jobs/maintenance_reminders.py`](../factory_training/maintenance_management/jobs/maintenance_reminders.py), [`jobs/notifications.py`](../factory_training/maintenance_management/jobs/notifications.py)

- Scheduler เรียก `send_upcoming_maintenance_reminders()` ทุกวัน → function นี้ทำแค่ "มีงานไหม" แล้ว `frappe.enqueue(..., queue="long", job_id=..., deduplicate=True)` งานจริงหนึ่งก้อน
- `create_maintenance_reminders()` วนสร้าง notification ทีละเครื่อง ใช้ **savepoint ต่อเครื่อง** + `frappe.log_error()` — เครื่องหนึ่งพังไม่ทำให้เครื่องอื่นไม่ได้รับแจ้ง
- Controller ส่ง notification ด้วย `enqueue_after_commit=True` → ส่งเฉพาะเมื่อ transaction commit จริง และ job อ่านข้อมูลที่ commit แล้ว
- ข้อมูลที่บอก "สถานการณ์ตอนสั่งงาน" (เช่น ใครเป็นคน assign) ส่งเป็น argument (`assigned_by`) เพราะ job อ่าน database ตอนที่มันรัน ไม่ใช่ตอนที่ถูกสั่ง

### 3.8 `events/` — `doc_events` สำหรับ DocType ของ app อื่น

ไฟล์: [`events/user.py`](../factory_training/maintenance_management/events/user.py)

เมื่อ User (DocType ของ Frappe core) ถูกปิดการใช้งาน และยังมี Work Order ที่ Open/In Progress → แจ้ง Manager ให้ assign ใหม่
ใช้ `doc_events` เพราะ **เราไม่ใช่เจ้าของ `frappe/core/doctype/user/user.py`** และห้ามแก้ไฟล์นั้น สำหรับ DocType ของเราเอง ให้เขียนใน controller ซึ่งเป็นที่ที่คนอ่านคาดว่าจะเจอ

### 3.9 `report/` — รายงาน

| Report | ชนิด | สิทธิ์ระดับแถว |
|---|---|---|
| Maintenance Request Summary | Query Report (SQL ใน JSON) | ❌ ไม่มี → ให้เฉพาะ Manager/Auditor/System Manager |
| Work Order Status Report | Script Report | ✅ ผ่าน `frappe.qb.get_query(ignore_permissions=False)` |
| Machine Maintenance History | Script Report | ✅ |
| Maintenance Cost by Machine | Script Report (GROUP BY) | ✅ |
| Technician Workload Report | Script Report (conditional aggregation) | ✅ |

### 3.10 `setup/`, `fixtures/`, `www/`, `frontend/`, `exercises/`, `tests/`

| โฟลเดอร์ | หน้าที่ |
|---|---|
| [`setup/install.py`](../factory_training/setup/install.py) | `after_install` / `after_migrate` / `before_tests`: สร้าง Role, ตั้งค่าเริ่มต้นของ Settings — **idempotent** เพราะรันทุก migrate |
| [`setup/sample_data.py`](../factory_training/setup/sample_data.py) | ข้อมูลฝึก (สร้างผ่าน service จริง), ผู้ใช้ฝึก, reset — ใช้ได้เฉพาะ dev site (`_guard()`) |
| [`fixtures/`](../factory_training/fixtures/) | Workflow ทั้งสองตัวเป็น config ที่ app เป็นเจ้าของ → ถูก import ทับทุก migrate |
| [`www/maintenance.py`](../factory_training/www/maintenance.py) | host page ของ Vue app: redirect Guest ไป login, ใส่ `csrf_token` ใน boot |
| [`frontend/`](../frontend/) | Vue 3 + TS + frappe-ui (ไม่บังคับ) — ดู [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) |
| [`exercises/`](../factory_training/exercises/) | starter code + exercise tests ที่ skip โดยค่าเริ่มต้น |
| `doctype/*/test_*.py`, [`maintenance_management/tests/`](../factory_training/maintenance_management/tests/) | unit/integration tests ต่อ DocType และข้าม DocType (workflow, API, permission, transaction, jobs, reports) |

---

## 4. "กฎข้อนี้ควรอยู่ที่ไหน?" — ตารางตัดสินใจ

| คำถาม | ใส่ที่ | ตัวอย่างใน app |
|---|---|---|
| ประกาศได้ด้วย property ของ field ไหม (บังคับกรอก, ห้ามซ้ำ, ห้ามลบ, ตัวเลือกจำกัด)? | **DocType JSON** | `standard_cost` `non_negative`, `machine_code` `unique` |
| ต้องจริงเสมอไม่ว่าแก้ทางไหน (Desk, REST, import, script)? | **Controller** (`validate`, `before_submit` …) | วันที่ซ่อม, status ↔ docstatus, request ซ้ำ |
| เป็นขั้นตอนที่ผู้ใช้สั่ง มีหลายขั้น/หลายเอกสาร, ต้อง idempotent, ต้องล็อกกันชน? | **Service** | `create_work_order()` (lock + กันซ้ำ + assign) |
| *ใคร* (role ไหน) กดเปลี่ยน state ไหนได้ และปุ่มอะไรโผล่ใน Desk? | **Workflow** (fixture) | Manager เท่านั้นที่ Approve; ห้าม self-approval |
| role ไหนอ่าน/เขียน/submit DocType ได้? | **Role Permission** ใน JSON | Auditor อ่านอย่างเดียว |
| ใครแก้ *field* นี้ได้? | **permlevel** | `labor_rate`, `assigned_technician` = permlevel 1 |
| ผู้ใช้เห็น *เอกสารใบไหน*? | **If Owner / User Permission / `has_permission` + `permission_query_conditions`** | ช่างเห็นเฉพาะงานตัวเอง |
| ต้องตอบสนองต่อเอกสารของ app อื่น? | **`doc_events`** | User ถูกปิด → แจ้ง Manager |
| ใช้เวลานาน, ส่ง notification, ไม่ต้องรอผล? | **Background job** (`frappe.enqueue`) | reminder รายวัน, แจ้งช่าง |
| ทำตามเวลา? | **`scheduler_events`** | daily reminder |
| ช่วยผู้ใช้ตอนกรอก (default, filter dropdown, คำนวณให้ดูทันที)? | **Form script `.js`** (UX เท่านั้น — server ตรวจซ้ำเสมอ) | `set_query("assigned_technician")`, preview ค่าใช้จ่าย |

---

## 5. ตัวอย่างการไหลของ request: `complete_maintenance`

ช่าง (`ft.tech1@example.com`) ปิดงานพร้อมบันทึกอะไหล่:

```mermaid
sequenceDiagram
    autonumber
    actor Tech as ช่าง (Vue / curl)
    participant API as api.maintenance_work_order<br/>.complete_maintenance
    participant SVC as services.maintenance_service<br/>.complete_maintenance (@atomic)
    participant PERM as Permission engine<br/>+ permissions.has_work_order_permission
    participant WF as frappe.model.workflow<br/>.apply_workflow
    participant WO as MaintenanceWorkOrder<br/>(controller)
    participant COST as maintenance_cost_service
    participant M as Machine (controller)
    participant DB as MariaDB
    participant Q as RQ / after_commit

    Tech->>API: POST {work_order, findings, solution, labor_hours, parts}
    API->>API: type hints validate + _parse_parts() (รูปร่าง input)
    API->>SVC: complete_maintenance(...)
    SVC->>DB: SAVEPOINT complete_maintenance_xxxx
    SVC->>PERM: doc.check_permission("write")
    PERM->>DB: อ่าน assigned_technician ที่เก็บไว้ == ผู้ใช้?
    alt status == Completed แล้ว
        SVC-->>API: คืนเอกสารเดิม (idempotent)
    end
    SVC->>SVC: _ensure_status(In Progress)
    SVC->>WO: set findings/solution/labor_hours, append parts → save()
    WO->>WO: validate(): transitions, dates, parts > 0
    WO->>COST: set_unit_costs_from_master() (1 query) + calculate_maintenance_cost()
    WO->>DB: UPDATE work order + rows
    SVC->>WF: apply_workflow(doc, "Complete")
    WF->>WF: โหลดใหม่จาก DB, ตรวจ transition ตาม role
    WF->>WO: status = Completed → submit()
    WO->>WO: validate() + before_submit(): findings/solution/labor_hours ครบ?
    alt ข้อมูลไม่ครบ
        WO-->>SVC: IncompleteWorkOrderError
        SVC->>DB: ROLLBACK TO SAVEPOINT (undo save() ข้างบนด้วย)
        SVC-->>Tech: error 417
    end
    WO->>DB: UPDATE docstatus = 1
    WO->>M: on_submit → record_completed_maintenance()
    M->>DB: UPDATE tabMachine (last/next date, status Active)
    SVC->>DB: RELEASE SAVEPOINT
    API-->>Tech: {name, status: "Completed", total_cost, changed: true}
    Note over DB,Q: จบ request: COMMIT → after_commit callbacks รัน
```

สังเกต:
- **กฎ "ข้อมูลต้องครบ" อยู่ใน controller (`before_submit`)** ดังนั้นปุ่ม "Complete" ใน Desk ก็ถูกบังคับเหมือนกัน
- **การอัปเดตเครื่องจักรอยู่ใน `on_submit`** ไม่ใช่ใน service — ปิดงานจากทางไหนเครื่องก็ถูกอัปเดต
- **service ไม่ commit** — request เป็นเจ้าของ transaction

---

## 6. สิ่งที่เราตั้งใจ *ไม่* ทำ (และทำไม)

| ไม่มี | เหตุผล |
|---|---|
| **Repository / DAO layer** | Frappe ORM (`frappe.get_doc`, `frappe.get_list`, `frappe.qb`) *คือ* repository อยู่แล้ว ครอบอีกชั้นได้แต่โค้ดเพิ่มและซ่อนความสามารถของ framework (permission, caching, lifecycle) |
| **Custom CRUD API** (เช่น `get_machine`, `update_spare_part`) | `/api/resource/<DocType>` และ `/api/v2/document/<DocType>` มีให้พร้อม pagination, filter, field selection และตรวจสิทธิ์ครบ เขียนเองคือเสี่ยงลืมตรวจสิทธิ์ |
| **Axios client / HTTP wrapper ของเราเอง** ใน frontend | frappe-ui มี `call()`, `useCall()`, `useList()`, `useDoc()` ที่จัดการ CSRF, รูปแบบ error ของ Frappe และ cache ให้แล้ว |
| **DTO / mapper หลายชั้น** | `_responses.py` เพียงไฟล์เดียวพอสำหรับทำให้ response คงที่ |
| **Stock accounting** (ตัดสต็อกอะไหล่) | อยู่นอกขอบเขตของบทเรียน — บันทึกอะไหล่เพื่อคิดต้นทุนเท่านั้น (ดู [DATABASE_DESIGN.md](DATABASE_DESIGN.md)) |
| **Service สำหรับทุก DocType** | Machine Category / Factory Location / Spare Part ไม่มีขั้นตอนทางธุรกิจ จึงใช้ CRUD มาตรฐาน + controller เล็ก ๆ ก็พอ |

กฎทั่วไป: **เพิ่มชั้นเมื่อมันบังคับกฎได้ครบขึ้นหรือ test ง่ายขึ้นเท่านั้น**

---

อ่านต่อ: [DATABASE_DESIGN.md](DATABASE_DESIGN.md) · [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md) · [PERMISSION_GUIDE.md](PERMISSION_GUIDE.md)
