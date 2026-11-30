# Permission Guide — สิทธิ์และความปลอดภัย

> **กฎข้อเดียวที่ต้องจำ:** ความปลอดภัยต้องบังคับใช้ที่ **server** เสมอ
> การซ่อนปุ่มใน Desk หรือใน Vue frontend เป็นแค่ความสะดวก (UX) — ผู้ใช้ทุกคนเรียก REST API ตรง ๆ ด้วย curl ได้

เอกสารนี้อธิบายว่าระบบ Factory Maintenance ป้องกันข้อมูลด้วยกลไกอะไรบ้าง ทำไมต้องใช้หลายชั้น และเราเจอช่องโหว่จริงอะไรระหว่างพัฒนา

สารบัญ

- [1. ภาพรวม: กลไก permission ทั้ง 7 ชั้น](#1-ภาพรวม-กลไก-permission-ทั้ง-7-ชั้น)
- [2. Roles ของระบบ](#2-roles-ของระบบ)
- [3. Permission Matrix (จาก DocType JSON จริง)](#3-permission-matrix-จาก-doctype-json-จริง)
- [4. Role Permissions และ Role Permission Manager](#4-role-permissions-และ-role-permission-manager)
- [5. If Owner](#5-if-owner)
- [6. Permlevel (Field-level permission)](#6-permlevel-field-level-permission)
- [7. User Permissions](#7-user-permissions)
- [8. has_permission + permission_query_conditions hooks](#8-has_permission--permission_query_conditions-hooks)
- [9. API Security](#9-api-security)
- [10. Reports กับ Permission](#10-reports-กับ-permission)
- [11. ignore_permissions — เมื่อไรถูก เมื่อไรผิด](#11-ignore_permissions--เมื่อไรถูก-เมื่อไรผิด)
- [12. วิธี debug permission](#12-วิธี-debug-permission)
- [13. Checklist](#13-checklist)

---

## 1. ภาพรวม: กลไก permission ทั้ง 7 ชั้น

```mermaid
flowchart TD
    R["HTTP request<br/>(Desk / REST / custom API)"] --> A{"1. Login?<br/>(session / token)"}
    A -- Guest --> X1["403 (ยกเว้น allow_guest)"]
    A -- ok --> B{"2. Role Permission<br/>(DocType × Role × ptype)"}
    B -- ไม่มีสิทธิ์ --> X2[403 PermissionError]
    B -- มีสิทธิ์ --> C{"3. If Owner?<br/>(เฉพาะเอกสารที่ตัวเองสร้าง)"}
    C --> D{"4. User Permission<br/>(จำกัดตามค่า Link เช่น Location)"}
    D --> E{"5. has_permission hook<br/>/ permission_query_conditions<br/>(กฎระดับแถวของเรา)"}
    E -- False --> X3[403]
    E -- True --> F["6. Permlevel<br/>(field ที่ไม่มีสิทธิ์เขียน → ถูก reset เงียบ ๆ)"]
    F --> G["7. Controller / Service<br/>(กฎธุรกิจ: self-review, สถานะ, ...)"]
    G --> DB[(Database)]
```

| ชั้น | ตอบคำถาม | ตั้งค่าที่ไหน |
|---|---|---|
| 1. Authentication | “คุณคือใคร?” | login / API token |
| 2. Role Permission | “role นี้ทำอะไรกับ DocType นี้ได้?” (read/write/create/submit ...) | DocType JSON → `permissions` / Role Permission Manager |
| 3. If Owner | “เฉพาะเอกสารที่ตัวเองสร้าง?” | flag `if_owner` ในแถว permission |
| 4. User Permission | “เฉพาะเอกสารที่ link ไปยังค่าที่อนุญาต?” | DocType `User Permission` |
| 5. Hooks | “กฎระดับแถวที่ role ทั่วไปบอกไม่ได้” (ช่างเห็นเฉพาะงานของตัวเอง) | `hooks.py` → `has_permission`, `permission_query_conditions` |
| 6. Permlevel | “field ไหนที่ role นี้แก้ได้?” | `permlevel` ของ field + แถว permission permlevel 1 |
| 7. Business rule | “ทำได้ในสถานการณ์นี้ไหม?” (approve ของตัวเองไม่ได้) | controller / service |

---

## 2. Roles ของระบบ

| Role | ใคร | ทำอะไรได้ |
|---|---|---|
| **Maintenance User** | พนักงานหน้างาน / operator | แจ้งปัญหา (สร้าง Maintenance Request), ดูเฉพาะ request ของตัวเอง, อ่าน Machine |
| **Maintenance Technician** | ช่าง | ดูเฉพาะ work order ที่ได้รับมอบหมาย, บันทึก findings/solution/ชั่วโมง/อะไหล่, Start/Complete งาน |
| **Maintenance Manager** | หัวหน้าซ่อมบำรุง | อ่านทุกอย่าง, approve/reject request, สร้าง work order, assign ช่าง, cancel, จัดการ master data |
| **Maintenance Auditor** | ผู้ตรวจสอบ | อ่านทุกอย่างและรายงาน, export — **แก้ไขอะไรไม่ได้** |

Role ถูกสร้างอัตโนมัติเมื่อ DocType ถูก sync (Frappe สร้าง role ที่อ้างถึงในตาราง permission) และเราสร้างซ้ำแบบ idempotent ใน [`../factory_training/setup/install.py`](../factory_training/setup/install.py) → `ensure_roles()` เพื่อความชัดเจน

> หมายเหตุ: ชื่อ “Maintenance User” / “Maintenance Manager” มีอยู่ใน ERPNext ด้วย (module Maintenance) ระบบนี้ไม่ใช้ ERPNext จึงไม่มีผล แต่ถ้าวันหนึ่งติดตั้งร่วมกัน role จะถูกใช้ร่วมกัน ต้องตรวจสิทธิ์ให้ดี

ผู้ใช้สำหรับฝึก (สร้างด้วย `create_training_users`, password `Train#Factory2026`):

| User | Role | หมายเหตุ |
|---|---|---|
| ft.operator1@example.com | Maintenance User | |
| ft.operator2@example.com | Maintenance User | มี User Permission: Factory Location = `Plant B - Press Shop` |
| ft.tech1@example.com, ft.tech2@example.com | Maintenance Technician | |
| ft.manager@example.com | Maintenance Manager | |
| ft.auditor@example.com | Maintenance Auditor | |

---

## 3. Permission Matrix (จาก DocType JSON จริง)

ย่อ: R = read, W = write, C = create, D = delete, S = submit, Ca = cancel, A = amend, Rp = report, E = export, P = print, Em = email, Sh = share
System Manager มีสิทธิ์เต็มทุก DocType (ไม่แสดงในตาราง)

### 3.1 Master data: Machine, Machine Category, Factory Location

ไฟล์: `doctype/machine/machine.json`, `doctype/machine_category/machine_category.json`, `doctype/factory_location/factory_location.json` (ทั้ง 3 ตัวเหมือนกัน)

| Role | Permlevel | R | W | C | D | Rp | E | P | Em | Sh |
|---|---|---|---|---|---|---|---|---|---|---|
| Maintenance Manager | 0 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| Maintenance Technician | 0 | ✔ | | | | | | | | |
| Maintenance User | 0 | ✔ | | | | | | | | |
| Maintenance Auditor | 0 | ✔ | | | | ✔ | ✔ | ✔ | | |

### 3.2 Spare Part

| Role | Permlevel | R | W | C | D | Rp | E | P | Em | Sh |
|---|---|---|---|---|---|---|---|---|---|---|
| Maintenance Manager | 0 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| Maintenance Technician | 0 | ✔ | | | | | | | | |
| Maintenance Auditor | 0 | ✔ | | | | ✔ | ✔ | ✔ | | |
| Maintenance User | — | ไม่มีสิทธิ์ (operator ไม่ต้องรู้ราคาอะไหล่) | | | | | | | | |

### 3.3 Maintenance Request (submittable)

| Role | Permlevel | R | W | C | D | S | Ca | A | Rp | E | P | Em | Sh | If Owner |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Maintenance Manager | 0 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | |
| Maintenance Manager | 1 | ✔ | ✔ | | | | | | | | | | | |
| Maintenance User | 0 | ✔ | ✔ | ✔ | ✔ | | | | ✔ | | ✔ | ✔ | | **✔** |
| Maintenance User | 1 | ✔ | | | | | | | | | | | | |
| Maintenance Technician | 0 | ✔ | | | | | | | ✔ | | ✔ | | | |
| Maintenance Technician | 1 | ✔ | | | | | | | | | | | | |
| Maintenance Auditor | 0 | ✔ | | | | | | | ✔ | ✔ | ✔ | | | |
| Maintenance Auditor | 1 | ✔ | | | | | | | | | | | | |

- field permlevel 1: `review_comment` → แก้ได้เฉพาะ Manager, ทุก role อ่านได้ (operator เห็นเหตุผลที่ถูก reject)
- read-only fields (server เป็นคนตั้ง): `request_number`, `machine_name`, `status`, `requested_by`, `reviewed_by`, `reviewed_date`, `amended_from`
- Maintenance User **ไม่มี submit** → approve/reject ไม่ได้ ส่วน “Send for Review” (Draft → Open) ไม่ใช่การ submit จึงทำได้ (ดู [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md))

### 3.4 Maintenance Work Order (submittable)

| Role | Permlevel | R | W | C | D | S | Ca | A | Rp | E | P | Em | Sh |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Maintenance Manager | 0 | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| Maintenance Manager | 1 | ✔ | ✔ | | | | | | | | | | |
| Maintenance Technician | 0 | ✔* | ✔* | | | ✔* | | | ✔ | | ✔ | | |
| Maintenance Technician | 1 | ✔ | | | | | | | | | | | |
| Maintenance Auditor | 0 | ✔ | | | | | | | ✔ | ✔ | ✔ | | |
| Maintenance Auditor | 1 | ✔ | | | | | | | | | | | |
| Maintenance User | — | ไม่มีสิทธิ์ | | | | | | | | | | | |

\* เฉพาะ work order ที่ `assigned_technician` = ตัวเอง (hook ในหัวข้อ 8)

- field permlevel 1 (Manager แก้ได้คนเดียว): `maintenance_request`, `machine`, `maintenance_type`, `assigned_technician`, `planned_start_date`, `planned_end_date`, `work_description`, `labor_rate`, `cancellation_reason`
- ช่างแก้ได้ (permlevel 0): `actual_start_date`, `actual_end_date`, `findings`, `solution`, `parts`, `labor_hours`
- read-only (server คำนวณ): `work_order_number`, `machine_name`, `technician_name`, `status`, `total_labor_cost`, `total_parts_cost`, `total_cost`, และใน child table: `part_name`, `unit_of_measure`, `unit_cost`, `amount`
- ช่างมี **submit** เพราะ workflow action “Complete” คือการ submit — แต่ controller กันไม่ให้ submit ข้ามขั้น (ดู [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md))

### 3.5 Maintenance Settings (Single) และ Child table

| DocType | Role | สิทธิ์ |
|---|---|---|
| Maintenance Settings | System Manager | R W C P Em Sh |
| Maintenance Settings | Maintenance Manager | R W C P Em |
| Maintenance Work Order Part (child) | — | ไม่มีตาราง permission ของตัวเอง: ใช้สิทธิ์ของ parent (`Document.get_permissions()` คืน permission ของ `parenttype`) |

### 3.6 Reports

| Report | ชนิด | Roles |
|---|---|---|
| Maintenance Request Summary | Query Report | Manager, Auditor, System Manager |
| Work Order Status Report | Script Report | Manager, Auditor, Technician, System Manager |
| Machine Maintenance History | Script Report | Manager, Auditor, Technician, System Manager |
| Maintenance Cost by Machine | Script Report | Manager, Auditor, System Manager |
| Technician Workload Report | Script Report | Manager, Auditor, System Manager |

ผู้ใช้ต้องมี role ในรายการของ report **และ** มีสิทธิ์ `report` บน `ref_doctype` ของ report นั้น

---

## 4. Role Permissions และ Role Permission Manager

**Role Permission** = ตาราง “role × DocType × ประเภทสิทธิ์” เป็นชั้นแรกที่ Frappe ตรวจ ทุก request ที่อ่าน/เขียนเอกสารผ่าน ORM หรือ REST API

แหล่งที่มา 2 แบบ:

1. **ใน DocType JSON** (`permissions` array) — เป็นค่า default ที่มากับ app, อยู่ใน git, review ได้ ✔ (วิธีที่เราใช้)
2. **Role Permission Manager** (Desk: `/app/permission-manager`) — admin แก้บน site ได้ เก็บเป็น `Custom DocPerm` และ **override** ค่าใน JSON สำหรับ DocType นั้นทั้งตาราง

ทำไมเราตั้งใน JSON: สิทธิ์เป็นส่วนหนึ่งของ design ของระบบ ต้องเหมือนกันทุก site (dev/test/production) และต้องผ่าน code review ใช้ Role Permission Manager เพื่อ *ดู* และ *ทดลอง* ได้ แต่ถ้าจะเปลี่ยนจริงให้แก้ JSON (ใน developer mode กด save DocType แล้ว Frappe เขียน JSON ให้) แล้ว commit

ประเภทสิทธิ์ที่ควรรู้: `read`, `write`, `create`, `delete`, `submit` (docstatus 0→1), `cancel` (1→2), `amend` (สร้างฉบับแก้ไขจากเอกสารที่ cancel), `report`, `export`, `import`, `print`, `email`, `share`

---

## 5. If Owner

แถว permission ของ Maintenance User บน Maintenance Request มี `if_owner: 1` แปลว่า “สิทธิ์ในแถวนี้ใช้ได้เฉพาะเอกสารที่ `owner` = ตัวเอง”

ผลที่ได้ (ทดสอบใน `test_permissions.py` → `test_operator_reads_only_own_requests`):

- `frappe.get_list("Maintenance Request")` ของ operator คืนเฉพาะ request ที่ตัวเองสร้าง
- เปิด request ของคนอื่นด้วยชื่อตรง ๆ → `PermissionError`

ข้อจำกัดที่ต้องเข้าใจ: If Owner ดูที่ field `owner` (คนสร้างเอกสาร) ไม่ใช่ `requested_by`
ถ้า Manager สร้าง request แทน operator (ตั้ง `requested_by` = operator) — operator คนนั้น**จะไม่เห็น** request เพราะ owner คือ manager
ถ้าธุรกิจต้องการให้เห็น ให้เพิ่ม `permission_query_conditions` + `has_permission` สำหรับ Maintenance Request ตามแบบในหัวข้อ 8 (เป็นแบบฝึกหัดต่อยอดที่ดี)

`requested_by` ถูกตั้งโดย server เสมอ (`MaintenanceRequest.set_requested_by()` ใน `before_insert`): operator ส่งค่าอื่นมาก็ถูกเขียนทับเป็นตัวเอง มีเฉพาะ Manager ที่ระบุคนอื่นได้ — ทดสอบใน `test_requested_by_is_always_the_current_user` และ `test_manager_may_request_on_behalf_of_an_operator`

---

## 6. Permlevel (Field-level permission)

แต่ละ field มี `permlevel` (0–9, ค่าเริ่มต้น 0) และแต่ละแถว permission ระบุว่าให้สิทธิ์ที่ permlevel ไหน
role ที่มีแถว “permlevel 1: read” แต่ไม่มี “permlevel 1: write” จะ **เห็น** field นั้นแต่ **แก้ไม่ได้**

### พฤติกรรมสำคัญ: reset แบบเงียบ ๆ

เมื่อผู้ใช้ส่งค่าใหม่ให้ field ที่ตัวเองไม่มีสิทธิ์เขียน Frappe **ไม่ throw error** — มันคืนค่าเดิมจาก DB ให้ field นั้นแล้ว save ส่วนที่เหลือตามปกติ
ดู `Document.validate_higher_perm_levels()` และ `reset_values_if_no_permlevel_access()` ใน `frappe/model/document.py`

ทดสอบใน `test_permissions.py` → `test_technician_cannot_change_manager_fields`:

```python
with self.set_user(self.technician):
    doc = frappe.get_doc(MAINTENANCE_WORK_ORDER, work_order.name)
    doc.labor_rate = 1                              # permlevel 1 → ถูก reset
    doc.assigned_technician = self.other_technician  # permlevel 1 → ถูก reset
    doc.findings = "Technician may write this."      # permlevel 0 → บันทึกได้
    doc.save()
```

ข้อดี: ปลอดภัยโดยไม่ต้องเขียนโค้ด / ข้อเสีย: ผู้ใช้ไม่รู้ว่าค่าถูกทิ้ง
ดังนั้นใน **service** ที่ action หลักคือการแก้ field permlevel สูง เราตรวจเองแล้ว throw ให้ชัดเจน:

```python
# services/maintenance_service.py → assign_technician()
if not work_order.has_permlevel_access_to("assigned_technician", permission_type="write"):
    frappe.throw(_("Only a Maintenance Manager can assign technicians."), frappe.PermissionError)
```

### read_only ≠ security

`read_only: 1` ใน DocType JSON แค่ทำให้ช่องใน **form** แก้ไม่ได้ — REST API ยังรับค่าได้!
field ที่ server ต้องเป็นคนตั้ง (`requested_by`, `reviewed_by`, `reviewed_date`, `status`, `unit_cost`, `total_*`) จึงต้องถูก **เขียนทับใน controller เสมอ**:

| Field | ตั้งโดย |
|---|---|
| `requested_by` | `MaintenanceRequest.before_insert()` → `set_requested_by()` |
| `reviewed_by`, `reviewed_date` | `MaintenanceRequest.before_submit()` |
| `status` (ตอนสร้าง) | `before_insert()` ของทั้ง 2 DocType → `Draft` เสมอ |
| `unit_cost` ของแถวใหม่ | `set_unit_costs_from_master()` (ราคาจาก Spare Part) |
| `amount`, `total_*` | `calculate_maintenance_cost()` |

---

## 7. User Permissions

**User Permission** จำกัดผู้ใช้ให้เห็นเฉพาะเอกสารที่ field Link ชี้ไปยังค่าที่อนุญาต

Sample data: `ft.operator2` มี User Permission `allow = Factory Location`, `for_value = Plant B - Press Shop`, `apply_to_all_doctypes = 1`
→ ทุก DocType ที่มี Link ไป `Factory Location` (ในระบบนี้คือ **Machine**) จะถูกกรอง

ผลจริงจาก REST API:

```json
{"data":[{"name":"CMP-001","location":"Plant B - Press Shop"},{"name":"PRS-001","location":"Plant B - Press Shop"},{"name":"PRS-002","location":"Plant B - Press Shop"}]}
```

(operator คนอื่นเห็นทั้ง 8 เครื่อง) — ทดสอบใน `TestUserPermissions.test_user_permission_restricts_machines_by_location`

วิธีตั้งค่าใน Desk: `/app/user-permission/new` → User, Allow (DocType), For Value, Apply To All DocTypes (หรือเลือก DocType เฉพาะ)

ข้อควรรู้:

- กรองเฉพาะ DocType ที่มี Link field ไปยัง DocType ที่ถูกจำกัด *โดยตรง* — Maintenance Request link ไป Machine ไม่ใช่ Location จึง **ไม่ถูกกรอง** ด้วย User Permission นี้
- Link field ในฟอร์มก็ถูกกรองด้วย (dropdown Machine ของ operator2 แสดงแค่เครื่องใน Plant B) — แต่นั่นคือ **UI** เท่านั้น
- **ช่องโหว่จริงข้อที่สองที่เราเจอ:** operator2 เรียก API สร้าง request ให้ `CNC-002` (Plant A) ได้สำเร็จ เพราะ request ไม่มี link ตรงไป Factory Location
  แก้ใน `MaintenanceRequest.validate_machine()`: `if not frappe.has_permission(MACHINE, "read", self.machine): frappe.throw(..., frappe.PermissionError)`
  — `has_permission` บน Machine ใช้ User Permission ผ่าน field `location` ของ Machine จึงบังคับกฎที่ server
  regression test: `TestUserPermissions.test_user_permission_also_applies_when_reporting_a_machine_through_the_api`
  (ลบ fix ออกชั่วคราวแล้ว test ล้มด้วย `PermissionError not raised` — ยืนยันว่า test จับ bug ได้จริง)
- Role Permission ต้องอนุญาตก่อน User Permission ถึงจะมีผล (User Permission *จำกัดเพิ่ม* ไม่ได้ *ให้เพิ่ม*)

---

## 8. has_permission + permission_query_conditions hooks

### ปัญหา

Role Permission ตอบได้ว่า “Maintenance Technician อ่าน Work Order ได้ไหม” แต่ตอบไม่ได้ว่า “ช่าง **คนนี้** อ่าน work order **ใบนี้** ได้ไหม” เราต้องการกฎ: *ช่างเห็นเฉพาะงานที่ assign ให้ตัวเอง*

### วิธีแก้: 2 hooks ใน `hooks.py`

```python
permission_query_conditions = {
    "Maintenance Work Order": "factory_training.maintenance_management.permissions.work_order_query_conditions",
}
has_permission = {
    "Maintenance Work Order": "factory_training.maintenance_management.permissions.has_work_order_permission",
}
```

โค้ด: [`../factory_training/maintenance_management/permissions.py`](../factory_training/maintenance_management/permissions.py)

| Hook | ถูกเรียกเมื่อ | คืนค่า |
|---|---|---|
| `permission_query_conditions(user, doctype)` | **List**: `frappe.get_list`, list view, `GET /api/resource/...`, `frappe.qb.get_query(..., ignore_permissions=False)` (reports, dashboard) | SQL condition (string) หรือ `""` ถ้าไม่จำกัด (v16 รองรับ pypika term ด้วย) |
| `has_permission(doc, ptype, user, debug)` | **เอกสารเดียว**: เปิดฟอร์ม, `doc.check_permission()`, `frappe.has_permission(doctype, ptype, doc)`, GET/PUT/DELETE เอกสาร | `True` = ไม่มีข้อจำกัดเพิ่ม, `False` = ปฏิเสธ |

**ทำไมต้องมีทั้งสอง?**
- ไม่มี query condition → ช่างเห็นรายการงานของทุกคนใน list (ข้อมูลรั่ว)
- ไม่มี has_permission → ช่างเปิดงานของคนอื่นได้ถ้ารู้ชื่อ (`MWO-2026-00004` เดาง่าย) และแก้ไขได้ด้วย

```python
def work_order_query_conditions(user=None, doctype=None) -> str:
    user = user or frappe.session.user
    if is_restricted_technician(user):
        # Always escape values that you put into SQL.
        return f"`tab{MAINTENANCE_WORK_ORDER}`.`assigned_technician` = {frappe.db.escape(user)}"
    return ""
```

`is_restricted_technician()` คืน True เฉพาะคนที่มี role Technician แต่ไม่มี Manager / Auditor / System Manager (และไม่ใช่ Administrator)

### Gotcha 1: ใน v16 การคืน `None` = ปฏิเสธ

`frappe/permissions.py` → `has_controller_permissions()`:

```python
for method in reversed(methods):
    controller_permission = frappe.call(method, doc=doc, ptype=ptype, user=user, debug=debug)
    if not controller_permission:
        return bool(controller_permission)
return True
```

`not None` เป็น True → **ถูกปฏิเสธ** hook ทำได้แค่ *ปฏิเสธ* ไม่สามารถ *ให้สิทธิ์เพิ่ม* เกิน Role Permission ได้ และต้อง `return True` อย่างชัดเจนเมื่อกฎไม่เกี่ยว — ถ้าลืม `return True` ที่ท้ายฟังก์ชัน Manager จะเปิด work order ไม่ได้เลย

### Gotcha 2 (ช่องโหว่จริงที่เราเจอ): ห้ามตัดสินจากค่าใน memory

เวอร์ชันแรกของ hook เขียนแบบนี้:

```python
# ❌ เวอร์ชันแรก (มีช่องโหว่)
def has_work_order_permission(doc, ptype=None, user=None, debug=False) -> bool:
    if is_restricted_technician(user):
        return doc.assigned_technician == (user or frappe.session.user)
    return True
```

ดูเหมือนถูก แต่ `doc` ที่ส่งเข้ามาอาจมาจาก **client** — Desk form save (`frappe.desk.form.save.savedocs`) และ `frappe.client.save` สร้าง document จาก JSON ที่ browser ส่งมา **แล้วค่อย** ตรวจสิทธิ์:

```python
# frappe/desk/form/save.py
def savedocs(doc: str, action: str):
    doc = frappe.get_doc(json.loads(doc))   # ← ค่าทุก field มาจาก client
    ...
```

ช่าง B จึงส่ง `{"name": "<งานของช่าง A>", "assigned_technician": "<B>", "findings": "..."}` ได้:
1. hook เห็น `doc.assigned_technician == B` → อนุญาต ✅ (ผิด!)
2. Frappe reset `assigned_technician` กลับเป็น A เพราะเป็น permlevel 1 — แต่
3. `findings` และ field อื่นของช่าง B **ถูกบันทึกลงงานของช่าง A**

(REST v1/v2 `update_doc` ตรวจ `check_permission("write")` **ก่อน** `doc.update(data)` จึงไม่โดน — แต่ช่องทาง savedocs โดน)

เราพบปัญหานี้เพราะ test `test_technician_cannot_change_manager_fields` พัง แล้วแก้ให้ตัดสินจากค่าที่ **เก็บใน DB**:

```python
# ✅ เวอร์ชันที่แก้แล้ว (permissions.py)
def has_work_order_permission(doc, ptype=None, user=None, debug=False) -> bool:
    user = user or frappe.session.user
    if not is_restricted_technician(user):
        return True
    if doc.is_new():
        return doc.assigned_technician == user  # technicians cannot create anyway
    return doc.get_db_value("assigned_technician") == user
```

และเพิ่ม regression test `test_technician_cannot_take_over_a_work_order_by_sending_their_own_name` (ใน `tests/test_permissions.py`) ซึ่งจำลอง savedocs ด้วย `frappe.get_doc(theirs.as_dict())` เราพิสูจน์ว่า test นี้จับบั๊กได้จริง โดยใส่โค้ดเก่ากลับชั่วคราว → test **FAIL** (`PermissionError not raised`) → ใส่โค้ดใหม่ → PASS

**บทเรียน:** ทุกค่าที่ใช้ตัดสินสิทธิ์ต้องมาจากแหล่งที่ผู้ใช้แก้ไม่ได้ (DB, session) — ไม่ใช่จาก payload

---

## 9. API Security

| หัวข้อ | สิ่งที่เราทำ | ไฟล์ |
|---|---|---|
| Whitelist | มีเฉพาะฟังก์ชันที่ติด `@frappe.whitelist()` ที่เรียกผ่าน HTTP ได้ ฟังก์ชันใน `services/` ไม่ได้ whitelist (เรียกจาก HTTP ไม่ได้) | `factory_training/api/*.py` |
| `allow_guest` | ไม่ใช้เลย — Guest ได้ 403 (`test_guest_cannot_call_business_apis`) | |
| HTTP method | `methods=["POST"]` สำหรับ action, `["GET"]` สำหรับอ่าน — เรียก approve ด้วย GET ได้ 403 (`test_http_methods_are_restricted`) | |
| Type hints | Frappe ตรวจ parameter ตาม type hint → `FrappeTypeError` (`test_wrong_parameter_types_are_rejected`) | `frappe/utils/typing_validations.py` |
| Input shape | `_parse_parts()` ตรวจรูปแบบ `parts` (list ของ object ที่มี `spare_part`, `quantity` เป็นตัวเลข) | `api/maintenance_work_order.py` |
| Action permission | service ตรวจ `check_permission(ptype)` **ก่อน** idempotency shortcut | `services/maintenance_service.py` → `_get_for_action()` |
| ไม่เชื่อค่าจาก client | `requested_by`, `reviewed_by`, `status`, `unit_cost` ตั้งโดย server | controllers |
| Segregation of duties | Manager approve request ที่ตัวเองสร้างไม่ได้ (workflow `allow_self_approval: 0`) และไม่มีใคร review request ที่ตัวเองเป็น `requested_by` (controller) | `fixtures/workflow.json`, `maintenance_request.py` |
| SQL | ใช้ Query Builder / ORM; ค่าที่ต้องใส่ใน SQL string ต้อง `frappe.db.escape()` | `permissions.py` |
| ข้อมูลที่ส่งกลับ | response มี key คงที่ (`_responses.py`) ไม่ dump ทั้งเอกสาร | |
| Field ที่อ่านไม่ได้ | `apply_workflow()` คืน `copy_with_fieldlevel_read_permissions()` (ตัด field ที่ไม่มีสิทธิ์อ่าน) | Frappe |
| Endpoint สำหรับ frontend | `get_technicians` คืนแค่ `name`, `full_name` ของช่าง และต้องมีสิทธิ์ create work order — แทนการให้ Manager อ่าน DocType User ทั้งหมด | `api/maintenance_work_order.py` |

**ตัวอย่างการตรวจสิทธิ์ใน whitelisted function ที่เขียนใหม่:**

```python
@frappe.whitelist(methods=["GET"])
def get_something(machine: str) -> dict:
    # 1) สิทธิ์ระดับ DocType/เอกสาร — throw=True ให้ Frappe ตอบ 403 เอง
    frappe.has_permission("Machine", "read", machine, throw=True)
    # 2) ใช้ query ที่ apply permission ของ user
    rows = frappe.get_list("Maintenance Work Order", filters={"machine": machine}, fields=["name", "status"])
    return {"machine": machine, "work_orders": rows}
```

❌ ผิดบ่อย: ใช้ `frappe.get_all()` หรือ `frappe.qb.from_(...)` ใน API ที่ผู้ใช้เรียก — ทั้งสองแบบ **ไม่ตรวจ permission** (ใช้ได้ใน system code เช่น scheduler)

---

## 10. Reports กับ Permission

| | Query Report | Script Report |
|---|---|---|
| ใครเข้าถึงได้ | role ใน report + สิทธิ์ `report` บน ref DocType | เหมือนกัน |
| กรองแถวตามสิทธิ์ | **ไม่** — SQL ดิบ ไม่ใช้ Role/User Permission หรือ `permission_query_conditions` | ได้ ถ้า query ด้วย `frappe.qb.get_query(..., ignore_permissions=False)` หรือ `frappe.get_list` |

ดังนั้น `Maintenance Request Summary` (Query Report) ให้เฉพาะ role ที่เห็นทุก request ได้อยู่แล้ว (Manager, Auditor, System Manager) — operator/technician เรียกแล้วได้ `PermissionError` (`test_query_report_is_not_available_to_technicians`)
ส่วน `Work Order Status Report` (Script Report) ให้ technician ใช้ได้ เพราะ query apply permission → ช่างเห็นเฉพาะงานตัวเอง (`test_work_order_status_report_respects_row_level_permissions`)

---

## 11. ignore_permissions — เมื่อไรถูก เมื่อไรผิด

`doc.flags.ignore_permissions = True` / `doc.insert(ignore_permissions=True)` ข้ามการตรวจสิทธิ์ทั้งหมด — ใช้ได้เฉพาะเมื่อ **ระบบ** เป็นผู้กระทำ อันเป็นผลของ action ที่ผู้ใช้ได้รับอนุญาตแล้ว

✔ **ถูก** — `Machine._save_as_system()`:

```python
def _save_as_system(self):
    # The user who completes a work order (a technician) has no write permission on
    # Machine — and should not have it. The *system* updates the machine as a consequence
    # of a permitted action, so permissions are skipped deliberately and only here.
    # validate() still runs, so the machine's own rules are still enforced.
    self.flags.ignore_permissions = True
    self.save()
```

ช่างได้รับอนุญาตให้ complete งาน → ระบบอัปเดต `last_maintenance_date` ของเครื่องให้ ช่างไม่ได้สิทธิ์แก้ Machine เอง และ `validate()` ของ Machine ยังทำงาน

✔ ถูก: setup/install, sample data, scheduler job (ไม่มีผู้ใช้จริง), การสร้าง Notification Log (record ของระบบ)

❌ **ผิด**:
- ใส่ `ignore_permissions=True` ใน API เพื่อ “แก้ error PermissionError ให้หายไป” — นี่คือการปิดระบบรักษาความปลอดภัย
- ใช้ `ignore_permissions` กับ document ที่ข้อมูลมาจาก client โดยตรง
- `frappe.db.set_value()` เพื่อหลบ permission — ข้ามทั้ง permission **และ** validation

กฎ: ถ้าต้องใช้ ให้เขียน comment อธิบายเหตุผลทุกครั้ง และให้มี test ยืนยันว่าผู้ใช้ทั่วไปยังทำ action นั้นตรง ๆ ไม่ได้

---

## 12. วิธี debug permission

1. **ดูเหตุผลจาก Frappe**:

```python
# bench --site factory-training.localhost console
frappe.set_user("ft.tech2@example.com")
frappe.has_permission("Maintenance Work Order", "write", "MWO-2026-00004", debug=True)
# False
frappe.local.permission_debug_log   # เหตุผลทีละขั้น (role, if_owner, user permission, hook, share)
frappe.set_user("Administrator")
```

ผลจริง (ตัดบางบรรทัด):

```text
Controller permission check from factory_training.maintenance_management.permissions.has_work_order_permission: False
Not allowed via controller permission check
Permission check failed from role permission system. Check if user's role grant them permission to the document.
User <strong>ft.tech2@example.com</strong> does not have access to this document: Maintenance Work Order - MWO-2026-00004
Checking if document/doctype is explicitly shared with user
Document is shared with user for write? False
```

2. **Permission Inspector** (Desk: `/app/permission-inspector`) — เลือก DocType, เอกสาร, user, ประเภทสิทธิ์ แล้วดู debug log แบบเดียวกันบนหน้าจอ
3. **Role Permission Manager** (`/app/permission-manager`) — ดูตาราง role × สิทธิ์ ของ DocType (ระวัง: กด save ที่นี่ = สร้าง Custom DocPerm บน site)
4. ตรวจ list query ที่ถูกสร้าง: `frappe.get_list("Maintenance Work Order", fields=["name"], run=0)` คืน query object (ยังไม่รัน) — `print()` ออกมาเป็น SQL ให้เห็นเงื่อนไขที่ hook เติม เช่น ของ ft.tech2:

   ```sql
   SELECT `name` FROM `tabMaintenance Work Order`
   WHERE (`tabMaintenance Work Order`.`assigned_technician` = 'ft.tech2@example.com')
   ORDER BY `creation` DESC
   ```
5. ข้อความ error ใน response: `_server_messages` / `_error_message` บอกว่าขาดสิทธิ์อะไร เช่น
   `"You need the 'write' permission on Maintenance Work Order MWO-2026-00004 to perform this action."` + `"Not allowed via controller permission check"` = ถูก hook ของเราปฏิเสธ
6. role ถูก cache: หลังเพิ่ม role ให้ user แล้วยังไม่เห็นผล ให้ logout/login หรือ `bench --site <site> clear-cache`

---

## 13. Checklist

ก่อนเปิด Pull Request ที่แตะเรื่องสิทธิ์:

- [ ] กำหนดสิทธิ์ใน DocType JSON (ไม่ใช่แค่ใน Role Permission Manager บน site)
- [ ] ทุก role ได้ **เท่าที่จำเป็น** (Auditor ไม่มี write, User ไม่เห็นราคาอะไหล่)
- [ ] field ที่ต้องจำกัดผู้แก้ → permlevel 1 + แถว permission permlevel 1
- [ ] field ที่ server ต้องตั้งค่า → เขียนทับใน controller (อย่าพึ่ง `read_only`)
- [ ] กฎระดับแถว → ทั้ง `has_permission` **และ** `permission_query_conditions`
- [ ] hook คืน `True` เมื่อกฎไม่เกี่ยว และตัดสินจากค่าใน DB
- [ ] whitelisted function ตรวจสิทธิ์ด้วย `frappe.has_permission(..., throw=True)` / `doc.check_permission()` และใช้ query ที่ apply permission
- [ ] ไม่มี `allow_guest=True` โดยไม่จำเป็น, action ใช้ `methods=["POST"]`
- [ ] `ignore_permissions` มี comment อธิบาย และใช้เฉพาะ system action
- [ ] Query Report ให้เฉพาะ role ที่เห็นทุกแถวได้
- [ ] มี test ที่รันเป็น **ผู้ใช้จริง** (ไม่ใช่ Administrator) ทั้งกรณีได้และไม่ได้สิทธิ์ (ดู [TESTING_GUIDE.md](TESTING_GUIDE.md))
