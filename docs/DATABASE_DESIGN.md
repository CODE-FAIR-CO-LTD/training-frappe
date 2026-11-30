# การออกแบบฐานข้อมูล (Database Design)

ใน Frappe เรา **ไม่เขียน `CREATE TABLE` เอง** — ตารางถูกสร้าง/แก้จากไฟล์ DocType JSON ตอน `bench migrate`/`install-app` เอกสารนี้อธิบายว่า DocType ทั้ง 8 ตัวของ app ถูกเก็บใน MariaDB อย่างไร และเหตุผลของการออกแบบแต่ละจุด

> ต้องการต่อฐานข้อมูลโดยตรงหรือดูว่า column/ชนิดข้อมูลจริงใน MariaDB เป็นอย่างไร → [DATABASE_ACCESS.md](DATABASE_ACCESS.md)

ข้อมูลทุก field ด้านล่างคัดมาจากไฟล์ JSON จริงใน [`factory_training/maintenance_management/doctype/`](../factory_training/maintenance_management/doctype/)

---

## 1. ER Diagram

```mermaid
erDiagram
    MACHINE_CATEGORY ||--o{ MACHINE : "machine_category"
    FACTORY_LOCATION ||--o{ MACHINE : "location"
    MACHINE ||--o{ MAINTENANCE_REQUEST : "machine"
    MACHINE ||--o{ MAINTENANCE_WORK_ORDER : "machine"
    MAINTENANCE_REQUEST ||--o| MAINTENANCE_WORK_ORDER : "maintenance_request (0..1 active)"
    MAINTENANCE_WORK_ORDER ||--o{ MAINTENANCE_WORK_ORDER_PART : "parts (child table)"
    SPARE_PART ||--o{ MAINTENANCE_WORK_ORDER_PART : "spare_part"
    USER ||--o{ MAINTENANCE_REQUEST : "requested_by / reviewed_by"
    USER ||--o{ MAINTENANCE_WORK_ORDER : "assigned_technician"
    MAINTENANCE_REQUEST ||--o{ MAINTENANCE_REQUEST : "amended_from"
    MAINTENANCE_WORK_ORDER ||--o{ MAINTENANCE_WORK_ORDER : "amended_from"

    MACHINE_CATEGORY {
        varchar name PK "= category_name"
        int maintenance_interval_days
    }
    FACTORY_LOCATION {
        varchar name PK "= location_name"
        varchar building
    }
    MACHINE {
        varchar name PK "= machine_code"
        varchar machine_name
        varchar machine_category FK
        varchar location FK
        varchar status
        date installation_date
        date last_maintenance_date
        date next_maintenance_date
    }
    SPARE_PART {
        varchar name PK "= part_code"
        varchar part_name
        varchar unit_of_measure
        decimal standard_cost
        int is_active
    }
    MAINTENANCE_REQUEST {
        varchar name PK "MR-2026-00001"
        varchar machine FK
        varchar priority
        varchar status
        int docstatus
        varchar requested_by FK
        varchar reviewed_by FK
    }
    MAINTENANCE_WORK_ORDER {
        varchar name PK "MWO-2026-00001"
        varchar maintenance_request FK
        varchar machine FK
        varchar assigned_technician FK
        varchar status
        int docstatus
        decimal total_cost
    }
    MAINTENANCE_WORK_ORDER_PART {
        varchar name PK
        varchar parent FK "Work Order"
        varchar spare_part FK
        decimal quantity
        decimal unit_cost
        decimal amount
    }
    USER {
        varchar name PK "email"
    }
    MAINTENANCE_SETTINGS {
        single tabSingles "1 record"
    }
```

`Maintenance Settings` เป็น Single DocType จึงไม่มีตารางของตัวเองและไม่มี relation (หัวข้อ 4)

---

## 2. หลักการที่ใช้กับทุกตาราง

### ชื่อตาราง
Frappe ตั้งชื่อตารางเป็น **`tab` + ชื่อ DocType** (มีช่องว่างได้) เช่น `tabMachine`, `` `tabMaintenance Work Order` `` ใน SQL ต้องครอบด้วย backtick

### Standard columns (มีทุกตาราง)
`name` (primary key), `owner`, `creation`, `modified`, `modified_by`, `docstatus`, `idx` และใน child table เพิ่ม `parent`, `parenttype`, `parentfield`
ไม่ต้องประกาศใน JSON — Frappe เพิ่มให้เอง

### Link field = foreign key แบบ Frappe
`Link` เก็บ **ค่า `name`** ของเอกสารปลายทางเป็น `varchar` Frappe ตรวจว่ามีอยู่จริงตอน save (`_validate_links`) และกันการลบเอกสารที่ยังถูกอ้างถึง — แต่ **ไม่ได้สร้าง FOREIGN KEY constraint ใน MariaDB** ความถูกต้องจึงถูกรักษาโดย ORM ดังนั้นห้ามเขียนข้อมูลด้วย raw SQL ข้าม ORM

### ทำไมใช้ `name` ที่มีความหมาย (natural key) กับ master data
`Machine` ใช้ `machine_code` เป็น `name` (`autoname: field:machine_code`) ข้อดี: Link field แสดง `CNC-001` ที่คนอ่านเข้าใจ, URL สวย (`/app/machine/CNC-001`), import ง่าย ข้อแลก: เปลี่ยนรหัสภายหลังต้อง rename (ซึ่ง Frappe อัปเดต Link ทั้งหมดให้) — เราจึงปิด `allow_rename` และให้ controller แปลงรหัสเป็นตัวใหญ่ก่อนตั้งชื่อ เพื่อไม่ให้ `cnc-001` กับ `CNC-001` กลายเป็นสองเครื่อง

### เอกสารธุรกรรมใช้เลขรันอัตโนมัติ
Request / Work Order ไม่มี natural key จึงใช้ naming series / expression ที่มีปีอยู่ในเลข (`MR-2026-00001`, `MWO-2026-00001`) อ่านง่ายและเรียงตามเวลา

---

## 3. รายละเอียดแต่ละ DocType

สัญลักษณ์ในตาราง: **R** = `reqd`, **U** = `unique`, **RO** = `read_only`, **P1** = `permlevel 1`, **NN** = `non_negative`, **NC** = `no_copy`, **AoS** = `allow_on_submit`, **SI** = `search_index`, **SOO** = `set_only_once`

### 3.1 Machine Category — ประเภทเครื่องจักร

| | |
|---|---|
| ตาราง | `tabMachine Category` |
| Naming | `field:category_name` (By fieldname) |
| ใช้ทำอะไร | จัดกลุ่มเครื่อง และกำหนด **รอบการซ่อมบำรุง** ที่ใช้คำนวณ `next_maintenance_date` |

| Field | Type | Options / Default | Flags |
|---|---|---|---|
| `category_name` | Data | | R, U |
| `maintenance_interval_days` | Int | default `90` | NN |
| `description` | Small Text | | |

ทำไมรอบซ่อมอยู่ที่ประเภท ไม่ใช่ที่เครื่อง: เครื่องประเภทเดียวกันมักมีรอบเท่ากัน แก้ที่เดียวมีผลทุกเครื่อง (ถ้าต้องการรอบเฉพาะเครื่อง ค่อยเพิ่ม field override ภายหลัง)

### 3.2 Factory Location — สถานที่ในโรงงาน

| | |
|---|---|
| ตาราง | `tabFactory Location` |
| Naming | `field:location_name` |
| ใช้ทำอะไร | ระบุตำแหน่งเครื่อง และเป็นเป้าของ **User Permission** (ft.operator2 เห็นเฉพาะ "Plant B - Press Shop") |

| Field | Type | Options / Default | Flags |
|---|---|---|---|
| `location_name` | Data | | R, U |
| `building` | Data | | |
| `description` | Small Text | | |

ทำไมเป็น DocType แทน Select: สถานที่เพิ่ม/เปลี่ยนตามโรงงาน (ข้อมูล ไม่ใช่โค้ด) และ User Permission ทำงานกับ Link field เท่านั้น

### 3.3 Machine — ทะเบียนเครื่องจักร

| | |
|---|---|
| ตาราง | `tabMachine` |
| Naming | `field:machine_code` · `title_field: machine_name` · `show_title_field_in_link: 1` |
| Search fields | `machine_name, machine_category, location` |

| Field | Type | Options / Default | Flags |
|---|---|---|---|
| `machine_code` | Data | รูปแบบ `^[A-Z0-9][A-Z0-9-]{1,29}$` (ตรวจใน controller) | R, U, bold |
| `machine_name` | Data | | R |
| `machine_category` | Link | Machine Category | |
| `location` | Link | Factory Location | |
| `status` | Select | Active / Under Maintenance / Inactive / Retired · default `Active` | R |
| `manufacturer` | Data | | |
| `model` | Data | | |
| `serial_number` | Data | | |
| `installation_date` | Date | ห้ามเป็นอนาคต | |
| `last_maintenance_date` | Date | อัปเดตอัตโนมัติเมื่อ Work Order เสร็จ | |
| `next_maintenance_date` | Date | ต้อง > last และ ≥ installation | |
| `description` | Text | | |

`status` "Under Maintenance" / กลับเป็น "Active" ถูกเปลี่ยนโดย Work Order (`mark_under_maintenance()`, `record_completed_maintenance()`) — ผู้ใช้ไม่ต้องจำไปแก้เอง

### 3.4 Spare Part — อะไหล่

| | |
|---|---|
| ตาราง | `tabSpare Part` |
| Naming | `field:part_code` · `title_field: part_name` |

| Field | Type | Options / Default | Flags |
|---|---|---|---|
| `part_code` | Data | รูปแบบเดียวกับ machine_code | R, U, bold |
| `part_name` | Data | | R |
| `unit_of_measure` | Select | Pcs / Set / Box / Kg / Litre / Metre · default `Pcs` | R |
| `standard_cost` | Currency | default `0` | NN |
| `is_active` | Check | default `1` | |
| `description` | Small Text | | |

`unit_of_measure` เป็น Select (ไม่ใช่ Link ไปที่ UOM) เพราะ Frappe core ไม่มี DocType UOM (เป็นของ ERPNext) และหน่วยในบทเรียนมีไม่กี่ค่า

### 3.5 Maintenance Request — คำขอซ่อม (Submittable)

| | |
|---|---|
| ตาราง | `tabMaintenance Request` |
| Naming | `naming_series:` → series `MR-.YYYY.-` → `MR-2026-00001` |
| Submittable | ✅ (Approved/Rejected = docstatus 1, Cancelled = 2) |
| Workflow | Maintenance Request Workflow (state field = `status`) |

| Field | Type | Options / Default | Flags |
|---|---|---|---|
| `naming_series` | Select | `MR-.YYYY.-` | R, hidden, SOO |
| `request_number` | Data | = `name` (ตั้งใน `before_save`) | U, RO, NC |
| `machine` | Link | Machine | R |
| `machine_name` | Data | `fetch_from: machine.machine_name` | RO |
| `priority` | Select | Low / Medium / High / Urgent · default `Medium` | R |
| `status` | Select | Draft / Open / Approved / Rejected / Cancelled · default `Draft` | RO, NC |
| `request_date` | Date | default `Today`, ห้ามเป็นอนาคต | R |
| `requested_by` | Link | User (ตั้งโดย server) | RO, NC |
| `problem_description` | Text | อย่างน้อย 10 ตัวอักษร | R |
| `review_comment` | Small Text | บังคับเมื่อ Reject | P1, NC |
| `reviewed_by` | Link | User (ตั้งใน `before_submit`) | RO, NC |
| `reviewed_date` | Datetime | (ตั้งใน `before_submit`) | RO, NC |
| `amended_from` | Link | Maintenance Request | RO, NC, SI |

**ทำไมมีทั้ง `name` และ `request_number` ที่ค่าเท่ากัน?** `name` คือ primary key ทางเทคนิค ส่วน `request_number` คือเลขที่ "คน" ใช้อ้างถึงในรายงานและระบบภายนอก การมี field จริงทำให้ export/report/filter ได้เหมือน field ทั่วไป และถ้าวันหนึ่งรูปแบบเลขภายนอกต้องต่างจาก `name` ก็เปลี่ยนได้โดยไม่กระทบ primary key

**`read_only` ไม่ใช่ความปลอดภัย:** `requested_by`, `reviewed_by` เป็น read-only ใน form แต่ API ส่งค่ามาได้ — controller จึงเขียนทับค่าเสมอ (`set_requested_by()`, `before_submit()`)

### 3.6 Maintenance Work Order — ใบสั่งงานซ่อม (Submittable)

| | |
|---|---|
| ตาราง | `tabMaintenance Work Order` |
| Naming | `format:MWO-{YYYY}-{#####}` (naming rule "Expression (old style)" ตามที่ Frappe export) |
| Submittable | ✅ (Completed = docstatus 1, Cancelled = 2) |
| Workflow | Maintenance Work Order Workflow (state field = `status`) |
| Search fields | `machine, assigned_technician, status` |

| Field | Type | Options / Default | Flags |
|---|---|---|---|
| `work_order_number` | Data | = `name` | U, RO, NC |
| `maintenance_request` | Link | Maintenance Request (ต้อง Approved) | P1, SOO, SI |
| `machine` | Link | Machine · `fetch_from: maintenance_request.machine` (`fetch_if_empty`) | R, P1, SI |
| `machine_name` | Data | `fetch_from: machine.machine_name` | RO |
| `maintenance_type` | Select | Corrective / Preventive / Inspection · default `Corrective` | R, P1 |
| `status` | Select | Draft / Open / In Progress / Completed / Cancelled · default `Draft` | RO, NC |
| `assigned_technician` | Link | User (ต้องมี role Maintenance Technician) | P1, SI |
| `technician_name` | Data | `fetch_from: assigned_technician.full_name` | RO |
| `planned_start_date` | Date | | P1 |
| `planned_end_date` | Date | ≥ planned_start_date | P1 |
| `work_description` | Text | | P1 |
| `actual_start_date` | Datetime | ตั้งอัตโนมัติเมื่อเริ่มงาน, ห้ามเป็นอนาคต | NC |
| `actual_end_date` | Datetime | ตั้งอัตโนมัติเมื่อปิดงาน, ≥ start | NC |
| `findings` | Text | บังคับตอนปิดงาน | NC |
| `solution` | Text | บังคับตอนปิดงาน | NC |
| `parts` | Table | Maintenance Work Order Part | |
| `labor_hours` | Float | > 0 ตอนปิดงาน | NN, NC |
| `labor_rate` | Currency | default จาก Maintenance Settings | NN, P1 |
| `total_labor_cost` | Currency | = labor_hours × labor_rate | RO, NC |
| `total_parts_cost` | Currency | = Σ parts.amount | RO, NC |
| `total_cost` | Currency | = labor + parts | RO, NC, bold |
| `cancellation_reason` | Small Text | บังคับก่อน cancel | P1, AoS, NC |
| `amended_from` | Link | Maintenance Work Order | RO, NC, SI |

**permlevel 1 = field ของฝ่ายวางแผน** (`maintenance_request`, `machine`, `maintenance_type`, `assigned_technician`, planned dates, `work_description`, `labor_rate`, `cancellation_reason`) ช่างมีสิทธิ์ permlevel 1 แค่ *อ่าน* → ถ้าช่างส่งค่าใหม่มา Frappe คืนค่าเดิมให้อัตโนมัติ (`validate_higher_perm_levels`) ส่วน field ที่ช่างกรอก (findings, solution, actual dates, labor_hours, parts) อยู่ permlevel 0

**ทำไม total เป็น field ที่เก็บจริง (ไม่คำนวณตอนอ่าน)?** รายงาน "Maintenance Cost by Machine" ต้อง `SUM()` ใน SQL ได้เร็ว และเมื่อเอกสาร submit แล้วตัวเลขต้อง *คงที่* เป็นหลักฐาน แม้ราคาอะไหล่จะเปลี่ยนภายหลัง

### 3.7 Maintenance Work Order Part — อะไหล่ที่ใช้ (Child Table)

| | |
|---|---|
| ตาราง | `tabMaintenance Work Order Part` |
| Child table | ✅ (`istable: 1`, `editable_grid: 1`) — ไม่มี permission ของตัวเอง ใช้สิทธิ์ของ Work Order |

| Field | Type | Options / Default | Flags |
|---|---|---|---|
| `spare_part` | Link | Spare Part (ต้อง active) | R |
| `part_name` | Data | `fetch_from: spare_part.part_name` | RO |
| `quantity` | Float | default `1`, ต้อง > 0 (controller) | R, NN |
| `unit_of_measure` | Data | `fetch_from: spare_part.unit_of_measure` | RO |
| `unit_cost` | Currency | **ราคา snapshot** จาก `standard_cost` (ตั้งโดย server) | RO |
| `amount` | Currency | = quantity × unit_cost | RO |

**วิธีเก็บ child table:** แต่ละแถวเป็น record ใน `tabMaintenance Work Order Part` พร้อม

| Column | ค่า |
|---|---|
| `parent` | `MWO-2026-00001` (ชื่อเอกสารแม่) |
| `parenttype` | `Maintenance Work Order` |
| `parentfield` | `parts` |
| `idx` | ลำดับแถว 1, 2, 3 … |

แถวลูกถูก insert/update/delete **พร้อมกับ** เอกสารแม่เสมอ (`doc.save()` sync ทั้งตาราง) จึงไม่ควรแก้แถวลูกตรง ๆ และการคำนวณ `amount`/`total_parts_cost` ทำที่เอกสารแม่ทีเดียว ([`maintenance_cost_service.py`](../factory_training/maintenance_management/services/maintenance_cost_service.py))

**ทำไม `unit_cost` เป็น snapshot?** ต้นทุนของงานที่ทำไปแล้วต้องไม่เปลี่ยนเมื่อราคามาตรฐานเดือนหน้าเปลี่ยน `set_unit_costs_from_master()` จึงคัดลอกราคาเฉพาะ **แถวใหม่หรือแถวที่เปลี่ยนอะไหล่** และ **ไม่เชื่อค่าที่ client ส่งมา** (client ส่ง `unit_cost: 0` เพื่อซ่อนต้นทุนไม่ได้) ทั้งหมดใช้ query เดียวดึงราคาอะไหล่ทุกตัว (ไม่มี N+1) — มี test `test_unit_cost_sent_by_the_client_is_ignored` และ `test_recorded_unit_cost_does_not_change_when_the_master_price_changes`

### 3.8 Maintenance Settings — การตั้งค่า (Single)

| | |
|---|---|
| ตาราง | ไม่มีตารางของตัวเอง — เก็บใน **`tabSingles`** |
| Single | ✅ (`issingle: 1`) |

| Field | Type | Default | Flags |
|---|---|---|---|
| `enable_maintenance_reminders` | Check | `1` | |
| `reminder_days_before` | Int | `7` | NN |
| `default_labor_rate` | Currency | `350` | NN |

`tabSingles` เก็บแบบ key-value: หนึ่งแถวต่อหนึ่ง field

| doctype | field | value |
|---|---|---|
| Maintenance Settings | reminder_days_before | 7 |
| Maintenance Settings | default_labor_rate | 350 |

อ่านค่าด้วย `frappe.db.get_single_value("Maintenance Settings", "reminder_days_before")` หรือ `frappe.get_cached_doc("Maintenance Settings")` — ใช้แทนการ hard-code ตัวเลขในโค้ด

---

## 4. Index และเหตุผล

| Index | ที่มา | ทำไม |
|---|---|---|
| Primary key `name` | ทุกตาราง | ค้นหาเอกสารทีละใบ |
| Unique `machine_code`, `part_code`, `category_name`, `location_name`, `request_number`, `work_order_number` | `unique: 1` | กันข้อมูลซ้ำที่ระดับ database (แม้สอง request เข้ามาพร้อมกัน) |
| `tabMaintenance Work Order.machine` | `search_index: 1` | ประวัติเครื่อง, ค่าใช้จ่ายต่อเครื่อง, ตรวจงานค้างก่อน Retire เครื่อง |
| `tabMaintenance Work Order.maintenance_request` | `search_index: 1` | ตรวจ Work Order ซ้ำต่อ request (`validate_duplicate_work_order`) |
| `tabMaintenance Work Order.assigned_technician` | `search_index: 1` | `permission_query_conditions` ของช่างกรองด้วย field นี้ **ทุก** list query |
| `amended_from` | `search_index: 1` | หาเอกสารฉบับแก้ไข |
| `parent` ของ child table | Frappe สร้างให้อัตโนมัติ | โหลดแถวลูกของเอกสารแม่ |

หลักคิด: ใส่ index ให้ field ที่อยู่ใน `WHERE`/`JOIN` บ่อย ๆ — โดยเฉพาะ field ที่ permission hook ใช้ เพราะทุก query ของผู้ใช้กลุ่มนั้นจะวิ่งผ่าน ไม่ใส่ index ทุก field เพราะทำให้การเขียนช้าลง

---

## 5. `docstatus`, การ Cancel และ Amend

```mermaid
flowchart LR
    A["MWO-2026-00001<br/>docstatus 1 (Completed)"] -->|cancel + cancellation_reason| B["MWO-2026-00001<br/>docstatus 2 (Cancelled)"]
    B -->|Amend| C["MWO-2026-00001-1<br/>docstatus 0 (Draft)<br/>amended_from = MWO-2026-00001"]
```

- เอกสาร submit แล้ว **ลบไม่ได้และแก้ไม่ได้** (ยกเว้น field `allow_on_submit` เช่น `cancellation_reason`) — เพื่อเป็นหลักฐานที่ตรวจสอบได้
- การแก้ไขทำโดย Cancel (docstatus 2, ข้อมูลยังอยู่) แล้ว Amend เป็นเอกสารใหม่ที่ `amended_from` ชี้กลับ
- ตอน Amend, field ที่ `no_copy` (status, findings, actual dates, ยอดรวม …) จะไม่ถูกคัดลอก และ `before_insert()` บังคับ `status = Draft` เสมอ
- เมื่อ Work Order ที่เสร็จแล้วถูก cancel → `on_cancel()` คำนวณ `last_maintenance_date` ของเครื่องใหม่จาก Work Order ที่ยัง submit อยู่ (งานที่ยกเลิกต้องไม่นับเป็น "การซ่อมครั้งล่าสุด")

---

## 6. สิ่งที่ *ไม่ได้* ออกแบบไว้ (ตั้งใจ)

| ไม่มี | เหตุผล |
|---|---|
| **Stock accounting** (ยอดคงเหลืออะไหล่, ตัดสต็อก, คลัง, valuation) | อยู่นอกขอบเขตบทเรียน การบันทึกอะไหล่ใน Work Order มีไว้ *คิดต้นทุนการซ่อม* เท่านั้น ระบบสต็อกจริงซับซ้อนมาก (ERPNext มี Stock Ledger ทั้งโมดูล) ถ้าต้องการ ให้ต่อกับ ERPNext ภายหลัง |
| **ประวัติราคาอะไหล่** | `unit_cost` snapshot ในแต่ละแถวเพียงพอสำหรับต้นทุนย้อนหลัง |
| **ตาราง Technician แยก** | ใช้ User + role "Maintenance Technician" ของ Frappe ได้สิทธิ์, login, notification มาฟรี |
| **Foreign key constraint ใน DB** | Frappe รักษา link integrity ใน ORM และรองรับ rename/merge ซึ่ง constraint ระดับ DB จะขัดขวาง |
| **Soft delete field ของเราเอง** | ใช้ `docstatus = 2` (Cancelled) สำหรับเอกสารธุรกรรม และ `is_active` / `status` สำหรับ master |

---

## 7. ดู schema จริงใน database

```bash
bench --site factory-training.localhost mariadb        # เปิด MariaDB console ของ site
```

```sql
DESCRIBE `tabMaintenance Work Order`;
SHOW INDEX FROM `tabMaintenance Work Order`;
SELECT name, parent, parentfield, idx, spare_part, quantity, unit_cost, amount
FROM `tabMaintenance Work Order Part` ORDER BY parent, idx;
SELECT * FROM tabSingles WHERE doctype = 'Maintenance Settings';
```

บน Frappe Manager เปิด Adminer ได้ที่ http://factory-training.localhost/adminer (ข้อมูล login ดูจาก `fm info factory-training.localhost`)

> ดูได้ แต่ **อย่าแก้ข้อมูลด้วย SQL ตรง ๆ** — ข้าม validation, permission, version history และ link integrity ของ ORM
