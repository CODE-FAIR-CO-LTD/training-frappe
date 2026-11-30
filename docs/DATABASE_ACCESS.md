# DocType ถูกเก็บในฐานข้อมูลอย่างไร และวิธีเชื่อมต่อ Database โดยตรง

> สำหรับนักพัฒนาที่ต้องการเปิดดูข้อมูลด้วย SQL, เขียน query วิเคราะห์ หรือ debug
> ทุกตัวอย่างในเอกสารนี้ **รันจริง** บน dev site `factory-training.localhost` (MariaDB 10.6.28, Frappe 16.61.0)
> อ่านคู่กับ [DATABASE_DESIGN.md](DATABASE_DESIGN.md) (ออกแบบ field ของแต่ละ DocType)

**กฎทองข้อเดียวที่ต้องจำ:** ใช้ SQL เพื่อ **อ่าน** ได้เต็มที่ แต่ **ห้ามเขียน** (INSERT/UPDATE/DELETE) ตรงเข้า table
เพราะจะข้าม validation, permission, workflow, cache, version history และ hooks ทั้งหมด (ดูหัวข้อ 8)

## 1. หลักการ: 1 DocType = 1 Table

```mermaid
flowchart LR
    J["machine.json<br/>(DocType definition)"] -->|bench migrate| T["table `tabMachine`"]
    J -->|bench migrate| M["แถวใน tabDocType + tabDocField<br/>(metadata)"]
    D["frappe.get_doc('Machine', 'CNC-001')"] -->|SELECT ... WHERE name = 'CNC-001'| T
```

- ชื่อ table = `tab` + **ชื่อ DocType ตรงตัว รวมช่องว่าง** → ต้องครอบด้วย backtick เสมอ
  - Machine → `` `tabMachine` ``
  - Maintenance Work Order → `` `tabMaintenance Work Order` ``
  - Maintenance Work Order Part (child) → `` `tabMaintenance Work Order Part` ``
- `bench migrate` อ่าน DocType JSON แล้ว **สร้าง/แก้ table ให้เอง** (เพิ่ม column, เปลี่ยน type, เพิ่ม index)
  นักพัฒนา Frappe แทบไม่เคยเขียน `CREATE TABLE`/`ALTER TABLE` เอง
- field ที่เป็น layout (Section Break, Column Break, Tab Break, HTML) **ไม่มี column**
- field ชนิด `Table` (เช่น `parts` ของ Work Order) **ไม่มี column** — ข้อมูลอยู่ใน table ของ child DocType (หัวข้อ 3)

ดูรายชื่อ table ของแอปนี้:

```sql
SHOW TABLES LIKE 'tabMa%';
-- tabMachine, tabMachine Category, tabMaintenance Request,
-- tabMaintenance Work Order, tabMaintenance Work Order Part
```

(site ใหม่ที่มี Frappe + แอปนี้มีประมาณ 300 tables — ส่วนใหญ่เป็นของ Frappe core)

## 2. Column มาตรฐานที่ทุก table มี

ผลจริงจาก `DESCRIBE` (`tabMachine`):

| Column | Type | ความหมาย |
|---|---|---|
| `name` | `varchar(140)` **PRIMARY KEY** | ชื่อเอกสาร (เช่น `CNC-001`, `MR-2026-00001`) — เป็น key ที่ Link field อื่นอ้างถึง |
| `creation` | `datetime(6)` (มี index) | เวลาสร้าง |
| `modified` | `datetime(6)` | เวลาแก้ไขล่าสุด (ใช้ตรวจ "เอกสารถูกแก้โดยคนอื่นแล้ว") |
| `modified_by` | `varchar(140)` | ผู้แก้ไขล่าสุด (User.name = email) |
| `owner` | `varchar(140)` | ผู้สร้าง (ใช้กับสิทธิ์แบบ If Owner) |
| `docstatus` | `tinyint(4)` | 0 = Draft, 1 = Submitted, 2 = Cancelled |
| `idx` | `int(11)` | ลำดับ (สำคัญกับ child rows) |
| `_user_tags`, `_comments`, `_assign`, `_liked_by` | `text` | ข้อมูลสรุปที่ Desk ใช้ (tag, comment ล่าสุด, ผู้ถูก assign, like) — child table ไม่มี 4 columns นี้ |

## 3. Field type → MariaDB type (ตรวจจาก DB จริงของแอปนี้)

| Fieldtype ใน DocType | Column type | ตัวอย่างใน app |
|---|---|---|
| Data, **Link**, Select, Dynamic Link | `varchar(140)` | `tabMachine.machine_name`, `tabMachine.location` (Link), `tabMaintenance Work Order.status` (Select) |
| Text, Small Text, Text Editor, Code | `text` (หรือ `longtext`) | `tabMaintenance Request.problem_description`, `review_comment` |
| Int | `int(11)` | `tabMachine Category.maintenance_interval_days` |
| Float, **Currency** | `decimal(21,9)` | `tabMaintenance Work Order.labor_hours`, `tabSpare Part.standard_cost` |
| Check | `tinyint(4)` (0/1) | `tabSpare Part.is_active` |
| Date | `date` | `tabMachine.installation_date`, `tabMaintenance Request.request_date` |
| Datetime | `datetime(6)` | `tabMaintenance Request.reviewed_date` |
| Table | **ไม่มี column** | `tabMaintenance Work Order.parts` → อยู่ใน `tabMaintenance Work Order Part` |

ข้อสังเกตสำคัญ:

1. **Select เก็บเป็นข้อความธรรมดา** — ฐานข้อมูลไม่รู้จักตัวเลือก `Active/Under Maintenance/...`
   การบังคับค่าที่ถูกต้องเกิดใน Frappe (`_validate_selects`) ตอน save
2. **Currency/Float เป็น `decimal(21,9)`** — ค่าที่อ่านจาก SQL จะเป็น `7650.000000000` ไม่ใช่ `7650.0`
3. ค่า default ของ field (`default: "Active"`) ถูกตั้งเป็น `DEFAULT 'Active'` ของ column ด้วย

### Link field ไม่ใช่ Foreign Key

```sql
SELECT COUNT(*) FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = DATABASE();
-- 0   ← ไม่มี foreign key เลยทั้ง database
```

`tabMaintenance Work Order.machine` เก็บข้อความ `'CNC-001'` เฉยๆ ความถูกต้องของ link ถูกตรวจโดย **Frappe**:

- ตอน save: `_validate_links()` ตรวจว่าเอกสารปลายทางมีอยู่จริง
- ตอนลบ: Frappe ห้ามลบเอกสารที่ยังถูก link อยู่ (`LinkExistsError`)

→ ถ้าเขียน SQL `INSERT`/`DELETE` เอง จะทำให้มี link ชี้ไปเอกสารที่ไม่มีอยู่ได้ทันที (DB ไม่ห้าม)

## 4. Child Table: เก็บแยก table แล้วผูกด้วย 3 columns

`tabMaintenance Work Order Part` มี column พิเศษ:

| Column | ค่า | ความหมาย |
|---|---|---|
| `parent` | `MWO-2026-00001` | name ของเอกสารแม่ (มี index) |
| `parenttype` | `Maintenance Work Order` | DocType ของแม่ (child DocType เดียวใช้กับแม่หลายแบบได้) |
| `parentfield` | `parts` | ชื่อ Table field ในแม่ |
| `idx` | 1, 2, 3 … | ลำดับแถวในตาราง |
| `name` | `d18nkfn4lk` | hash สุ่ม — ไม่มีความหมายทางธุรกิจ |

ผลจริง:

```text
name        parent          parenttype              parentfield idx spare_part quantity     amount
d18nkfn4lk  MWO-2026-00001  Maintenance Work Order  parts       1   BRG-6205   2.000000000  240.000000000
d18bq8lqe6  MWO-2026-00001  Maintenance Work Order  parts       2   GRS-EP2    0.500000000  110.000000000
```

join child ที่ถูกต้องต้องกรองทั้ง `parent`, `parenttype`, `parentfield` (ดูตัวอย่าง 2 ในหัวข้อ 7)
เมื่อ `doc.save()` Frappe ลบแถว child ที่ไม่มีแล้วและ insert/update ที่เหลือ — ไม่ต้องจัดการเอง

## 5. Single DocType: ไม่มี table ของตัวเอง

`Maintenance Settings` (`issingle = 1`) เก็บเป็นคู่ key-value ใน `tabSingles`:

```sql
SELECT doctype, field, value FROM tabSingles WHERE doctype = 'Maintenance Settings';
```

```text
doctype               field                          value
Maintenance Settings  default_labor_rate             350
Maintenance Settings  enable_maintenance_reminders   1
Maintenance Settings  reminder_days_before           7
Maintenance Settings  modified                       2026-11-30 12:09:20.032334
...
```

ทุกค่าเป็นข้อความ (`value` เป็น text) — ในโค้ดให้อ่านผ่าน `frappe.db.get_single_value("Maintenance Settings", "default_labor_rate")`
ซึ่งแปลง type ให้และคืนค่า default ถ้ายังไม่เคยบันทึก

## 6. Naming, Submittable และ Metadata

### ชื่อเอกสารและตัวนับ (tabSeries)

| DocType | autoname | ตัวอย่าง name | ตัวนับอยู่ที่ |
|---|---|---|---|
| Machine | `field:machine_code` | `CNC-001` | — (มาจาก field) |
| Spare Part | `field:part_code` | `BRG-6205` | — |
| Maintenance Request | `naming_series:` (`MR-.YYYY.-`) | `MR-2026-00009` | `tabSeries` แถว `name = 'MR-2026-'` |
| Maintenance Work Order | `format:MWO-{YYYY}-{#####}` | `MWO-2026-00008` | `tabSeries` แถว `name = ''` (ดูกับดักด้านล่าง) |

```sql
SELECT name, current FROM tabSeries;
-- ''         8     ← ตัวนับของ MWO
-- 'MR-2026-' 9
```

> **กับดักที่พบจริง (Frappe v16):** naming แบบ `format:...{#####}` แยก parse ทีละวงเล็บ (`_format_autoname` ใน
> `frappe/model/naming.py`) ทำให้ `{#####}` ใช้ตัวนับ **ที่ไม่มี prefix (`''`)** ผลคือ (1) ตัวนับไม่ reset ทุกปี
> (MWO-2027-… จะต่อเลขจากปีก่อน) และ (2) ถ้ามี DocType อื่นใช้ `format:` ที่มี `#` แบบเดียวกัน เลขจะใช้ตัวนับร่วมกัน
> name ยังไม่ซ้ำและเรียงเพิ่มขึ้น จึงไม่กระทบความถูกต้อง แต่ถ้าต้องการเลขต่อปีแยกกันให้ใช้รูปแบบเก่า
> `MWO-.YYYY.-.#####` (ตัวนับ `MWO-2026-`) — และต้องเขียน patch ตั้ง `tabSeries` ให้เริ่มต่อจากเลขสูงสุดที่มีอยู่ ไม่งั้นจะชนกับ name เดิม
> **อย่าแก้ `tabSeries` ด้วยมือบน production** โดยไม่มี backup

### Submittable และ Amend

- `docstatus` บอกสถานะการ submit (0/1/2) ส่วน `status` คือสถานะทางธุรกิจ (ดู [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md))
- เอกสาร amend มี `amended_from` ชี้ไปเอกสารที่ถูก cancel และได้ชื่อแบบ `MWO-2026-00001-1`

### Metadata tables ที่ควรรู้จัก

| Table | เก็บอะไร |
|---|---|
| `tabDocType`, `tabDocField`, `tabDocPerm` | นิยาม DocType, fields, permission (มาจาก JSON ตอน migrate) |
| `tabCustom Field`, `tabProperty Setter` | การปรับแต่ง DocType ผ่าน Desk (Customize Form) |
| `tabWorkflow`, `tabWorkflow Document State`, `tabWorkflow Transition` | workflow (มาจาก fixtures) |
| `tabVersion` | ประวัติการเปลี่ยนแปลงทุกครั้ง (`track_changes`) เป็น JSON |
| `tabComment` | comment, workflow comment, info |
| `tabSeries` | ตัวนับ naming series |
| `tabSingles` | ค่าของ Single DocTypes |
| `tabHas Role`, `tabUser Permission` | role ของผู้ใช้, user permission |
| `__Auth` | password hash — **ห้ามแตะ** |

ตัวอย่าง: ดูว่า field ใดของ Work Order เป็น Link/Table/Select

```sql
SELECT fieldname, fieldtype, options FROM tabDocField
WHERE parent = 'Maintenance Work Order' AND fieldtype IN ('Link','Table','Select') ORDER BY idx;
```

### Index

```sql
SHOW INDEX FROM `tabMaintenance Work Order`;
-- PRIMARY(name), UNIQUE work_order_number, index: maintenance_request, machine,
-- assigned_technician, amended_from, creation
```

- `unique: 1` ใน JSON → UNIQUE index (`work_order_number`, `tabMachine.machine_code`)
- `search_index: 1` → index ธรรมดา (field ที่ใช้ filter/join บ่อย)
- `creation` มี index ให้อัตโนมัติ (list view เรียงตาม creation)

## 7. ตัวอย่าง SQL สำหรับแอปนี้ (รันจริงแล้ว)

```sql
-- 1) งานที่ยังไม่เสร็จของช่างแต่ละคน
SELECT wo.assigned_technician, wo.status, COUNT(*) AS work_orders
FROM `tabMaintenance Work Order` wo
WHERE wo.docstatus = 0 AND wo.status IN ('Open', 'In Progress')
GROUP BY wo.assigned_technician, wo.status ORDER BY wo.assigned_technician;

-- 2) Request → Work Order → Parts (join child table ให้ครบ 3 เงื่อนไข)
SELECT mr.name AS request, wo.name AS work_order, wo.status, p.idx, p.spare_part, p.quantity, p.amount
FROM `tabMaintenance Request` mr
JOIN `tabMaintenance Work Order` wo ON wo.maintenance_request = mr.name AND wo.docstatus < 2
LEFT JOIN `tabMaintenance Work Order Part` p
       ON p.parent = wo.name AND p.parenttype = 'Maintenance Work Order' AND p.parentfield = 'parts'
WHERE mr.machine = 'PRS-001' ORDER BY wo.name, p.idx;

-- 3) ต้นทุนซ่อมที่ปิดแล้ว (docstatus = 1) ต่อเครื่องจักร
SELECT m.name, m.machine_name, m.machine_category, COUNT(wo.name) AS work_orders, SUM(wo.total_cost) AS total_cost
FROM `tabMachine` m
JOIN `tabMaintenance Work Order` wo ON wo.machine = m.name AND wo.docstatus = 1
GROUP BY m.name, m.machine_name, m.machine_category ORDER BY total_cost DESC;

-- 4) ค่าใน Single DocType
SELECT value FROM tabSingles WHERE doctype = 'Maintenance Settings' AND field = 'default_labor_rate';

-- 5) ใครเปลี่ยนอะไรเมื่อไร (audit trail จาก tabVersion)
SELECT docname, owner AS changed_by, creation, JSON_EXTRACT(data, '$.changed') AS changed
FROM tabVersion
WHERE ref_doctype = 'Maintenance Work Order' AND docname = 'MWO-2026-00001'
ORDER BY creation;
```

ผลของตัวอย่าง 5 แสดงทั้งวงจรของเอกสาร: manager assign ช่าง → `Draft → Open` → ช่างบันทึกเวลาเริ่ม → `Open → In Progress`
→ บันทึก findings/ค่าใช้จ่าย → `In Progress → Completed` พร้อม `docstatus 0 → 1`

> **SQL ตรง vs Report:** query ข้างบนเหมาะกับการสำรวจ/debug ถ้าผู้ใช้ต้องใช้ประจำ ให้ทำเป็น Script Report
> (มี permission, filter, chart) — ดู [Lesson 11](exercises/lesson_11.md) — เพราะ SQL ตรงไม่ผ่าน permission ของ Frappe

## 8. ทำไม "ห้ามเขียน" ลง table โดยตรง

| ถ้า `UPDATE`/`INSERT`/`DELETE` ตรงๆ | ผลที่ตามมา |
|---|---|
| ข้าม controller | กฎใน `validate()`, `before_submit()` ไม่ทำงาน — เช่น status กับ docstatus ไม่ตรงกัน, ยอดรวมผิด |
| ข้าม permission | ใครที่มีรหัส DB ก็แก้เอกสารของใครก็ได้ |
| ข้าม workflow | สถานะกระโดดข้ามขั้นได้ |
| ไม่มี version/comment | ไม่มีร่องรอยว่าใครแก้ |
| cache ไม่ถูกล้าง | Desk/API ยังเห็นค่าเก่า (เช่น `get_single_value`, `get_cached_doc`) |
| hooks ไม่ทำงาน | `on_update`, `doc_events`, notification ไม่เกิด — เช่น Machine ไม่ถูกอัปเดตเมื่อปิดงาน |
| ไม่มี foreign key | ลบ Machine ทิ้งได้ทั้งที่ยังมี Work Order ชี้อยู่ |

ถ้าจำเป็นต้องแก้ข้อมูลจำนวนมาก ให้ใช้ (เรียงจากดีที่สุด):

1. Desk / Data Import (ผ่าน validation ทั้งหมด)
2. `bench --site <site> console` แล้วใช้ ORM: `doc = frappe.get_doc(...); doc.field = ...; doc.save()`
3. **Patch** ใน `factory_training/patches/` + `patches.txt` (รันครั้งเดียวตอน migrate, มีใน git, review ได้)
4. `frappe.db.set_value(...)` เมื่อแน่ใจว่าไม่ต้องการ validation (เช่น แก้ field คำนวณที่ผิด) — แล้ว `bench clear-cache`

ทุกครั้งก่อนแก้ข้อมูล production: `bench --site <site> backup`

## 9. วิธีเชื่อมต่อ Database

### 9.1 ข้อมูลการเชื่อมต่ออยู่ที่ไหน

ทุก site มีฐานข้อมูลและ user ของตัวเอง ดูได้ที่ `sites/<site>/site_config.json`:

```json
{
  "db_type": "mariadb",
  "db_host": "global-db",
  "db_port": 3306,
  "db_name": "fm_factory_training_localhost_4bf9f11e8f0e29c5",
  "db_user": "fm_factory_training_localhost_4bf9f11e8f0e29c5",
  "db_password": "<อยู่ในไฟล์ — ห้าม commit / ห้ามแชร์>"
}
```

- Frappe Manager: `db_host` = `global-db` (ชื่อ container ภายใน docker network `fm-global-backend-network`)
  และ `fm info factory-training.localhost` แสดง DB name/user/root user
- bench ปกติ: `db_host` มักเป็น `localhost`/`127.0.0.1` (หรือไม่มี key = localhost)
- user ของ site มีสิทธิ์ **เต็ม** บนฐานข้อมูลของ site นั้น → ระวังเมื่อใช้กับเครื่องมือ GUI

### 9.2 วิธีที่ 1 — `bench mariadb` (ง่ายและปลอดภัยที่สุด)

```bash
# Frappe Manager
fm shell factory-training.localhost
bench --site factory-training.localhost mariadb

# bench ปกติ (ในโฟลเดอร์ frappe-bench)
bench --site factory-training.localhost mariadb
```

bench อ่าน credential จาก `site_config.json` ให้เอง แล้วเปิด MariaDB shell ที่ database ของ site นั้น

```sql
MariaDB [fm_factory_training_localhost_...]> SHOW TABLES LIKE 'tabMa%';
MariaDB [...]> DESCRIBE `tabMaintenance Work Order Part`;
```

รันไฟล์ SQL: `bench --site factory-training.localhost mariadb < report.sql`

ทางเลือกใน Python: `bench --site factory-training.localhost console` แล้ว
`frappe.db.sql("SELECT ...", as_dict=True)` หรือดีกว่าคือ Query Builder (`frappe.qb`) — ดู [Lesson 04](exercises/lesson_04.md)

### 9.3 วิธีที่ 2 — Adminer (เว็บ, มีให้ใน Frappe Manager)

1. เปิด http://factory-training.localhost/adminer
2. login ชั้นแรก (HTTP Basic Auth ของ FM admin tools): username/password ดูด้วย `fm info factory-training.localhost`
   (หัวข้อ "Admin Tools")
3. หน้า login ของ Adminer: System = **MySQL**, Server = **`global-db`**, Username / Password / Database = ค่า `db_user`,
   `db_password`, `db_name` จาก `site_config.json`
4. เลือก table เช่น `tabMachine` → "Select data" หรือใช้เมนู "SQL command"

> Adminer เปิดเฉพาะ environment `dev` ของ FM — production ไม่ควรเปิดเครื่องมือแบบนี้ต่อสาธารณะ

### 9.4 วิธีที่ 3 — เครื่องมือ GUI บนเครื่อง (DataGrip, DBeaver, TablePlus, MySQL Workbench)

**bench ปกติ:** เชื่อมต่อ `127.0.0.1:3306` ด้วย `db_user`/`db_password`/`db_name` จาก `site_config.json` ได้ทันที
(driver: MariaDB หรือ MySQL)

**Frappe Manager:** container `fm_global-db` **ไม่ได้ publish port 3306 ออกมาที่เครื่อง** (ตรวจแล้ว: `docker ps` แสดง `3306/tcp`
ไม่มี `0.0.0.0:3306->`) GUI บนเครื่องจึงต่อ `localhost:3306` ไม่ได้ ทางเลือก:

- ใช้ Adminer (วิธีที่ 2) — ไม่ต้องตั้งค่าเพิ่ม
- publish port เฉพาะ localhost: แก้ `~/frappe/services/docker-compose.yml` ที่ service `global-db` เพิ่ม

  ```yaml
      ports:
      - "127.0.0.1:3306:3306"     # เปิดเฉพาะเครื่องตัวเอง ไม่เปิดให้เครือข่าย
  ```

  แล้ว `fm services restart` → เชื่อมต่อ `127.0.0.1:3306` ด้วย credential ของ site
  **ข้อควรระวัง:** global-db ใช้ร่วมกับทุก bench ของ FM — การ restart ทำให้ทุก bench ต่อ DB ไม่ได้ชั่วครู่,
  ถ้ามี MariaDB อื่นใช้ port 3306 อยู่แล้วให้ใช้ `127.0.0.1:3307:3306`, และการอัปเกรด FM อาจเขียนไฟล์นี้ทับ
  (เอกสารนี้ไม่ได้เปลี่ยนไฟล์ดังกล่าวบนเครื่อง dev ของทีม — เป็นทางเลือกให้ทำเองเมื่อจำเป็น)

### 9.5 แนะนำ: สร้าง user แบบอ่านอย่างเดียวสำหรับงานวิเคราะห์

แทนที่จะใช้ user ของ site (สิทธิ์เต็ม) ใน GUI ให้สร้าง user ที่ SELECT ได้อย่างเดียว (ต้องใช้ root ของ MariaDB):

```bash
# Frappe Manager: root password ดูจาก `fm info <bench>` (Root DB Password)
docker exec -it fm_global-db mariadb -uroot -p
# bench ปกติ: mariadb -uroot -p
```

```sql
CREATE USER 'ft_readonly'@'%' IDENTIFIED BY '<รหัสผ่านที่แข็งแรง>';
GRANT SELECT ON `<db_name จาก site_config.json>`.* TO 'ft_readonly'@'%';
-- ยกเลิกเมื่อไม่ใช้แล้ว
DROP USER 'ft_readonly'@'%';
```

ทดสอบแล้วบน MariaDB 10.6: user นี้ `SELECT` ได้ และ `UPDATE` ได้ error
`ERROR 1142 (42000): UPDATE command denied to user ... for table ... tabMachine` — ป้องกันการแก้ข้อมูลโดยไม่ตั้งใจจาก GUI
(บน production ให้จำกัด host แทน `'%'` และอย่าเปิด DB ออกอินเทอร์เน็ต)

## 10. สรุปสั้น

| คำถาม | คำตอบ |
|---|---|
| table ของ DocType ชื่ออะไร | `` `tab<ชื่อ DocType>` `` (มีช่องว่างได้ ต้องใช้ backtick) |
| primary key | `name` (`varchar(140)`) |
| Link field | `varchar(140)` เก็บ `name` ของเอกสารปลายทาง — ไม่มี foreign key |
| child table | table แยก + `parent`, `parenttype`, `parentfield`, `idx` |
| Single DocType | แถว key-value ใน `tabSingles` |
| Submit/Cancel | column `docstatus` (0/1/2) |
| ตัวนับเลขเอกสาร | `tabSeries` |
| ประวัติการแก้ไข | `tabVersion` (JSON) |
| เชื่อมต่อเร็วที่สุด | `bench --site <site> mariadb` |
| ใน FM ผ่านเว็บ | http://factory-training.localhost/adminer (server `global-db`) |
| แก้ข้อมูลได้ไหม | อ่านได้ — แก้ผ่าน ORM/Desk/patch เท่านั้น |
