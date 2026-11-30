# Lesson 02: Creating Your First DocType

> ระยะเวลาโดยประมาณ: 6–8 ชั่วโมง · ต้องผ่านก่อน: [Lesson 01](lesson_01.md)
> อ่านประกอบ: [DATABASE_DESIGN.md](../DATABASE_DESIGN.md)

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ คุณจะสามารถ:

1. อธิบายได้ว่า DocType หนึ่งตัวประกอบด้วยอะไร และ Frappe เก็บนิยามของมันไว้ที่ไหน (JSON ในโค้ด + record `DocType` ในฐานข้อมูล)
2. เลือก **field type** ให้เหมาะกับข้อมูล (Data, Select, Link, Date, Datetime, Int, Float, Currency, Check, Text, Table ฯลฯ)
3. ตั้งค่า **naming** ได้ 4 แบบ: by fieldname, naming series, expression (format), และ hash (child table)
4. ใช้ **Link field**, **Select field**, **Child Table** และ **Single DocType** ได้ถูกที่
5. ดู schema จริงในฐานข้อมูลและอธิบายได้ว่าแต่ละ field กลายเป็น column อะไร
6. สร้าง DocType ใหม่ใน Desk (developer mode) และเข้าใจว่าไฟล์อะไรถูกเขียนลงใน app

---

## 2. แนวคิด (Concepts)

### 2.1 DocType คือ "สัญญา" ระหว่างโค้ด ข้อมูล และหน้าจอ

DocType หนึ่งตัวรวม 4 อย่างไว้ในที่เดียว:

```mermaid
flowchart LR
    J[machine.json<br/>นิยาม fields, naming,<br/>permissions] --> DB[(ตาราง tabMachine)]
    J --> UI[Form / List ใน Desk]
    J --> API[REST API<br/>/api/resource/Machine]
    PY[machine.py<br/>controller: กฎที่ประกาศไม่ได้] --> DB
    JS[machine.js<br/>form script: UX] --> UI
```

DocType มาตรฐาน (standard) ของ app อยู่ใน
`factory_training/maintenance_management/doctype/<ชื่อ_doctype>/` ประกอบด้วย:

| ไฟล์ | หน้าที่ |
|---|---|
| `machine.json` | นิยาม DocType (Frappe เขียนไฟล์นี้ให้เมื่อคุณ Save DocType ใน Desk แบบ developer mode) |
| `machine.py` | Controller class `Machine(Document)` — Lesson 03 |
| `machine.js` | Form script ฝั่ง browser — ปรับ UX เท่านั้น |
| `test_machine.py` | Tests ของ DocType นี้ — Lesson 11 |
| `__init__.py` | ทำให้โฟลเดอร์เป็น Python package |

เมื่อรัน `bench migrate` (หรือ `install-app`) Frappe จะอ่าน JSON แล้ว **สร้าง/แก้ตาราง** ให้ตรงกับนิยาม
คุณไม่ต้องเขียน SQL `CREATE TABLE` หรือ `ALTER TABLE` เอง

> **Developer mode** (`developer_mode: 1` ใน `site_config.json`) คือสวิตช์ที่บอก Frappe ว่า
> "เมื่อแก้ DocType มาตรฐานใน Desk ให้เขียน JSON กลับลงไฟล์ของ app ด้วย"
> ถ้าปิดอยู่ คุณจะแก้ DocType มาตรฐานไม่ได้ (เพื่อป้องกันการแก้บน production ที่ไม่ถูกบันทึกในโค้ด)

### 2.2 Field types ที่ใช้บ่อย

| Field type | เก็บอะไร | Column ใน MariaDB | ตัวอย่างในแอป |
|---|---|---|---|
| `Data` | ข้อความสั้น (≤ 140 ตัวอักษรโดยปริยาย) | `varchar(140)` | `Machine.machine_name` |
| `Select` | ค่าจากรายการที่กำหนด (options คั่นด้วยขึ้นบรรทัดใหม่) | `varchar(140)` | `Machine.status`, `Spare Part.unit_of_measure` |
| `Link` | **ชื่อ (name)** ของ document ใน DocType อื่น | `varchar(140)` | `Machine.machine_category` → `Machine Category` |
| `Date` / `Datetime` | วันที่ / วันที่+เวลา | `date` / `datetime(6)` | `Machine.installation_date`, `Maintenance Work Order.actual_start_date` |
| `Int` / `Float` | จำนวนเต็ม / ทศนิยม | `int` / `decimal(21,9)` | `Machine Category.maintenance_interval_days`, `quantity` |
| `Currency` | จำนวนเงิน (ทศนิยมตามการตั้งค่า precision) | `decimal(21,9)` | `Spare Part.standard_cost` |
| `Check` | ใช่/ไม่ใช่ (0/1) | `int(1)` | `Spare Part.is_active` |
| `Small Text` / `Text` / `Long Text` | ข้อความยาว | `text` / `text` / `longtext` | `problem_description`, `findings` |
| `Table` | **Child table** (หลายแถว ใน DocType ลูก) | ไม่มี column — แถวอยู่ในตารางของ DocType ลูก | `Maintenance Work Order.parts` |
| `Section Break` / `Column Break` | จัด layout ของ form | ไม่มี column | ทุก DocType |

### 2.3 Field properties ที่ควรรู้จัก

| Property | ความหมาย | บังคับที่ไหน |
|---|---|---|
| `reqd` | ต้องกรอก | Server (`frappe.MandatoryError`) + UI |
| `unique` | ห้ามซ้ำ (สร้าง UNIQUE index) | Database (`frappe.DuplicateEntryError`) |
| `default` | ค่าเริ่มต้น (`Today`, `Active`, `0`) | Server เมื่อสร้าง document |
| `non_negative` | ห้ามติดลบ (Int/Float/Currency) | Server (`frappe.NonNegativeError`) |
| `read_only` | แก้ไม่ได้ **ในหน้าจอ** | UI เท่านั้น! API ยังส่งค่ามาได้ → server ต้องเขียนทับเอง |
| `fetch_from` | คัดลอกค่าจาก document ที่ link อยู่ เช่น `machine.machine_name` | Server + UI |
| `set_only_once` | แก้ได้ครั้งเดียวตอนสร้าง | Server |
| `no_copy` | ไม่ถูกคัดลอกเมื่อ Duplicate/Amend | Server |
| `in_list_view`, `in_standard_filter` | แสดงใน List view / ช่องกรองด้านบน | UI |
| `permlevel` | ระดับสิทธิ์ของ field (Lesson 06) | Server |
| `allow_on_submit` | แก้ได้หลัง Submit (Lesson 08) | Server |

> `read_only` เป็นกับดักคลาสสิก: มันซ่อนช่องกรอกในหน้าจอเท่านั้น ใน `maintenance_request.py`
> เราจึงตั้ง `requested_by`, `reviewed_by`, `reviewed_date` จาก server **ทุกครั้ง** ไม่เชื่อค่าที่ client ส่งมา

### 2.4 Naming: document ได้ชื่อ (primary key) มาจากไหน

ทุก document มี column `name` เป็น primary key แอปนี้ใช้การตั้งชื่อ 4 แบบให้เห็นความต่าง:

| DocType | `autoname` ใน JSON | ตัวอย่างชื่อ | เหมาะกับ |
|---|---|---|---|
| `Machine`, `Spare Part`, `Machine Category`, `Factory Location` | `field:machine_code` (By fieldname) | `CNC-001`, `BRG-6205` | master data ที่มีรหัสธุรกิจอยู่แล้ว |
| `Maintenance Request` | `naming_series:` + field `naming_series` = `MR-.YYYY.-` | `MR-2026-00001` | เอกสารที่ผู้ดูแลอาจอยากปรับรูปแบบเลข (Document Naming Settings) |
| `Maintenance Work Order` | `format:MWO-{YYYY}-{#####}` (Expression) | `MWO-2026-00001` | เลขเอกสารรูปแบบตายตัว |
| `Maintenance Work Order Part` (child) | ไม่กำหนด → hash | `a1b2c3d4e5` | แถวของ child table ที่ไม่มีใครอ้างชื่อ |

`.YYYY.` / `{YYYY}` = ปี ค.ศ., `#####` = เลขลำดับ 5 หลักที่ Frappe นับต่อให้ (เก็บใน table `tabSeries`)

### 2.5 Link field กับ Select field: เลือกอะไรดี

| คำถาม | ใช้ Select | ใช้ Link |
|---|---|---|
| ค่าที่เป็นไปได้เปลี่ยนบ่อยไหม? | ไม่ค่อยเปลี่ยน และ **โค้ดต้องรู้จักทุกค่า** (เช่น `status`) | เปลี่ยนได้โดยผู้ใช้ (เพิ่ม Location ใหม่) |
| ต้องเก็บข้อมูลเพิ่มของค่านั้นไหม? | ไม่ | ใช่ (เช่น Machine Category มี `maintenance_interval_days`) |
| ต้องจำกัดสิทธิ์ตามค่านั้นไหม? | ไม่ได้ | ได้ (User Permission บน Factory Location — Lesson 06) |

ในแอปนี้ `Machine.status` เป็น Select เพราะโค้ดมีกฎผูกกับค่า "Retired", "Under Maintenance"
ส่วน `Machine.location` เป็น Link ไปที่ `Factory Location` เพราะโรงงานเพิ่มสถานที่ได้เอง และเราใช้มันจำกัดสิทธิ์ผู้ใช้

**Link field เก็บอะไร?** เก็บค่า `name` ของ document ปลายทาง (เช่น `"Plant B - Press Shop"`) และ
Frappe ตรวจตอน save ว่า document นั้นมีอยู่จริง (link validation) ถ้าไม่มีจะได้ `frappe.LinkValidationError`

### 2.6 Child Table

Child table คือ DocType ที่มี `istable: 1` และถูกใช้ผ่าน field ชนิด `Table` ในเอกสารแม่
แถวลูกมี column พิเศษ 3 ตัว: `parent` (ชื่อเอกสารแม่), `parenttype` (DocType แม่), `parentfield` (ชื่อ field Table)

```mermaid
erDiagram
    "Maintenance Work Order" ||--o{ "Maintenance Work Order Part" : "parts (Table)"
    "Maintenance Work Order Part" }o--|| "Spare Part" : "spare_part (Link)"
    "Maintenance Work Order" }o--|| "Machine" : "machine (Link)"
    "Machine" }o--o| "Machine Category" : "machine_category"
    "Machine" }o--o| "Factory Location" : "location"
```

กฎสำคัญของ child table:
- แถวลูก **ไม่ถูกบันทึกเดี่ยว ๆ** — ถูก insert/update/delete พร้อมเอกสารแม่เสมอ
- สิทธิ์ของแถวลูกตามสิทธิ์ของเอกสารแม่
- ดังนั้นการคำนวณที่เกี่ยวกับแถวลูก (เช่น `amount`, `total_parts_cost`) ทำใน controller ของ **แม่**
  (ดูคอมเมนต์ใน `maintenance_work_order_part.py`)

### 2.7 Single DocType

`issingle: 1` = DocType ที่มีได้ **record เดียว** เหมาะกับค่าตั้งระบบ ค่าถูกเก็บในตาราง `tabSingles`
(ไม่มีตารางของตัวเอง) ตัวอย่าง: `Maintenance Settings` (`reminder_days_before`, `default_labor_rate`)
อ่านค่าด้วย `frappe.db.get_single_value("Maintenance Settings", "default_labor_rate")`

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

- [`doctype/machine/machine.json`](../../factory_training/maintenance_management/doctype/machine/machine.json) — Data, Link, Select, Date, naming by fieldname
- [`doctype/spare_part/spare_part.json`](../../factory_training/maintenance_management/doctype/spare_part/spare_part.json) — Currency + `non_negative`, Check
- [`doctype/maintenance_request/maintenance_request.json`](../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.json) — naming series, `fetch_from`, `read_only`, `permlevel`
- [`doctype/maintenance_work_order/maintenance_work_order.json`](../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.json) — expression naming, Table field
- [`doctype/maintenance_work_order_part/maintenance_work_order_part.json`](../../factory_training/maintenance_management/doctype/maintenance_work_order_part/maintenance_work_order_part.json) — child table (`istable: 1`)
- [`doctype/maintenance_settings/maintenance_settings.json`](../../factory_training/maintenance_management/doctype/maintenance_settings/maintenance_settings.json) — Single DocType
- `apps/frappe/frappe/model/naming.py` (ใน bench) — ถ้าอยากรู้ว่าชื่อถูกสร้างอย่างไร

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

### ขั้นที่ 1 — อ่าน `machine.json`

เปิดไฟล์แล้วดู key ระดับบนสุด:

```json
{
 "autoname": "field:machine_code",
 "naming_rule": "By fieldname",
 "title_field": "machine_name",
 "show_title_field_in_link": 1,
 "search_fields": "machine_name,machine_category,location",
 "track_changes": 1,
 "module": "Maintenance Management",
 "name": "Machine",
 "field_order": ["machine_details_section", "machine_code", "machine_name", "..."],
 "fields": [ ... ],
 "permissions": [ ... ]
}
```

ตัวอย่าง field (ย่อจากไฟล์จริง):

```json
{"fieldname": "machine_code", "fieldtype": "Data", "label": "Machine Code",
 "reqd": 1, "unique": 1, "bold": 1,
 "description": "Unique code, e.g. CNC-001. Letters, digits and hyphens only. Becomes the document name."}

{"fieldname": "status", "fieldtype": "Select", "label": "Status",
 "options": "Active\nUnder Maintenance\nInactive\nRetired", "default": "Active",
 "reqd": 1, "in_list_view": 1, "in_standard_filter": 1}

{"fieldname": "machine_category", "fieldtype": "Link", "label": "Machine Category",
 "options": "Machine Category", "in_list_view": 1, "in_standard_filter": 1}
```

สังเกต:
- `options` ของ **Select** = รายการค่า, `options` ของ **Link** = ชื่อ DocType ปลายทาง (คีย์เดียวกัน ความหมายต่างกัน)
- `title_field` + `show_title_field_in_link` ทำให้ช่อง Link แสดง "CNC Lathe 1" แทน "CNC-001"
- `track_changes: 1` เปิด Version history (แท็บ Activity ใน form จะบอกว่าใครแก้อะไร)

### ขั้นที่ 2 — อ่าน `spare_part.json` และ child table

```json
{"fieldname": "standard_cost", "fieldtype": "Currency", "label": "Standard Cost",
 "default": "0", "non_negative": 1, "in_list_view": 1}
```

ไม่มีโค้ด Python ตรวจ "ห้ามติดลบ" เลย — `non_negative: 1` ทำให้ Frappe โยน `frappe.NonNegativeError` เอง
(ดู test `test_negative_standard_cost_is_rejected_by_the_framework` ใน `spare_part/test_spare_part.py`)

ใน `maintenance_work_order_part.json`:

```json
{"istable": 1, "editable_grid": 1, ...}
{"fieldname": "spare_part", "fieldtype": "Link", "options": "Spare Part", "reqd": 1, "in_list_view": 1, "columns": 3}
{"fieldname": "part_name", "fieldtype": "Data", "fetch_from": "spare_part.part_name", "read_only": 1, "in_list_view": 1}
{"fieldname": "quantity", "fieldtype": "Float", "default": "1", "non_negative": 1, "reqd": 1}
{"fieldname": "unit_cost", "fieldtype": "Currency", "read_only": 1,
 "description": "Copied from the Spare Part's standard cost by the server."}
```

`fetch_from: spare_part.part_name` = "เมื่อเลือก spare part ให้คัดลอก part_name มาเก็บไว้ในแถวนี้"
การเก็บสำเนา (denormalize) แบบนี้ทำให้ list/report ไม่ต้อง join และค่าที่เห็นในเอกสารเก่าไม่เปลี่ยนตามมาสเตอร์

### ขั้นที่ 3 — ดู schema จริงในฐานข้อมูล

```bash
fm shell factory-training.localhost      # (ข้ามถ้าไม่ใช้ Frappe Manager)
bench --site factory-training.localhost mariadb
```

```sql
DESCRIBE `tabMachine`;
DESCRIBE `tabMaintenance Work Order Part`;
```

ผลลัพธ์ (ย่อ — 4 คอลัมน์แรกของ DESCRIBE: Field, Type, Null, Key):

```text
-- tabMachine
name                   varchar(140)  NO   PRI
creation               datetime(6)   YES  MUL
modified               datetime(6)   YES
modified_by            varchar(140)  YES
owner                  varchar(140)  YES
docstatus              tinyint(4)    NO
idx                    int(11)       NO
machine_code           varchar(140)  YES  UNI     <- unique: 1
machine_name           varchar(140)  YES
machine_category       varchar(140)  YES          <- Link = เก็บ "ชื่อ" เป็นข้อความ
status                 varchar(140)  YES          <- Select ก็เป็นข้อความ
installation_date      date          YES
description            text          YES
_user_tags, _comments, _assign, _liked_by  text  <- ข้อมูลระบบของ Desk

-- tabMaintenance Work Order Part
name                   varchar(140)  NO   PRI
quantity               decimal(21,9) NO
unit_cost              decimal(21,9) NO
amount                 decimal(21,9) NO
parent                 varchar(140)  YES  MUL     <- ชื่อ Work Order แม่
parentfield            varchar(140)  YES          <- "parts"
parenttype             varchar(140)  YES          <- "Maintenance Work Order"
```

สิ่งที่ควรสังเกต:
1. ตารางชื่อ `tab` + ชื่อ DocType (มีช่องว่างได้ จึงต้องใช้ backtick)
2. ทุกตารางมี **standard columns**: `name`, `creation`, `modified`, `modified_by`, `owner`, `docstatus`, `idx`
3. Section Break / Column Break **ไม่มี column**
4. ไม่มี FOREIGN KEY ในฐานข้อมูล — Frappe ตรวจ Link ในระดับแอป (และป้องกันการลบ document ที่ถูก link อยู่)

ออกจาก mariadb ด้วย `exit`

### ขั้นที่ 4 — สร้าง DocType ฝึกหัดใน Desk (developer mode)

ทำบน branch ทดลอง เพราะขั้นนี้จะ **เขียนไฟล์ลงใน app**:

```bash
git switch -c practice/lesson-02
```

1. login เป็น Administrator → ไปที่ `/app/doctype/new`
2. ตั้งค่า: **Name** = `Practice Tool`, **Module** = `Maintenance Management`, ไม่ติ๊ก **Custom?**
3. เพิ่ม fields:
   - `tool_name` — Data, Mandatory
   - `tool_type` — Select, Options: `Hand Tool` / `Power Tool` / `Measuring` (คนละบรรทัด)
   - `location` — Link, Options: `Factory Location`
   - `purchase_date` — Date
4. แท็บ **Naming**: Auto Name = `format:TOOL-{#####}`
5. แท็บ **Permissions**: เพิ่ม `Maintenance Manager` (Read, Write, Create, Delete)
6. กด Save

แล้วดูว่า Frappe เขียนอะไรลงในโค้ด:

```bash
git status
# new file: factory_training/maintenance_management/doctype/practice_tool/__init__.py
# new file: .../practice_tool/practice_tool.json
# new file: .../practice_tool/practice_tool.py
# new file: .../practice_tool/practice_tool.js
# new file: .../practice_tool/test_practice_tool.py
```

> ถ้าคุณใช้ Frappe Manager และแก้โค้ดใน repo ที่อยู่นอก bench แล้ว sync เข้าไป ไฟล์จะถูกเขียนลงใน
> โฟลเดอร์ app **ใน bench** (`apps/factory_training/...`) ให้คัดลอกกลับมาที่ repo ของคุณ
> (หรือทำงานใน repo ที่อยู่ใน `apps/factory_training` โดยตรง) — ดู GETTING_STARTED

เปิด `practice_tool.json` เทียบกับสิ่งที่กรอกใน Desk สังเกตว่า Desk คือ "ตัวแก้ไข JSON" ดี ๆ นั่นเอง
จากนั้นลองสร้าง Practice Tool 2 รายการที่ `/app/practice-tool/new` และดูตารางด้วย `DESCRIBE \`tabPractice Tool\`;`

**เก็บกวาด:** ลบ DocType `Practice Tool` ใน Desk (`/app/doctype/Practice Tool` → ⋯ → Delete) แล้ว

```bash
git status                       # ถ้ายังมีโฟลเดอร์ practice_tool ค้าง
git clean -fd factory_training/maintenance_management/doctype/practice_tool
git switch main && git branch -D practice/lesson-02
```

### ขั้นที่ 5 — ลองให้ Framework ปฏิเสธข้อมูล

ใน `bench --site factory-training.localhost console`:

```python
part = frappe.get_doc({"doctype": "Spare Part", "part_code": "TEST-NEG", "part_name": "Test", "standard_cost": -5})
part.insert()
# frappe.exceptions.NonNegativeError: Value cannot be negative for Spare Part: Standard Cost

m = frappe.get_doc({"doctype": "Machine", "machine_code": "CNC-001", "machine_name": "Duplicate"})
m.insert()
# frappe.exceptions.DuplicateEntryError: ('Machine', 'CNC-001', ...)

m = frappe.get_doc({"doctype": "Machine", "machine_code": "TST-777", "machine_name": "X", "status": "Broken"})
m.insert()
# frappe.exceptions.ValidationError: Status cannot be "Broken". It should be one of "Active", "Under Maintenance", "Inactive", "Retired"

frappe.db.rollback()
```

ข้อความ error ที่แสดงอาจต่างเล็กน้อยตามเวอร์ชัน แต่ **ชนิดของ exception** ต้องตรงตามนี้
ทั้งหมดนี้เกิดจาก JSON เพียงอย่างเดียว — ยังไม่ได้เขียน Python สักบรรทัด

---

## 5. แบบฝึกหัด (Practical Exercises)

### Drill 2.1 — อ่าน JSON แล้วตอบ
จาก `maintenance_request.json`: field ไหนบ้างที่ `read_only: 1`? field ไหน `no_copy: 1`?
ทำไม `status` ต้อง `no_copy`? (ใบ้: คิดถึงการ Duplicate เอกสารที่ Approved แล้ว)

**ผลลัพธ์ที่คาดหวัง:** รายชื่อ field ที่ถูกต้อง + เหตุผลว่าสำเนาใหม่ต้องเริ่มที่ Draft

### Drill 2.2 — Naming 4 แบบ
ใน console ให้หาชื่อ document ล่าสุดของ 3 DocType:

```python
frappe.get_all("Maintenance Request", pluck="name", order_by="creation desc", limit=1)
frappe.get_all("Maintenance Work Order", pluck="name", order_by="creation desc", limit=1)
frappe.get_all("Maintenance Work Order Part", pluck="name", limit=1)
```

**ผลลัพธ์ที่คาดหวัง:** `['MR-2026-000NN']`, `['MWO-2026-000NN']` และชื่อแบบสุ่ม (hash) สำหรับแถวลูก
อธิบายได้ว่าแต่ละรูปแบบมาจาก `autoname` ตัวไหน

### Drill 2.3 — หาตาราง Single
```sql
SELECT field, value FROM tabSingles WHERE doctype = 'Maintenance Settings';
```
**ผลลัพธ์ที่คาดหวัง:** แถว `enable_maintenance_reminders = 1`, `reminder_days_before = 7`, `default_labor_rate = 350` (ค่า default ที่ `setup/install.py` บันทึกไว้)

### แบบฝึกหัดหลัก
- [EX02 — Machine warranty field](practice/ex02-machine-warranty-field.md) (เพิ่ม field + validation)
- [EX03 — Machine Downtime Log DocType](practice/ex03-machine-downtime-log-doctype.md) (DocType ใหม่ทั้งตัว, naming series)
- [EX05 — Work order checklist child table](practice/ex05-work-order-checklist-child-table.md) (child table)

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- อ่าน DocType JSON ได้คล่อง: บอกได้ทันทีว่า field ไหนบังคับ ไม่ซ้ำ link ไปที่ไหน
- ดู schema ใน MariaDB และอธิบายความสัมพันธ์ field ↔ column ได้
- สร้าง DocType ใหม่ใน Desk และรู้ว่าไฟล์ใดถูกสร้างในโค้ด
- ทำ EX02, EX03, EX05 และ exercise tests ของแต่ละข้อผ่าน

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ทำไมเป็นปัญหา | ทำอย่างไรแทน |
|---|---|---|
| ใช้ `Data` เก็บค่าที่ควรเป็น `Link` (เช่นพิมพ์ชื่อ location เอง) | สะกดไม่ตรงกัน, จำกัดสิทธิ์ไม่ได้, report แตก | ใช้ Link ไปยัง DocType master |
| ใช้ `Select` กับค่าที่ผู้ใช้ต้องเพิ่มเอง | ต้องแก้โค้ด/JSON ทุกครั้งที่มีค่าใหม่ | ใช้ Link ไป master DocType |
| เชื่อว่า `read_only` กันการแก้จาก API ได้ | read_only เป็นแค่ UI | ให้ server ตั้งค่าเอง (controller) หรือใช้ `permlevel` |
| แก้ `fieldname` หลังมีข้อมูลแล้ว | Frappe สร้าง column ใหม่ ข้อมูลเก่าค้างใน column เดิม | ตั้งชื่อให้ดีตั้งแต่แรก ถ้าจำเป็นต้องเปลี่ยนใช้ patch ย้ายข้อมูล |
| แก้ JSON ด้วยมือแล้ว `bench migrate` ไม่เห็นผล | migrate import ไฟล์ใหม่เฉพาะเมื่อ `modified` ใน JSON เปลี่ยน | แก้ใน Desk (developer mode) หรือ bump ค่า `modified` เมื่อแก้มือ |
| สร้าง DocType ตอน developer mode ปิด หรือติ๊ก Custom? | DocType ไม่ถูกเขียนลงไฟล์ของ app → ไม่อยู่ใน git | เปิด developer mode, เลือก Module ของ app, ไม่ติ๊ก Custom |
| คิดว่า `autoname: field:xxx` + ไม่กรอก xxx จะได้ `MandatoryError` | การตั้งชื่อทำ **ก่อน** การตรวจ mandatory → ได้ `ValidationError: ... is required` จากขั้นตั้งชื่อ | ทดสอบด้วย `assertRaises(frappe.ValidationError)` (ดู `test_factory_location.py`) |
| ใช้ child table กับข้อมูลที่ต้องมีชีวิตของตัวเอง (มี workflow, ถูก link จากที่อื่น) | แถวลูกไม่มีสิทธิ์/สถานะ/ลิงก์ของตัวเอง | สร้างเป็น DocType ปกติแล้ว Link กลับ |

---

## 8. คำถามทบทวน (Knowledge Check)

> คำตอบอยู่ที่ `instructor/answer_key/lesson_02.md`

1. ทำไม `Machine.machine_code` จึงใช้เป็น `name` ของ document ได้ แต่ `Maintenance Request` ไม่ควรใช้ field ที่ผู้ใช้พิมพ์เป็น `name`?
2. Link field เก็บค่าอะไรในฐานข้อมูล? ถ้าเปลี่ยน `machine_name` ของ CNC-001 ค่าใน `Maintenance Request.machine` เปลี่ยนไหม? แล้ว `Maintenance Request.machine_name` (fetch_from) ล่ะ?
3. ให้ดู `spare_part.json` — ทำไม `standard_cost` จึงไม่ต้องเขียนโค้ด Python ตรวจค่าติดลบ? ถ้าเขียนซ้ำใน controller จะเสียอะไร?
4. `status` ของ Machine เป็น Select แต่ `location` เป็น Link ใช้หลักอะไรตัดสิน?
5. ทำไม `amount` และ `total_parts_cost` จึงถูกคำนวณในเอกสารแม่ (Work Order) ไม่ใช่ใน controller ของแถวลูก?
6. มีคนแก้ `machine.json` ด้วยมือ เพิ่ม field ใหม่ แล้วรัน `bench migrate` แต่ column ไม่ถูกสร้าง สาเหตุที่เป็นไปได้มากที่สุดคืออะไร?
7. `Maintenance Settings` ไม่มีตาราง `tabMaintenance Settings` ข้อมูลอยู่ที่ไหน และเหมาะกับข้อมูลประเภทไหน?
8. จากผล `DESCRIBE`: ทำไมไม่มี FOREIGN KEY constraint ทั้งที่มี Link field? Frappe ป้องกัน "ลิงก์เสีย" ด้วยวิธีใด?
9. field ที่ตั้ง `read_only: 1` ป้องกันผู้ใช้ที่เรียก REST API ได้หรือไม่? ยกตัวอย่างจาก `maintenance_request.py` ว่าเราแก้ปัญหานี้อย่างไร

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] อธิบายส่วนประกอบของ DocType (JSON / .py / .js / test) และบทบาทของ developer mode ได้
- [ ] เลือก field type ได้ถูกต้องพร้อมเหตุผล (โดยเฉพาะ Link vs Select vs Data)
- [ ] อธิบาย naming ทั้ง 4 แบบที่ใช้ในแอป
- [ ] ดู schema ใน MariaDB และอธิบาย standard columns + child table columns ได้
- [ ] ทำขั้นที่ 4 (สร้างและเก็บกวาด DocType ฝึก) ได้ครบ
- [ ] EX02, EX03, EX05 ผ่าน exercise tests และ baseline tests ยังผ่านทั้งหมด
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 7 จาก 9 ข้อ
