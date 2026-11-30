# พื้นฐาน Frappe Framework (Frappe Fundamentals)

เอกสารนี้อธิบายแนวคิดหลักของ Frappe สำหรับคนที่ไม่เคยใช้มาก่อน โดยใช้ app **Factory Maintenance Training Lab** เป็นตัวอย่างจริงทุกจุด
อ่านจบแล้วคุณควรตอบได้ว่า *"ทำไม Frappe ถึงออกแบบแบบนี้"* ไม่ใช่แค่ *"ต้องพิมพ์อะไร"*

> เวอร์ชันที่อ้างอิง: Frappe Framework **16.61.0**, Python 3.14

---

## 1. Frappe คืออะไร และแก้ปัญหาอะไร

Frappe คือ **full-stack web framework แบบ metadata-driven** ที่ออกแบบมาเพื่อสร้างระบบธุรกิจ (ERP, CRM, Helpdesk …) แนวคิดหลักคือ

> **"อธิบายข้อมูลของคุณครั้งเดียว (DocType) แล้ว framework สร้างที่เหลือให้"**

เมื่อคุณสร้าง DocType ชื่อ `Machine` และกำหนด field ให้ Frappe จะสร้างให้อัตโนมัติ:

| สิ่งที่ได้ฟรี | ตัวอย่างใน app นี้ |
|---|---|
| ตารางใน database | `tabMachine` |
| หน้า list / form / report ใน Desk | `/app/machine`, `/app/machine/CNC-001` |
| REST API แบบ CRUD | `GET /api/resource/Machine`, `POST /api/v2/document/Machine` |
| ระบบสิทธิ์ (Role Permission) | ใครอ่าน/เขียน/สร้าง Machine ได้ |
| ประวัติการแก้ไข (Version), comment, การแนบไฟล์ | เปิด `track_changes` ไว้ใน JSON |
| การค้นหา, filter, export, import | Data Import / Report Builder |

ถ้าเขียนเองด้วย web framework ทั่วไป (Django/Express) ทั้งหมดนี้คือหลายพันบรรทัด — นี่คือเหตุผลของหลักการ **Framework First** (หัวข้อ 10)

---

## 2. Bench, Site, App, Module

```mermaid
flowchart TB
    subgraph Bench["Bench (โฟลเดอร์ frappe-bench/)"]
        direction TB
        subgraph Apps["apps/ — โค้ด (Python package + JS)"]
            Frappe["frappe<br/>(framework)"]
            FT["factory_training<br/>(app ของเรา)"]
        end
        subgraph Sites["sites/ — ข้อมูล + config"]
            S1["factory-training.localhost<br/>site_config.json"]
            S2["ft-test.localhost<br/>site_config.json"]
        end
        Env["env/ — Python virtualenv"]
        Config["config/, Procfile, logs/"]
    end
    S1 -->|database ของตัวเอง| DB1[(MariaDB db #1)]
    S2 -->|database ของตัวเอง| DB2[(MariaDB db #2)]
    FT -->|มีหลาย module| M["Maintenance Management"]
```

| คำ | ความหมาย | ใน app นี้ |
|---|---|---|
| **Bench** | โฟลเดอร์ที่รวมทุกอย่าง + คำสั่ง `bench` (CLI) ที่ใช้จัดการ | `frappe-bench/` |
| **App** | Python package ที่เพิ่มความสามารถ (DocType, API, หน้าเว็บ) ติดตั้งได้หลาย site | `factory_training` (repo นี้ทั้ง repo คือ app) |
| **Site** | ระบบหนึ่งระบบ = **database หนึ่งตัว** + config + ไฟล์แนบ เลือกติดตั้ง app ได้ | `factory-training.localhost` (dev), `ft-test.localhost` (test) |
| **Module** | กลุ่มของ DocType/Report ภายใน app (ใช้จัดหมวดและเป็นชื่อโฟลเดอร์) | `Maintenance Management` → โฟลเดอร์ `factory_training/maintenance_management/` |

**ทำไมแยก app กับ site?** โค้ด (app) ใช้ร่วมกันได้หลายลูกค้า/หลายสภาพแวดล้อม แต่ข้อมูล (site) ต้องแยกขาดจากกัน — site `ft-test.localhost` ใช้โค้ดชุดเดียวกับ dev site แต่ test ไม่ไปปนข้อมูลตัวอย่าง

รายชื่อ module ของ app อยู่ใน [`factory_training/modules.txt`](../factory_training/modules.txt) และ app ประกาศตัวเองต่อ framework ผ่าน [`factory_training/hooks.py`](../factory_training/hooks.py)

---

## 3. DocType — หัวใจของ Frappe

**DocType** คือ "นิยามของเอกสารประเภทหนึ่ง" — เทียบได้กับ model + table + form ในคราวเดียว
**Document** คือ "เอกสารหนึ่งใบ" ของ DocType นั้น (หนึ่งแถวในตาราง) เช่น Machine `CNC-001`

DocType เก็บเป็นไฟล์ JSON ใน app เช่น [`machine.json`](../factory_training/maintenance_management/doctype/machine/machine.json) และมี **controller** (คลาส Python) คู่กันใน [`machine.py`](../factory_training/maintenance_management/doctype/machine/machine.py)

```
factory_training/maintenance_management/doctype/machine/
├── machine.json        ← นิยาม (field, naming, permission) — แก้ผ่าน Desk ใน developer mode ได้
├── machine.py          ← controller: business rule ที่เขียนเป็นโค้ด
├── machine.js          ← form script (ฝั่ง browser, เพื่อ UX เท่านั้น)
└── test_machine.py     ← automated tests
```

### ชนิดของ DocType

| ชนิด | ตั้งค่า | ใช้เมื่อ | ตัวอย่างใน app |
|---|---|---|---|
| **Normal** | (ค่าเริ่มต้น) | master data / เอกสารทั่วไป | `Machine`, `Spare Part`, `Machine Category`, `Factory Location` |
| **Submittable** | `is_submittable: 1` | เอกสารที่ต้อง "ยืนยันแล้วล็อก" มีขั้น Submit/Cancel/Amend | `Maintenance Request`, `Maintenance Work Order` |
| **Child Table** | `istable: 1` | แถวย่อยที่อยู่ในเอกสารแม่เสมอ ไม่มีตัวตนเดี่ยว ๆ | `Maintenance Work Order Part` (อะไหล่ใน Work Order) |
| **Single** | `issingle: 1` | การตั้งค่าที่มีได้ชุดเดียวทั้งระบบ | `Maintenance Settings` |

### Field และ Fieldtype ที่ใช้บ่อย

| Fieldtype | เก็บอะไร | ตัวอย่างใน app |
|---|---|---|
| `Data` | ข้อความสั้น | `machine_name`, `part_code` |
| `Text`, `Small Text` | ข้อความยาว | `problem_description`, `findings` |
| `Select` | เลือกจากค่าที่กำหนด (validate ฝั่ง server ด้วย) | `Machine.status`: Active / Under Maintenance / Inactive / Retired |
| `Link` | อ้างอิง document ของ DocType อื่น (foreign key แบบ Frappe) | `Maintenance Request.machine` → `Machine` |
| `Table` | child table | `Maintenance Work Order.parts` → `Maintenance Work Order Part` |
| `Date`, `Datetime` | วันที่ / วันเวลา | `installation_date`, `actual_start_date` |
| `Int`, `Float`, `Currency` | ตัวเลข / เงิน | `maintenance_interval_days`, `labor_hours`, `total_cost` |
| `Check` | 0/1 | `Spare Part.is_active` |
| `Section Break`, `Column Break` | จัด layout ของ form (ไม่มีคอลัมน์ใน DB) | `machine_details_section` |

Property ของ field ที่ framework บังคับให้เอง (เขียนใน JSON ไม่ต้องเขียนโค้ด):

- `reqd` — ห้ามว่าง (`frappe.MandatoryError`)
- `unique` — ห้ามซ้ำ (unique index ใน DB → `frappe.DuplicateEntryError`)
- `non_negative` — ห้ามติดลบ (`frappe.NonNegativeError`) เช่น `Spare Part.standard_cost`
- `read_only` — แก้ไม่ได้ใน **form** (⚠️ แต่ API ยังส่งค่ามาได้ — controller ต้องเป็นคนตั้งค่าจริง เช่น `requested_by`)
- `fetch_from` — ดึงค่าจาก document ที่ link อยู่ เช่น `machine_name` ดึงจาก `machine.machine_name`
- `permlevel` — ระดับสิทธิ์ของ field (หัวข้อ 8) เช่น `labor_rate` อยู่ permlevel 1 แก้ได้เฉพาะ Manager
- `no_copy` — ไม่ copy เมื่อ duplicate/amend เช่น `status`, `findings`
- `allow_on_submit` — แก้ได้แม้ submit แล้ว เช่น `cancellation_reason`

### Naming — document ได้ชื่อ (`name`) อย่างไร

`name` คือ primary key ของทุก document ตั้งได้หลายแบบด้วย `autoname`:

| วิธี | `autoname` | ตัวอย่างใน app | ได้ชื่อ |
|---|---|---|---|
| By fieldname | `field:machine_code` | `Machine`, `Spare Part`, `Machine Category`, `Factory Location` | `CNC-001`, `BRG-6205` |
| Naming Series | `naming_series:` + field `naming_series` | `Maintenance Request` (series `MR-.YYYY.-`) | `MR-2026-00001` |
| Expression | `format:MWO-{YYYY}-{#####}` | `Maintenance Work Order` | `MWO-2026-00001` |
| Hash / Autoincrement / Prompt | `hash`, `autoincrement`, `prompt` | (ไม่ได้ใช้) | `a1b2c3…`, `1`, ตามที่ผู้ใช้พิมพ์ |

ข้อควรรู้: ชื่อถูกสร้าง **หลัง** `before_insert` และ **ก่อน** `validate` — นี่คือเหตุผลที่ `Machine.before_insert()` ต้องแปลง `machine_code` เป็นตัวพิมพ์ใหญ่ก่อน (ถ้าไปทำใน `validate()` ชื่อจะถูกสร้างจากค่าที่ยังไม่แปลงแล้ว)

### Standard columns — ทุก DocType มีให้อัตโนมัติ

| Column | ความหมาย |
|---|---|
| `name` | primary key |
| `owner` | ผู้สร้าง (ใช้กับสิทธิ์ "If Owner") |
| `creation` | เวลาที่สร้าง |
| `modified` | เวลาที่แก้ล่าสุด (ใช้ตรวจ "เอกสารถูกคนอื่นแก้ไปแล้ว" ตอน save) |
| `modified_by` | ผู้แก้ล่าสุด |
| `docstatus` | สถานะการ submit: 0 / 1 / 2 (หัวข้อ 4) |
| `idx` | ลำดับ (สำคัญกับแถวใน child table) |
| `parent`, `parenttype`, `parentfield` | เฉพาะ child table: ชี้ว่าแถวนี้อยู่ใน document ไหน, DocType ไหน, field ไหน |

---

## 4. `docstatus` — สถานะการ Submit (ต่างจาก `status` ทางธุรกิจ)

| `docstatus` | ชื่อ | ความหมาย | แก้ไขได้ไหม |
|---|---|---|---|
| `0` | Draft | กำลังทำ | ได้ |
| `1` | Submitted | ยืนยันแล้ว **ล็อก** | ไม่ได้ (ยกเว้น field ที่ `allow_on_submit`) |
| `2` | Cancelled | ยกเลิกแล้ว (ยังเก็บไว้เป็นหลักฐาน) | ไม่ได้ — ต้อง **Amend** เป็นเอกสารใหม่ |

```mermaid
stateDiagram-v2
    [*] --> Draft: insert()
    Draft --> Draft: save()
    Draft --> Submitted: submit()
    Submitted --> Cancelled: cancel()
    Cancelled --> [*]
    note right of Cancelled
        Amend = สร้าง document ใหม่
        (amended_from = ใบเดิม, docstatus = 0)
    end note
```

**อย่าสับสน `docstatus` กับ `status`!** `docstatus` คือกลไกของ framework (ล็อกเอกสาร) ส่วน `status` คือ field ทางธุรกิจของเรา Work Order มี 5 status แต่ map ลง docstatus แค่ 3 ค่า:

| `status` (Work Order) | `docstatus` |
|---|---|
| Draft, Open, In Progress | 0 |
| Completed | 1 |
| Cancelled | 2 |

ความสัมพันธ์นี้ถูกบังคับใน controller (`STATUS_DOCSTATUS` ใน [`maintenance_work_order.py`](../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py)) — รายละเอียดใน [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md)

---

## 5. Document Lifecycle — Frappe เรียก method ไหนเมื่อไร

Controller เป็นคลาสที่สืบทอดจาก `frappe.model.document.Document` เมื่อเรียก `doc.insert()`, `doc.save()`, `doc.submit()`, `doc.cancel()` Frappe จะเรียก method ("controller hook") ของเราตามลำดับคงที่:

```mermaid
sequenceDiagram
    autonumber
    participant Caller as Caller (API / Desk / service)
    participant Doc as Document (controller ของเรา)
    participant FW as Frappe (ภายใน)
    participant DB as MariaDB

    rect rgb(235, 245, 255)
    Note over Caller,DB: doc.insert()
    Caller->>FW: insert()
    FW->>FW: check_permission("create")
    FW->>Doc: before_insert()
    FW->>FW: set_new_name()  (autoname)
    FW->>Doc: before_validate(), validate()
    FW->>Doc: before_save()
    FW->>FW: _validate(): mandatory, select, non_negative, workflow, ...
    FW->>DB: INSERT
    FW->>Doc: after_insert()
    FW->>Doc: on_update()
    end

    rect rgb(240, 255, 240)
    Note over Caller,DB: doc.save() (document ที่มีอยู่แล้ว)
    Caller->>FW: save()
    FW->>FW: check_permission("write"), check_if_latest()
    FW->>Doc: before_validate(), validate(), before_save()
    FW->>FW: _validate()
    FW->>DB: UPDATE
    FW->>Doc: on_update()
    end

    rect rgb(255, 248, 230)
    Note over Caller,DB: doc.submit()  (docstatus 0 → 1)
    Caller->>FW: submit()
    FW->>Doc: validate(), before_submit()
    FW->>DB: UPDATE docstatus = 1
    FW->>Doc: on_update(), on_submit()
    end

    rect rgb(255, 235, 235)
    Note over Caller,DB: doc.cancel()  (docstatus 1 → 2)
    Caller->>FW: cancel()
    FW->>Doc: before_cancel()   (validate() ไม่ถูกเรียก!)
    FW->>DB: UPDATE docstatus = 2
    FW->>Doc: on_cancel()
    end
```

สิ่งที่ควรจำ (ทั้งหมดตรวจกับ source code `frappe/model/document.py` ของ v16 แล้ว):

1. **`validate()` ของเราทำงานก่อนการตรวจแบบ declarative ของ framework** (mandatory, select options, non_negative) — เช่นใน Work Order กฎ "quantity ต้องมากกว่า 0" ของเราจะแจ้งก่อน `NonNegativeError`
2. **ตอน cancel ไม่มีการเรียก `validate()`** — กฎตอนยกเลิกต้องอยู่ใน `before_cancel()` (เช่น Work Order ต้องมี `cancellation_reason`)
3. **ใช้ `before_*` เพื่อ "ตรวจ/ปรับค่า"**, ใช้ **`on_*` / `after_*` เพื่อ "ผลข้างเคียง"** (อัปเดตเอกสารอื่น, ส่ง notification) เพราะตอนนั้นข้อมูลผ่านการตรวจและถูกเขียนแล้ว
4. **`self.get_doc_before_save()` / `self.has_value_changed("field")`** ใช้รู้ว่าอะไรเปลี่ยนไปใน save ครั้งนี้

ตัวอย่างจริงในโปรเจกต์:

| Hook | ใช้ทำอะไรใน app นี้ |
|---|---|
| `before_insert` | Machine/Spare Part: แปลง code เป็นตัวใหญ่ก่อนตั้งชื่อ · Request: บังคับ `status = Draft` และ `requested_by = ผู้ใช้ปัจจุบัน` |
| `validate` | ตรวจวันที่, ตรวจ request ซ้ำ, ตรวจการเปลี่ยน status, คำนวณค่าใช้จ่าย |
| `before_save` | ตั้ง `request_number` / `work_order_number` = `name` |
| `before_submit` | Request: ต้องมีผลการพิจารณา + บันทึกผู้อนุมัติ · Work Order: ต้องกรอก findings/solution/labor hours ครบ |
| `on_update` | Work Order เริ่มงาน → เครื่องจักรเป็น "Under Maintenance" · ปล่อยงาน → แจ้งช่าง |
| `on_submit` | Work Order เสร็จ → อัปเดตวันที่ซ่อมล่าสุด/ครั้งถัดไปของเครื่อง · Request ตัดสินแล้ว → แจ้งผู้แจ้ง |
| `before_cancel` / `on_cancel` | Work Order: ต้องมีเหตุผล / คำนวณวันที่ซ่อมของเครื่องใหม่ |

---

## 6. Request Lifecycle — จาก HTTP ถึง Database และ Transaction

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser / curl / Vue
    participant N as nginx
    participant G as gunicorn (frappe.app)
    participant H as Router / frappe.handler
    participant C as Whitelisted method / REST handler
    participant O as ORM (Document)
    participant D as MariaDB

    B->>N: POST /api/method/factory_training.api.maintenance_request.approve_request
    N->>G: proxy
    G->>G: frappe.init(site) + connect DB + ตรวจ session/token + CSRF
    G->>H: route ตาม path
    H->>H: frappe.is_whitelisted(method) + ตรวจ HTTP method (POST เท่านั้น)
    H->>C: เรียก function (type hints ถูก validate)
    C->>O: service → frappe.get_doc / apply_workflow / save
    O->>D: SELECT / UPDATE (ใน transaction เดียว)
    alt สำเร็จ และเป็น POST/PUT/DELETE
        G->>D: COMMIT
        G->>G: รัน after_commit callbacks (เช่น job ที่ enqueue_after_commit=True)
    else เกิด exception
        G->>D: ROLLBACK ทั้งหมด
        G-->>B: error JSON (exc_type, message) + HTTP status
    else เป็น GET
        G->>D: ROLLBACK (ยกเว้นตั้ง frappe.local.flags.commit = True)
    end
    G-->>B: response JSON
```

เส้นทาง (path) หลักที่ต้องรู้:

| Path | ใครจัดการ | ใช้ทำอะไร |
|---|---|---|
| `/api/method/<dotted.path>` | `frappe.handler` (REST v1) | เรียก function ที่มี `@frappe.whitelist()` คืนค่าใน key `message` |
| `/api/v2/method/<dotted.path>` | `frappe.api.v2` | เหมือนด้านบน แต่คืนค่าใน key `data` (frappe-ui `useCall` ใช้แบบนี้) |
| `/api/resource/<DocType>[/<name>]` | `frappe.api.v1` | CRUD มาตรฐาน (list, get, insert, update, delete) |
| `/api/v2/document/<DocType>[/<name>]` | `frappe.api.v2` | CRUD มาตรฐานแบบ v2 (frappe-ui `useList`/`useDoc`) |
| `/app/...` | Desk (SPA ของ Frappe) | หน้าจอสำหรับผู้ใช้ภายใน |
| `/<route>` เช่น `/maintenance` | Website router (`www/`, Web Page, Web Form) | หน้าเว็บ/portal, frontend Vue ของเรา |

**Transaction ต่อ request** คือเหตุผลที่โค้ดใน app นี้ **ไม่เรียก `frappe.db.commit()` เอง** (ยกเว้นคำสั่ง CLI อย่าง `create_sample_data` ที่ไม่มี request ครอบ):
- ถ้าทุกอย่างสำเร็จ Frappe commit ให้ทีเดียว
- ถ้ามี error ตรงไหน Frappe rollback ทั้งหมด → ไม่มีข้อมูลครึ่ง ๆ กลาง ๆ
- ถ้าคุณ commit กลางทาง แล้ว error เกิดทีหลัง ส่วนที่ commit ไปแล้ว**ย้อนไม่ได้**

ข้อยกเว้นที่ต้องรู้: ถ้าโค้ด *จับ* exception แล้วทำงานต่อใน transaction เดิม (loop, background job, test) การเขียนครั้งแรกจะค้างอยู่ — app นี้แก้ด้วย savepoint (`@atomic` ใน [`maintenance_service.py`](../factory_training/maintenance_management/services/maintenance_service.py)) ดู [ARCHITECTURE.md](ARCHITECTURE.md)

---

## 7. Desk, Website และ REST API — 3 ประตูเข้าสู่ข้อมูลเดียวกัน

| | Desk (`/app`) | Website / Portal (`/maintenance`, Web Form) | REST API |
|---|---|---|---|
| สำหรับ | ผู้ใช้ภายใน (System User) | ผู้ใช้ทั่วไป / หน้าจอเฉพาะงาน | ระบบอื่น, mobile, frontend ของเรา |
| สร้างอย่างไร | อัตโนมัติจาก DocType + form script (`*.js`) | `www/*.py` + HTML / Vue app | อัตโนมัติ (CRUD) + `@frappe.whitelist()` (business action) |
| ตัวอย่างใน app | `/app/maintenance-work-order` | Vue frontend ที่ `/maintenance` (ไม่บังคับ) | `factory_training.api.*` |

**ทั้งสามประตูวิ่งผ่าน ORM และ controller ตัวเดียวกัน** ดังนั้นกฎที่อยู่ใน controller จะถูกบังคับเหมือนกันทุกทาง — นี่คือเหตุผลที่ห้ามใส่ business rule ไว้แค่ใน form script (`.js`) หรือแค่ใน Vue: ผู้ใช้เรียก REST API ตรง ๆ ข้ามหน้าจอได้เสมอ

---

## 8. สิทธิ์ (Permission) แบบย่อ

Frappe ตรวจสิทธิ์หลายชั้น (รายละเอียดเต็มใน [PERMISSION_GUIDE.md](PERMISSION_GUIDE.md)):

1. **Role Permission** — role ไหนทำอะไรกับ DocType ไหนได้ (read/write/create/delete/submit/cancel/amend/report/export…) กำหนดใน JSON ส่วน `permissions`
2. **If Owner** — สิทธิ์ใช้กับเอกสารที่ตัวเองสร้างเท่านั้น (Maintenance User เห็นเฉพาะ request ของตัวเอง)
3. **User Permission** — จำกัดตามค่าของ Link field (ft.operator2 เห็นเฉพาะเครื่องใน "Plant B - Press Shop")
4. **permlevel** — สิทธิ์ระดับ field (ช่างแก้ `labor_rate` ไม่ได้ ระบบคืนค่าเดิมให้เงียบ ๆ)
5. **Hook ในโค้ด** — `has_permission` + `permission_query_conditions` ใน [`hooks.py`](../factory_training/hooks.py) (ช่างเห็นเฉพาะ Work Order ที่ assign ให้ตัวเอง)

---

## 9. Hooks — app ต่อเข้ากับ framework อย่างไร

[`hooks.py`](../factory_training/hooks.py) คือ "ใบสมัคร" ที่ app บอก framework ว่าจะเพิ่มอะไร ไม่มีการแก้ไฟล์ของ Frappe เลย:

| Hook | ใน app นี้ | เมื่อไรถูกเรียก |
|---|---|---|
| `after_install`, `after_migrate`, `before_tests` | `factory_training.setup.install.*` | ติดตั้ง app / ทุก `bench migrate` / ก่อนรัน test |
| `fixtures` | Workflow State, Workflow Action Master, Workflow | `bench export-fixtures` (export) / `migrate` (import ทับ) |
| `permission_query_conditions`, `has_permission` | `maintenance_management/permissions.py` | ทุก list query / ทุกการเปิด document |
| `doc_events` | `"User": {"on_update": ...}` | เมื่อ User (DocType ของ Frappe core) ถูกบันทึก |
| `scheduler_events` | `"daily": [...send_upcoming_maintenance_reminders]` | ทุกวัน โดย scheduler |
| `website_route_rules` | `/maintenance/<path>` → `maintenance` | ทุก request ของหน้าเว็บ |
| `export_python_type_annotations` | `True` | ตอน save DocType ใน developer mode |

**ทำไมใช้ hook แทนการแก้ core?** โค้ดของ Frappe ถูกเขียนทับทุกครั้งที่ `bench update` และใช้ร่วมกันทุก app — การแก้ core คือ bug ที่รอวันระเบิดและอัปเกรดไม่ได้

---

## 10. Framework First — และทำไม

> **ใช้ความสามารถที่ framework มีให้ก่อนเสมอ เขียนโค้ดเองเฉพาะสิ่งที่ประกาศ (declare) ไม่ได้**

ตัวอย่างจาก [`spare_part.py`](../factory_training/maintenance_management/doctype/spare_part/spare_part.py) — สังเกตสิ่งที่ **ไม่มี** ในไฟล์:

| กฎ | เราไม่เขียนโค้ด เพราะ… |
|---|---|
| `part_code` ห้ามซ้ำ | `unique: 1` + `autoname: field:part_code` ใน JSON |
| `part_name` ห้ามว่าง | `reqd: 1` |
| `standard_cost` ห้ามติดลบ | `non_negative: 1` → Frappe โยน `NonNegativeError` ให้ |
| CRUD API ของ Spare Part | มี `/api/resource/Spare Part` อยู่แล้ว (พร้อมตรวจสิทธิ์) |
| ใครแก้ Spare Part ได้ | Role Permission ใน JSON |

เหตุผล:
1. **บังคับทุกทางเข้า** — กฎใน JSON ใช้กับ Desk, REST API, Data Import, script เหมือนกันหมด
2. **โค้ดน้อย = bug น้อย** — framework ถูกทดสอบโดยผู้ใช้ทั่วโลกแล้ว
3. **คนอื่นอ่านเข้าใจ** — developer Frappe ทุกคนรู้ว่า `reqd` แปลว่าอะไร แต่ต้องอ่านโค้ดของคุณถึงจะรู้ว่า `if not x: throw` ซ่อนอยู่ตรงไหน
4. **อัปเกรดง่าย** — ไม่ต้องดูแลโค้ดซ้ำซ้อนกับของ framework

สิ่งที่ "ประกาศไม่ได้" จึงต้องเขียนโค้ด เช่น "วันซ่อมครั้งถัดไปต้องหลังวันซ่อมล่าสุด", "ห้ามแจ้งซ่อมเครื่องที่ปลดระวาง", "ห้ามอนุมัติคำขอที่ตัวเองเป็นคนแจ้ง"

---

## 11. Glossary (อภิธานศัพท์)

| คำ | ความหมาย |
|---|---|
| **amend** | สร้างเอกสารฉบับแก้ไขจากเอกสารที่ cancel แล้ว (`amended_from` ชี้ไปใบเดิม) |
| **apply_workflow** | function ของ Frappe ที่ทำ workflow action (เช่น "Approve") ให้ document ตรวจสิทธิ์ตาม role ใน Workflow |
| **bench** | CLI + โฟลเดอร์ที่รวม apps และ sites |
| **child table** | DocType ที่ `istable = 1` เก็บแถวย่อยของเอกสารแม่ |
| **controller** | คลาส Python ของ DocType (เช่น `Machine(Document)`) ที่มี lifecycle hook |
| **CSRF token** | token ที่ browser ต้องส่งมากับ POST/PUT/DELETE เพื่อกันการปลอม request |
| **Desk** | UI สำหรับผู้ใช้ภายในที่ `/app` |
| **developer mode** | โหมดที่การแก้ DocType ใน Desk ถูกเขียนกลับเป็นไฟล์ JSON ใน app (ห้ามใช้ใน production) |
| **DocType** | นิยามของเอกสารประเภทหนึ่ง (schema + form + permission) |
| **Document** | เอกสารหนึ่งใบของ DocType |
| **docstatus** | 0 Draft, 1 Submitted, 2 Cancelled |
| **doc_events** | hook ที่ทำให้ app ตอบสนองต่อ event ของ DocType ของ app อื่นได้ |
| **enqueue** | ส่งงานไปทำใน background worker (`frappe.enqueue`) |
| **fixture** | record การตั้งค่าที่ app เป็นเจ้าของ ถูก import ตอน migrate (`factory_training/fixtures/*.json`) |
| **idempotent** | เรียกซ้ำกี่ครั้งก็ได้ผลเท่าครั้งเดียว (เช่น "Approve" สองครั้ง) |
| **Link field** | field ที่อ้างถึง `name` ของ document อื่น |
| **migrate** | `bench migrate` — sync schema, รัน patch, import fixtures ให้ตรงกับโค้ด |
| **naming series** | รูปแบบเลขเอกสารอัตโนมัติ เช่น `MR-.YYYY.-` → `MR-2026-00001` |
| **ORM** | ชั้นที่แปลง document ↔ database (`frappe.get_doc`, `doc.save()`, `frappe.get_list` …) |
| **permlevel** | ระดับสิทธิ์ของ field; role ต้องมีสิทธิ์ที่ permlevel นั้นจึงจะแก้ field ได้ |
| **Query Builder** | `frappe.qb` — สร้าง SQL ด้วย Python (pypika) แทนการเขียน string SQL |
| **savepoint** | จุดย่อยใน transaction ที่ rollback กลับไปได้โดยไม่ยกเลิกทั้ง transaction |
| **scheduler** | process ที่รัน `scheduler_events` ตามเวลา |
| **service (layer)** | function ที่แทน business action หนึ่งอย่าง (ของ app นี้อยู่ใน `services/`) |
| **Single DocType** | DocType ที่มีได้ record เดียว เก็บใน `tabSingles` |
| **site** | ระบบหนึ่งระบบ = database หนึ่งตัว + config |
| **submittable** | DocType ที่มีขั้น submit/cancel (`is_submittable = 1`) |
| **whitelist** | `@frappe.whitelist()` — อนุญาตให้เรียก function ผ่าน HTTP |
| **worker** | process ที่ดึงงานจาก Redis queue (RQ) มาทำในเบื้องหลัง |
| **Workflow** | การตั้งค่าว่า document เปลี่ยน state ได้อย่างไร และ role ไหนกดปุ่มไหนได้ |

---

อ่านต่อ: [ARCHITECTURE.md](ARCHITECTURE.md) — app นี้แบ่งโค้ดเป็นชั้นอย่างไรและทำไม
