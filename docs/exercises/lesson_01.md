# Lesson 01: Introduction to Frappe Framework

> ระยะเวลาโดยประมาณ: 4–5 ชั่วโมง · ต้องผ่านก่อน: Python พื้นฐาน, Git พื้นฐาน, ติดตั้งตาม [GETTING_STARTED.md](../GETTING_STARTED.md) แล้ว

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ คุณจะสามารถ:

1. อธิบายความหมายและความสัมพันธ์ของ **Bench, Site, App, Module, DocType และ Document** ได้
2. วาดภาพสถาปัตยกรรมของ Frappe (Browser → Web server → Python → Database, Redis, Worker, Scheduler) และบอกได้ว่าแต่ละส่วนมีหน้าที่อะไร
3. เปิดใช้งาน bench, login เข้า Desk และสำรวจแอป `factory_training` ในมุมมองของผู้ใช้แต่ละ Role
4. ใช้ `bench --site <site> console` เพื่อถามข้อมูลจากระบบด้วย Python
5. อธิบายได้ว่า **ทำไม Frappe จึงให้เราสร้างแอปแยก แทนการแก้โค้ดของ Framework**

---

## 2. แนวคิด (Concepts)

### 2.1 Frappe คืออะไร

Frappe Framework เป็น **full-stack web framework** ภาษา Python + JavaScript ที่ออกแบบมาสำหรับ
แอปประเภท "ข้อมูลธุรกิจ" (business applications) เช่น ERP, CRM, Helpdesk
จุดเด่นคือ **metadata-driven**: คุณ *ประกาศ* ว่าข้อมูลหน้าตาเป็นอย่างไร (DocType) แล้ว Framework
สร้างให้เกือบทุกอย่างโดยอัตโนมัติ:

| สิ่งที่ประกาศใน DocType | สิ่งที่ Frappe สร้างให้ |
|---|---|
| รายการ fields และชนิดข้อมูล | ตารางในฐานข้อมูล (`tabMachine`) และการ migrate schema |
| field บังคับกรอก (`reqd`), ไม่ซ้ำ (`unique`), ห้ามติดลบ (`non_negative`) | การตรวจสอบฝั่ง server ทุกช่องทาง |
| สิทธิ์ (permissions) | การตรวจสิทธิ์ใน Desk, REST API, Report |
| — | หน้า List, Form, Report Builder, Search, Import/Export, Version history |
| — | REST API: `/api/resource/Machine`, `/api/v2/document/Machine` |

นี่คือเหตุผลที่หลักสูตรนี้ย้ำหลัก **Framework First**: ก่อนเขียนโค้ด ให้ถามว่า Frappe มีสิ่งนี้แล้วหรือยัง

### 2.2 คำศัพท์หลัก 6 คำ

```mermaid
flowchart TB
    subgraph Bench["Bench (frappe-bench/)"]
        direction TB
        subgraph Apps["apps/ (โค้ด)"]
            F[frappe<br/>Framework]
            FT[factory_training<br/>แอปของเรา]
        end
        subgraph Sites["sites/ (ข้อมูล)"]
            S1[factory-training.localhost<br/>DB: ข้อมูลฝึก]
            S2[ft-test.localhost<br/>DB: ใช้รัน test]
        end
    end
    FT --> M[Module: Maintenance Management]
    M --> DT1[DocType: Machine]
    M --> DT2[DocType: Maintenance Request]
    DT1 --> D1[Document: CNC-001]
    DT1 --> D2[Document: PRS-001]
    S1 -. ติดตั้ง .-> F
    S1 -. ติดตั้ง .-> FT
    S2 -. ติดตั้ง .-> F
    S2 -. ติดตั้ง .-> FT
```

| คำ | คืออะไร | ตัวอย่างในหลักสูตร |
|---|---|---|
| **Bench** | โฟลเดอร์ทำงาน + เครื่องมือ CLI ชื่อ `bench` ที่รวม apps, sites, Python virtualenv (`env/`), config และ logs | `/workspace/frappe-bench` (ใน container ของ Frappe Manager) |
| **App** | Python package ที่เพิ่มความสามารถให้ระบบ Framework เองก็เป็น app ชื่อ `frappe` | `apps/frappe`, `apps/factory_training` |
| **Site** | "ระบบหนึ่งตัว" ที่มี **ฐานข้อมูลของตัวเอง** และ `site_config.json` ของตัวเอง หลาย site ใช้ app ชุดเดียวกันได้ | `factory-training.localhost`, `ft-test.localhost` |
| **Module** | หมวดหมู่ภายใน app (โฟลเดอร์ + record ใน `Module Def`) | `Maintenance Management` → โฟลเดอร์ `factory_training/maintenance_management/` |
| **DocType** | "ชนิดของข้อมูล" = schema + UI + permissions + controller | `Machine`, `Spare Part`, `Maintenance Request` |
| **Document** | ข้อมูลหนึ่งรายการของ DocType (หนึ่งแถวในตาราง) | Machine `CNC-001`, Maintenance Request `MR-2026-00001` |

> **ข้อสังเกตสำคัญ:** โค้ดอยู่ใน `apps/` ส่วนข้อมูลอยู่ใน `sites/` (และในฐานข้อมูลของแต่ละ site)
> หนึ่ง bench จึงรันได้หลาย site และแต่ละ site เลือกได้ว่าจะติดตั้ง app ใดบ้าง
> (`bench --site <site> install-app <app>`)

### 2.3 สถาปัตยกรรมขณะระบบทำงาน

```mermaid
flowchart LR
    B[Browser<br/>Desk /app, Vue /maintenance] -->|HTTP| N[nginx]
    C[curl / Postman<br/>REST API] -->|HTTP| N
    N --> W[Web server<br/>gunicorn + Frappe Python]
    W --> DB[(MariaDB<br/>1 database ต่อ 1 site)]
    W --> RC[(Redis cache)]
    W -->|frappe.enqueue| RQ[(Redis queue)]
    RQ --> WK[Background workers<br/>short / default / long]
    SC[Scheduler<br/>scheduler_events] --> RQ
    WK --> DB
    W --> SO[Socket.IO<br/>realtime]
```

| ส่วนประกอบ | หน้าที่ | ใน Frappe Manager คือ container |
|---|---|---|
| nginx | รับ HTTP request, เสิร์ฟไฟล์ static | `fm__factory-training_localhost__nginx` |
| Web server (gunicorn) | รันโค้ด Python ของ Frappe + apps ทุก request | `..._frappe` |
| MariaDB | เก็บข้อมูล (1 database ต่อ site) | `fm_global-db` (ใช้ร่วมกันทุก bench) |
| Redis cache | cache เช่น metadata ของ DocType, roles ของ user | `..._redis-cache` |
| Redis queue + workers | งานเบื้องหลัง (ส่ง notification, งานยาว ๆ) | `..._redis-queue`, `..._short-worker`, `..._long-worker` |
| Scheduler | สั่งงานตามเวลา เช่น daily reminders | `..._schedule` |
| Socket.IO | ส่งการเปลี่ยนแปลงแบบ realtime ไปที่ browser | `..._socketio` |

จุดที่มือใหม่มักพลาด: **web server และ worker เป็นคนละ process** ถ้าคุณแก้โค้ดหรือติดตั้ง app ใหม่
แล้ว worker ยังไม่ถูก restart worker จะยังใช้โค้ดเก่า ระหว่างสร้างหลักสูตรนี้เราเจอจริง:
งานส่ง notification fail ด้วย `ModuleNotFoundError: No module named 'factory_training'`
เพราะ worker ถูกเปิดก่อนติดตั้ง app (แก้โดย restart worker — ดูหัวข้อ Common Mistakes)

### 2.4 Desk, REST API และ Website

แอปเดียวกันถูกใช้งานได้ 3 ทาง ทุกทางผ่าน **กฎชุดเดียวกัน** ฝั่ง server:

| ช่องทาง | URL | ใครใช้ |
|---|---|---|
| Desk (UI สำเร็จรูปของ Frappe) | `http://factory-training.localhost/app` | พนักงานภายในองค์กร |
| REST API | `/api/resource/...`, `/api/v2/document/...`, `/api/method/...` | ระบบอื่น, mobile app, frontend ที่เขียนเอง |
| Website / หน้าที่เขียนเอง | `/maintenance` (Vue frontend ของหลักสูตร) | ผู้ใช้ที่ต้องการ UI เฉพาะทาง |

เพราะทุกช่องทางวิ่งเข้า Python ชุดเดียวกัน กฎธุรกิจจึงต้องอยู่ **ฝั่ง server** (DocType JSON, controller,
service) — ไม่ใช่ใน JavaScript ของหน้าจอ ซึ่งผู้ใช้หลีกเลี่ยงได้ด้วยการเรียก API ตรง

### 2.5 ทำไมต้องสร้างแอปของตัวเอง ไม่แก้โค้ด Frappe

- `bench update` จะดึงโค้ด Frappe เวอร์ชันใหม่มาทับ การแก้ใน `apps/frappe` จะ **หายไป** หรือ conflict
- การแก้ core กระทบทุก site และทุก app บน bench นั้น
- Frappe เปิด "จุดต่อ" ไว้ให้แล้ว: `hooks.py` (doc_events, scheduler_events, permission hooks, fixtures),
  controller ของ DocType ของเราเอง, Custom Field/Property Setter ฯลฯ

ดูตัวอย่างจริงใน [`factory_training/hooks.py`](../../factory_training/hooks.py) — แอปของเรา "ต่อ" เข้ากับ
DocType `User` ของ core ผ่าน `doc_events` โดยไม่แตะไฟล์ของ Frappe เลย

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

```text
training-frappe/                      ← repo นี้ = root ของ app
├── pyproject.toml                    ← ข้อมูล Python package (ชื่อ, dependency, ruff config)
├── factory_training/                 ← Python package ของ app
│   ├── __init__.py                   ← __version__
│   ├── hooks.py                      ← จุดเชื่อมต่อกับ Framework
│   ├── modules.txt                   ← รายชื่อ module: "Maintenance Management"
│   ├── api/                          ← custom HTTP API (Lesson 05)
│   ├── fixtures/                     ← Workflow ที่ app เป็นเจ้าของ (Lesson 08)
│   ├── setup/                        ← after_install, sample data
│   ├── www/maintenance.py            ← หน้าเว็บที่ host Vue frontend (Lesson 09)
│   └── maintenance_management/       ← module
│       ├── doctype/                  ← DocType แต่ละตัว: .json + .py + .js + test
│       ├── services/                 ← business logic (Lesson 07)
│       ├── queries/                  ← query สำหรับ report/dashboard (Lesson 11)
│       ├── jobs/, events/            ← background jobs, doc_events (Lesson 10)
│       ├── report/                   ← รายงาน 5 ตัว (Lesson 11)
│       └── tests/                    ← integration tests (Lesson 11)
├── frontend/                         ← Vue 3 + frappe-ui (Lesson 09, optional)
├── docs/                             ← เอกสารหลักสูตร
└── instructor/                       ← เฉลย (สำหรับผู้สอน)
```

ไฟล์ที่ควรเปิดอ่านในบทนี้:

- [`factory_training/hooks.py`](../../factory_training/hooks.py)
- [`factory_training/modules.txt`](../../factory_training/modules.txt)
- [`factory_training/maintenance_management/doctype/machine/machine.json`](../../factory_training/maintenance_management/doctype/machine/machine.json) (ดูคร่าว ๆ — ลงรายละเอียดใน Lesson 02)
- [`factory_training/setup/sample_data.py`](../../factory_training/setup/sample_data.py) — ข้อมูลตัวอย่าง (สมมติทั้งหมด) และ training users

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

> คำสั่งด้านล่างสมมติว่าใช้ **Frappe Manager** ตาม GETTING_STARTED ถ้าคุณติดตั้ง bench แบบปกติ
> (ไม่ใช้ Docker) ให้ข้ามคำสั่ง `fm ...` และรันคำสั่ง `bench ...` ในโฟลเดอร์ `frappe-bench` ได้เลย

### ขั้นที่ 1 — เปิดระบบและเข้า shell ของ bench

```bash
fm list                                   # ดูว่า bench ไหน Active/Inactive
fm start factory-training.localhost       # เปิด container ทั้งหมดของ bench นี้
fm shell factory-training.localhost       # เข้า shell ใน container ที่ /workspace/frappe-bench
```

ภายใน shell:

```bash
ls                     # apps  config  env  logs  sites ...
ls apps                # frappe  factory_training
cat sites/apps.txt     # รายชื่อ app ที่ "อยู่ใน bench"
bench --site factory-training.localhost list-apps   # app ที่ "ติดตั้งบน site นี้"
```

ผลลัพธ์ของ `list-apps` จะคล้ายนี้:

```text
frappe           16.61.0 version-16
factory_training 0.0.1   UNVERSIONED
```

> `UNVERSIONED` หมายถึงโฟลเดอร์ app ใน bench ไม่ใช่ git repository (ใน environment ของหลักสูตร
> โค้ดถูก sync มาจาก repo) ไม่มีผลกับการทำงาน

### ขั้นที่ 2 — สำรวจ site

```bash
ls sites/factory-training.localhost        # site_config.json, private/, public/, logs/ ...
cat sites/factory-training.localhost/site_config.json   # ชื่อ database, developer_mode ฯลฯ (อย่า commit ไฟล์นี้!)
cat sites/common_site_config.json          # ค่าที่ทุก site ใน bench ใช้ร่วมกัน เช่น redis, db_host
ls logs                                    # frappe.log, factory_training.log, database.log ...
```

`factory_training.log` คือ log ที่แอปของเราเขียนผ่าน `frappe.logger("factory_training")`
(ดูใน `factory_training/maintenance_management/services/maintenance_service.py`)

### ขั้นที่ 3 — เข้า Desk และสำรวจในบทบาทต่าง ๆ

1. เปิด `http://factory-training.localhost` แล้ว login เป็น `Administrator` / `admin`
2. ไปที่ `/app/machine` → เห็นเครื่องจักร 8 เครื่อง (CNC-001, PRS-001, ...) ลองเปิด `CNC-001`
3. ไปที่ `/app/maintenance-request` และ `/app/maintenance-work-order` สังเกตคอลัมน์ Status
4. Logout แล้ว login ใหม่ด้วย training users (รหัสผ่าน `Train#Factory2026`) ทีละคน และจดว่าเห็นอะไรต่างกัน:

| User | Role | ลองดู |
|---|---|---|
| `ft.operator1@example.com` | Maintenance User | เห็น Maintenance Request เฉพาะของตัวเอง, สร้าง request ใหม่ได้, ไม่มีเมนู Work Order |
| `ft.operator2@example.com` | Maintenance User + User Permission "Plant B - Press Shop" | เห็นเครื่องจักรเฉพาะใน Plant B |
| `ft.tech1@example.com` | Maintenance Technician | เห็นเฉพาะ Work Order ที่ถูก assign ให้ตัวเอง |
| `ft.manager@example.com` | Maintenance Manager | เห็นทุกอย่าง, อนุมัติ request, สร้าง work order |
| `ft.auditor@example.com` | Maintenance Auditor | อ่านได้ทุกอย่าง แต่ปุ่ม Save/New ไม่มี |

ทั้งหมดนี้ **ไม่มีโค้ดหน้าจอ** แม้แต่บรรทัดเดียว — มาจาก permissions ใน DocType JSON, hooks และ
User Permission (รายละเอียดใน Lesson 06)

### ขั้นที่ 4 — ใช้ `bench console`

`bench console` คือ Python shell (IPython) ที่เชื่อมกับ site แล้ว เหมาะกับการทดลองและตรวจข้อมูล

```bash
bench --site factory-training.localhost console
```

```python
In [1]: frappe.get_installed_apps()
Out[1]: ['frappe', 'factory_training']

In [2]: frappe.db.count("Machine")
Out[2]: 8

In [3]: frappe.get_all("Machine", fields=["name", "status"], filters={"status": "Active"}, order_by="name asc", limit=3)
Out[3]: [{'name': 'CMP-002', 'status': 'Active'}, {'name': 'CNC-001', 'status': 'Active'}, {'name': 'CNC-002', 'status': 'Active'}]

In [4]: frappe.get_roles("ft.manager@example.com")
Out[4]: ['Maintenance Manager', 'All', 'Guest', 'Desk User']

In [5]: frappe.session.user
Out[5]: 'Administrator'
```

> ตัวเลขอาจต่างจากนี้เล็กน้อยถ้าคุณหรือเพื่อนร่วมทีมเพิ่มข้อมูลไปแล้ว
> console **ไม่ commit อัตโนมัติ** ถ้าคุณแก้ข้อมูลใน console แล้วอยากเก็บไว้ ต้องสั่ง `frappe.db.commit()`
> ถ้าไม่อยากเก็บ สั่ง `frappe.db.rollback()` (บทนี้เราแค่ "อ่าน" จึงไม่ต้องทำอะไร)

ออกจาก console ด้วย `exit`

### ขั้นที่ 5 — อ่าน `hooks.py` และ `modules.txt`

เปิด [`factory_training/hooks.py`](../../factory_training/hooks.py) แล้วหาคำตอบ (ยังไม่ต้องเข้าใจทุกบรรทัด):

- `after_install` ชี้ไปที่ฟังก์ชันอะไร? (`factory_training.setup.install.after_install`)
- `scheduler_events["daily"]` สั่งรันอะไรทุกวัน?
- `doc_events` ผูกกับ DocType ของ app ไหน?

แล้วเปิด `factory_training/modules.txt` — มีบรรทัดเดียวคือ `Maintenance Management`
ชื่อนี้ถูกแปลงเป็นชื่อโฟลเดอร์ `maintenance_management` (lowercase + underscore) — Frappe ใช้กฎ "scrub" นี้ทุกที่

---

## 5. แบบฝึกหัด (Practical Exercises)

### Drill 1.1 — จับคู่ "โค้ด" กับ "ข้อมูล"
ตอบโดยการดูไฟล์ ไม่ต้องเดา:
1. ตาราง `tabMachine` อยู่ใน database ของ site ไหน? (ดู `db_name` ใน `site_config.json`)
2. ถ้าติดตั้ง `factory_training` บน `ft-test.localhost` ด้วย ข้อมูล Machine ของสอง site ใช้ร่วมกันไหม?

**ผลลัพธ์ที่คาดหวัง:** อธิบายได้ว่าแต่ละ site มี database แยกกัน โค้ดใช้ร่วมกัน ข้อมูลไม่ใช้ร่วมกัน
ลองพิสูจน์: `bench --site ft-test.localhost console` → `frappe.db.count("Machine")` จะได้จำนวนต่างจาก site ฝึก
(site test ไม่มี sample data)

### Drill 1.2 — ระบบเดียว หลายมุมมอง
login เป็น `ft.tech1@example.com` แล้วเปิด `/app/maintenance-work-order` นับจำนวนแถว
จากนั้นใน console (ซึ่งเป็น Administrator) รัน `frappe.db.count("Maintenance Work Order")`

**ผลลัพธ์ที่คาดหวัง:** technician เห็นน้อยกว่าจำนวนทั้งหมด (ข้อมูลตัวอย่าง: tech1 เห็น 3 จาก 6 รายการ)
จดไว้ — Lesson 06 จะอธิบายว่ากฎนี้อยู่ที่ไหน

### Drill 1.3 — หา log
ใน Desk login เป็น `ft.operator1@example.com` แล้วลองสร้าง Maintenance Request ที่ Problem Description สั้นกว่า 10 ตัวอักษร
จะเห็น error ข้อความว่าอะไร? แล้วไปหาข้อความต้นฉบับใน repo ด้วย `grep -rn "at least {0} characters" factory_training/`

**ผลลัพธ์ที่คาดหวัง:** เจอใน `maintenance_request.py` เมธอด `validate_problem_description` — เห็นว่ากฎนี้อยู่ฝั่ง server

### แบบฝึกหัดหลัก
- [EX01 — Environment setup & exploration](practice/ex01-environment-setup.md)

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

เมื่อจบบทนี้คุณควรมี:

- bench ที่รันอยู่, login ได้ทั้ง Administrator และ training users ทั้ง 6 คน
- `bench --site factory-training.localhost list-apps` แสดง `frappe` และ `factory_training`
- บันทึกสั้น ๆ (ใน PR ของ EX01 หรือใน notebook ของคุณ) ที่สรุปว่าแต่ละ Role เห็นและทำอะไรได้บ้าง
- แผนภาพสถาปัตยกรรมที่คุณวาดเองด้วยภาษาของคุณ (กระดาษหรือ Mermaid ก็ได้)

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| `bench: command not found` หรือ `Not in bench directory` | รันคำสั่งนอกโฟลเดอร์ bench / นอก container | `fm shell <bench>` หรือ `cd frappe-bench` ก่อน |
| คำสั่งทำกับ site ผิดตัว | ลืม `--site` (bench จะใช้ `default_site`) | ใส่ `--site <ชื่อ site>` ทุกครั้ง โดยเฉพาะเมื่อมีหลาย site |
| แก้ไฟล์ใน `apps/frappe/...` แล้ว "ใช้ได้" | แก้ core — จะหายเมื่อ `bench update` | ย้ายการแก้ไปไว้ใน app ของเราผ่าน hooks / controller |
| งานเบื้องหลัง fail ด้วย `ModuleNotFoundError` หลังติดตั้ง app | worker เปิดอยู่ก่อนติดตั้ง ยังโหลดโค้ดชุดเก่า | `bench restart` (bench ปกติ) หรือ `docker restart fm__factory-training_localhost__short-worker fm__factory-training_localhost__long-worker fm__factory-training_localhost__schedule` (Frappe Manager) |
| `fm shell <bench> -c "bench xxx --help"` crash ด้วย `KeyError: 'services'` | quirk ของ Frappe Manager เมื่อมีคำว่า `--help` ในคำสั่ง | ส่งคำสั่งผ่าน stdin: `echo 'bench new-app --help' \| fm shell <bench>` หรือใช้ `docker exec -it fm__<bench>__frappe bash` |
| commit `site_config.json` ขึ้น git | ไม่รู้ว่าไฟล์นี้มีรหัสผ่าน database | ไฟล์ใน `sites/` ไม่ใช่ส่วนของ app — อย่าเก็บใน repo ของ app |
| คิดว่า console บันทึกข้อมูลแล้ว | console ไม่ commit อัตโนมัติ | `frappe.db.commit()` เมื่อตั้งใจเก็บ |

---

## 8. คำถามทบทวน (Knowledge Check)

> คำตอบอยู่ที่ `instructor/answer_key/lesson_01.md` (สำหรับผู้สอน) — ตอบเองก่อน

1. Bench กับ Site ต่างกันอย่างไร? ถ้าบริษัทมีลูกค้า 3 ราย ที่ใช้แอปเดียวกันแต่ข้อมูลต้องแยกกัน คุณจะใช้ 1 bench หลาย site หรือ หลาย bench? เพราะอะไร?
2. ทำไม Frappe จึงเรียกตัวเองว่า "metadata-driven"? ยกตัวอย่าง 3 สิ่งที่ Frappe สร้างให้จากการประกาศ DocType
3. ชื่อ module `Maintenance Management` กลายเป็นชื่อโฟลเดอร์อะไรในโค้ด? กฎการแปลงชื่อนี้เรียกว่าอะไร?
4. ถ้าแก้โค้ดใน `factory_training/maintenance_management/jobs/notifications.py` แล้ว web request เห็นโค้ดใหม่ แต่ notification ยังทำงานแบบเดิม สาเหตุน่าจะมาจากอะไร?
5. ทำไมกฎ "Problem Description ต้องยาวอย่างน้อย 10 ตัวอักษร" จึงต้องอยู่ฝั่ง Python ไม่ใช่ JavaScript ใน Form?
6. `sites/apps.txt` กับ `bench --site X list-apps` ตอบคำถามต่างกันอย่างไร?
7. ทำไม `ft.tech1@example.com` จึงเห็น Work Order น้อยกว่า Administrator ทั้งที่ไม่มีโค้ดหน้าจอพิเศษเลย? (ตอบในระดับแนวคิด)
8. ยกตัวอย่าง 2 วิธีที่แอปของเรา "ขยาย" Framework โดยไม่แก้ไฟล์ของ Frappe (ดูจาก `hooks.py`)

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] เปิด bench, login Desk, และใช้ `bench console` ได้เอง
- [ ] อธิบาย Bench / Site / App / Module / DocType / Document ด้วยคำพูดตัวเองได้ถูกต้อง
- [ ] วาดแผนภาพสถาปัตยกรรม และบอกหน้าที่ของ worker / scheduler / redis ได้
- [ ] ทำ Drill 1.1–1.3 ได้ผลตามที่คาดหวัง
- [ ] ส่ง EX01 ผ่าน (ดูเกณฑ์ในไฟล์โจทย์)
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 6 จาก 8 ข้อ
