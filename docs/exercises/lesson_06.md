# Lesson 06: Permission and Security

> ระยะเวลาโดยประมาณ: 6–7 ชั่วโมง · ต้องผ่านก่อน: [Lesson 05](lesson_05.md)
> อ่านประกอบ: [PERMISSION_GUIDE.md](../PERMISSION_GUIDE.md)

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ คุณจะสามารถ:

1. อธิบาย "ชั้น" ของการตรวจสิทธิ์ใน Frappe: Role → Role Permission → If Owner → permlevel → User Permission → permission hooks
2. อ่านและแก้ permission matrix ของ DocType ได้ทั้งใน JSON และใน **Role Permission Manager**
3. ใช้ **User Permissions** จำกัดข้อมูลตามค่า Link (เช่น โรงงาน/สถานที่)
4. เขียน `has_permission` และ `permission_query_conditions` hooks ที่ถูกต้อง และรู้ว่าทำไมต้องมีทั้งคู่
5. ระบุช่องโหว่ API ที่พบบ่อย (เชื่อข้อมูลจาก client, ใช้ `get_all`, ไม่จำกัด method, `ignore_permissions` ผิดที่)
6. อธิบายบั๊กด้านความปลอดภัยจริงที่พบระหว่างสร้างแอปนี้ และวิธีป้องกันด้วย regression test

---

## 2. แนวคิด (Concepts)

### 2.1 หลักการ: ความปลอดภัยต้องอยู่ฝั่ง server

การซ่อนปุ่มในหน้าจอ **ไม่ใช่** ความปลอดภัย ผู้ใช้ทุกคนที่ login ได้สามารถเปิด DevTools หรือใช้ curl
เรียก `/api/resource/...`, `/api/method/...`, `frappe.client.save` ได้โดยตรง
ดังนั้นคำถามที่ต้องตอบเสมอคือ **"ถ้าผู้ใช้คนนี้เรียก API ตรง ๆ ด้วยข้อมูลอะไรก็ได้ ระบบยังถูกต้องไหม?"**

### 2.2 ชั้นของการตรวจสิทธิ์

```mermaid
flowchart TB
    R[1. Role<br/>ผู้ใช้มี role อะไร] --> RP[2. Role Permission DocPerm<br/>role นี้ทำอะไรกับ DocType นี้ได้<br/>read/write/create/delete/submit/cancel/...]
    RP --> IO[3. If Owner<br/>จำกัดเฉพาะเอกสารที่ตัวเองสร้าง]
    IO --> UP[4. User Permission<br/>จำกัดตามค่า Link เช่น Factory Location = Plant B]
    UP --> HK[5. Hooks ของ app<br/>has_permission + permission_query_conditions]
    HK --> PL[6. permlevel<br/>field ไหนอ่าน/แก้ได้]
    PL --> CT[7. Controller / Service<br/>กฎธุรกิจ: ใครอนุมัติตัวเองไม่ได้, status ต้องถูก]
```

ทุกชั้น "ลด" สิทธิ์ลงเรื่อย ๆ ไม่มีชั้นไหนเพิ่มสิทธิ์ที่ Role Permission ไม่ได้ให้
(hook `has_permission` ใน v16 ก็ **ปฏิเสธได้อย่างเดียว** — ดู 2.6)

### 2.3 Roles ของแอป

| Role | ใครใช้ | สร้างที่ไหน |
|---|---|---|
| Maintenance User | พนักงานแจ้งปัญหา | ประกาศใน `constants.Role`, สร้างโดย `setup/install.py::ensure_roles()` |
| Maintenance Technician | ช่าง | 〃 |
| Maintenance Manager | หัวหน้างานซ่อม | 〃 |
| Maintenance Auditor | ผู้ตรวจสอบ (อ่านอย่างเดียว) | 〃 |
| System Manager / Administrator | ผู้ดูแลระบบ | Frappe core |

> หมายเหตุ: ชื่อ "Maintenance User" / "Maintenance Manager" ซ้ำกับ role ของ ERPNext
> แอปนี้ไม่ใช้ ERPNext จึงไม่มีผล แต่ถ้าติดตั้งร่วมกัน role จะถูกใช้ร่วมกันสองแอป

### 2.4 Permission matrix (จาก DocType JSON จริง)

อักษร: R=read W=write C=create D=delete S=submit X=cancel A=amend Rp=report E=export P=print

| DocType | Maintenance User | Technician | Manager | Auditor |
|---|---|---|---|---|
| Machine, Machine Category, Factory Location | R | R | R W C D Rp E P | R Rp E P |
| Spare Part | — | R | R W C D Rp E P | R Rp E P |
| Maintenance Request (level 0) | R W C D Rp P **If Owner** | R Rp P | R W C D S X A Rp E P | R Rp E P |
| Maintenance Request (level 1: `review_comment`) | R | R | R W | R |
| Maintenance Work Order (level 0) | — | R W **S** Rp P (+ hook: เฉพาะที่ assign) | R W C D S X A Rp E P | R Rp E P |
| Maintenance Work Order (level 1: ฟิลด์วางแผน) | — | R | R W | R |
| Maintenance Settings | — | — | R W C P | — |

สิ่งที่ควรสังเกตและถามว่า "ทำไม":
- Technician มี **submit** บน Work Order — เพราะปุ่ม Complete ของ Workflow ทำ `doc.submit()` ในนามช่าง
  (ความเสี่ยงที่ตามมา: ช่างเรียก `submit()` ตรง ๆ โดยข้าม In Progress → controller กันไว้ด้วย `STATUS_DOCSTATUS`)
- Maintenance User **ไม่มี** submit บน Request — การส่ง review (Draft → Open) เป็นแค่ save (docstatus 0)
- Auditor ไม่มี write ที่ไหนเลย — read/report/export/print เท่านั้น

ดู/แก้ใน UI: Desk → **Role Permission Manager** (`/app/permission-manager`) เลือก DocType
การแก้ใน UI บน developer mode สำหรับ DocType มาตรฐานควรทำผ่าน DocType form แล้ว export ลง JSON
เพื่อให้สิทธิ์อยู่ใน git (การแก้ใน Role Permission Manager จะสร้าง `Custom DocPerm` บน site นั้นเท่านั้น)

### 2.5 If Owner, permlevel, User Permission

**If Owner** (`if_owner: 1` ในแถว DocPerm) — ผู้ใช้ทำสิทธิ์นั้นได้เฉพาะ document ที่ `owner` = ตัวเอง
Maintenance User จึงเห็นเฉพาะ request ที่ตัวเองสร้าง ข้อจำกัด: ใช้ field `owner` (คนสร้าง) ไม่ใช่ `requested_by`
— request ที่ manager สร้างแทน operator จึงไม่ปรากฏให้ operator เห็น (เป็นโจทย์ต่อยอดที่ดี)

**permlevel** — แต่ละ field มี `permlevel` (0–9) Role Permission แยกตามระดับ
ใน Work Order field วางแผนทั้งหมดอยู่ระดับ 1:
`maintenance_request, machine, maintenance_type, assigned_technician, planned_start_date, planned_end_date, work_description, labor_rate, cancellation_reason`
ช่างมี level 1 แค่ **read** — ถ้าช่างส่งค่าใหม่มา Frappe **คืนค่าเดิมให้เงียบ ๆ** ตอน save (`validate_higher_perm_levels()`)
ไม่ throw error นี่คือสิ่งที่ Workflow "Only Allow Edit For" ทำไม่ได้ เพราะ allow_edit มีผลแค่ใน UI ของ Desk

**User Permission** — "ผู้ใช้คนนี้เห็นได้เฉพาะเอกสารที่ link ไปยังค่านี้"
sample data ตั้ง `ft.operator2@example.com` → `Factory Location = Plant B - Press Shop` (`apply_to_all_doctypes: 1`)
ผล: ทุก DocType ที่มี Link field ไปยัง Factory Location (เช่น Machine) จะถูกกรอง

```python
frappe.set_user("ft.operator2@example.com")
frappe.get_list("Machine", pluck="name", order_by="name asc")
# ['CMP-001', 'PRS-001', 'PRS-002']      ← เฉพาะเครื่องใน Plant B
```

ข้อควรรู้ (ทดสอบจริงแล้ว): Maintenance Request ไม่มี field Link ไป Factory Location จึง **ไม่ถูกกรองโดย User Permission นี้โดยตรง**
- ในหน้าจอ: ช่อง Machine (dropdown/`search_link`) ของ operator2 แสดงเฉพาะ `CMP-001`, `PRS-001`, `PRS-002`
- ตอนเขียนบทเรียนนี้ เราลองเรียก API ตรง ๆ ด้วย `machine = "CNC-002"` (อยู่ Plant A) แล้ว **insert สำเร็จ** —
  เพราะ User Permission ตรวจเฉพาะ Link field ที่ชี้ไปยัง DocType ที่ถูกจำกัด (Factory Location) โดยตรง
  ไม่ได้ตามต่อไปที่ `Machine.location` → นี่คือช่องโหว่จริงข้อที่สองที่พบระหว่างพัฒนา

วิธีแก้ที่ใช้ในแอป: `MaintenanceRequest.validate_machine()` ตรวจว่าผู้ใช้ **อ่าน Machine ที่เลือกได้** ก่อนบันทึก

```python
# factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py
if not frappe.has_permission(MACHINE, "read", self.machine):
    frappe.throw(_("You are not permitted to report problems for machine {0}.")..., frappe.PermissionError)
```

`frappe.has_permission("Machine", "read", "CNC-002")` ใช้ User Permission ของ Machine (ผ่าน field `location`) จึงคืน `False`
สำหรับ operator2 → ตอนนี้ API ตอบ `PermissionError` (HTTP 403)
regression test: `test_user_permission_also_applies_when_reporting_a_machine_through_the_api` ใน
`maintenance_management/tests/test_permissions.py` (เราลบ fix ออกชั่วคราวแล้วยืนยันว่า test ล้มด้วย `PermissionError not raised`)

อีกทางเลือกหนึ่งคือเพิ่ม field `location` ใน Maintenance Request ที่ `fetch_from: machine.location` — User Permission
จะมีผลกับ DocType นี้ทั้งตอนสร้างและตอน list (ผู้ใช้จะเห็นเฉพาะ request ของ Plant ตัวเองด้วย) ดู Drill 6.3

### 2.6 Permission hooks ของ app

Role Permission ตอบได้แค่ "technician อ่าน Work Order ได้ไหม" แต่ตอบไม่ได้ว่า "technician **คนนี้** อ่าน work order **ใบนี้** ได้ไหม"
แอปจึงเพิ่ม 2 hooks ใน `hooks.py`:

```python
permission_query_conditions = {
    "Maintenance Work Order": "factory_training.maintenance_management.permissions.work_order_query_conditions",
}
has_permission = {
    "Maintenance Work Order": "factory_training.maintenance_management.permissions.has_work_order_permission",
}
```

| Hook | ถูกเรียกเมื่อ | ถ้าไม่มี |
|---|---|---|
| `permission_query_conditions` | query หลายแถว: `frappe.get_list`, List view, `GET /api/resource/...`, `qb.get_query(..., ignore_permissions=False)` | ช่างเห็นงานของคนอื่นใน list |
| `has_permission` | ตรวจ document เดียว: เปิด form, `doc.check_permission()`, save, submit, `GET /api/resource/X/<name>` | ช่างเปิดงานของคนอื่นได้ถ้ารู้ชื่อ (MWO-2026-00002 เดาง่าย) |

```python
# factory_training/maintenance_management/permissions.py
def work_order_query_conditions(user=None, doctype=None) -> str:
    user = user or frappe.session.user
    if is_restricted_technician(user):
        # Always escape values that you put into SQL.
        return f"`tab{MAINTENANCE_WORK_ORDER}`.`assigned_technician` = {frappe.db.escape(user)}"
    return ""
```

กฎสำคัญของ Frappe v16 (อ่านได้จาก `has_controller_permissions()` ใน `apps/frappe/frappe/permissions.py`):

```python
for method in reversed(methods):
    controller_permission = frappe.call(method, doc=doc, ptype=ptype, user=user, debug=debug)
    if not controller_permission:
        return bool(controller_permission)
return True
```

→ hook ที่คืน `None` (เช่นลืม `return`) = **ปฏิเสธ** ต้อง `return True` เมื่อกฎของเราไม่เกี่ยวข้อง

### 2.7 เรื่องจริง: บั๊กความปลอดภัยที่เราเจอระหว่างสร้างแอปนี้

เวอร์ชันแรกของ hook เขียนแบบนี้:

```python
def has_work_order_permission(doc, ptype=None, user=None, debug=False) -> bool:
    if is_restricted_technician(user):
        return doc.assigned_technician == (user or frappe.session.user)   # ❌
    return True
```

ดูเหมือนถูก แต่ `doc` คือ **object ในหน่วยความจำ** ซึ่งในบางเส้นทางสร้างจาก JSON ที่ browser ส่งมา
(Desk form save = `frappe.desk.form.save.savedocs`, และ `frappe.client.save` สร้าง document จาก JSON ก่อนแล้วจึงตรวจสิทธิ์)

```mermaid
sequenceDiagram
    participant T as Technician B (ไม่ได้รับมอบหมาย)
    participant F as Frappe (savedocs)
    participant H as has_permission hook (เวอร์ชันบั๊ก)
    participant P as validate_higher_perm_levels
    participant DB as Database
    T->>F: save {name: MWO-..-03, assigned_technician: "B", findings: "เขียนทับ"}
    F->>H: doc.assigned_technician == "B" ?
    H-->>F: True ✔ (เชื่อค่าที่ client ส่งมา)
    F->>P: permlevel 1: B ไม่มีสิทธิ์ → คืน assigned_technician เป็น "A"
    F->>DB: UPDATE findings = "เขียนทับ"  ← งานของช่าง A ถูกแก้!
```

ผลคือช่าง B แก้ findings ในงานของช่าง A ได้ — การ "คืนค่า permlevel" มาช่วยแค่ field ที่ถูกปลอม แต่ field อื่นถูกบันทึก
**วิธีแก้:** ตัดสินจากค่าที่ **เก็บอยู่ในฐานข้อมูล** ไม่ใช่ค่าที่ client ส่งมา

```python
def has_work_order_permission(doc, ptype=None, user=None, debug=False) -> bool:
    user = user or frappe.session.user
    if not is_restricted_technician(user):
        return True
    if doc.is_new():
        return doc.assigned_technician == user  # technicians cannot create anyway
    return doc.get_db_value("assigned_technician") == user        # ✔
```

และเพิ่ม **regression test** เพื่อไม่ให้บั๊กกลับมา (`tests/test_permissions.py`):

```python
def test_technician_cannot_take_over_a_work_order_by_sending_their_own_name(self):
    """Regression test: the permission hook must check the stored assignment."""
    theirs = self.make_started_work_order()  # assigned to self.technician
    with self.set_user(self.other_technician):
        # Simulates Desk's savedocs / frappe.client.save: the document comes from the client.
        doc = frappe.get_doc(theirs.as_dict())
        doc.assigned_technician = self.other_technician
        doc.findings = "Overwritten by another technician"
        with self.assertRaises(frappe.PermissionError):
            doc.save()
    self.assertIsNone(frappe.db.get_value(MAINTENANCE_WORK_ORDER, theirs.name, "findings"))
```

เราตรวจแล้วว่า test นี้ **fail กับโค้ดเวอร์ชันบั๊ก** (`AssertionError: PermissionError not raised`) และผ่านกับเวอร์ชันที่แก้
— test ที่ผ่านทั้งกับโค้ดผิดและโค้ดถูก ไม่ได้ป้องกันอะไร

บทเรียน: **อย่าเชื่อค่าใด ๆ ที่มาจาก client** แม้มันจะอยู่ใน object `doc` ที่ดูเหมือนมาจากฐานข้อมูล

### 2.8 Checklist ความปลอดภัยของ API

| ความเสี่ยง | ตัวอย่างการป้องกันในแอป |
|---|---|
| เรียกได้โดยไม่ login | ไม่มี `allow_guest=True` (test: `test_guest_cannot_call_business_apis`) |
| action ถูกเรียกด้วย GET | `methods=["POST"]` (test: `test_http_methods_are_restricted`) |
| ข้อมูลรั่วใน list | `get_list` / `qb.get_query(..., ignore_permissions=False)` แทน `get_all`/`qb.from_` |
| client ปลอมค่า field "ของระบบ" | server ตั้งเอง: `requested_by`, `reviewed_by`, `status` ตอนสร้าง, `unit_cost` จาก master |
| ข้าม workflow ด้วยการตั้ง `status` เอง | `STATUS_DOCSTATUS` + `ALLOWED_TRANSITIONS` ใน controller |
| อนุมัติงานของตัวเอง | `allow_self_approval: 0` ใน workflow + `validate_review_decision()` |
| `ignore_permissions` ใช้พร่ำเพรื่อ | ใช้เฉพาะผลข้างเคียงของระบบ: `Machine._save_as_system()`, Notification Log |
| SQL injection | `frappe.qb`, filters, `frappe.db.escape()` ใน query condition |
| Query Report เห็นทุกแถว | ให้ Query Report กับ role ที่ "เห็นทุกอย่าง" เท่านั้น (Manager/Auditor) |
| CSRF | frappe-ui ส่ง `X-Frappe-CSRF-Token` ให้; ระบบภายนอกใช้ API key |

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

- [`maintenance_management/permissions.py`](../../factory_training/maintenance_management/permissions.py) — hooks ทั้งสอง
- [`factory_training/hooks.py`](../../factory_training/hooks.py) — การลงทะเบียน hooks
- `permissions` ใน JSON ของแต่ละ DocType เช่น [`maintenance_work_order.json`](../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.json)
- [`maintenance_management/constants.py`](../../factory_training/maintenance_management/constants.py) — `Role`
- [`setup/install.py`](../../factory_training/setup/install.py) — `ensure_roles()`
- [`setup/sample_data.py`](../../factory_training/setup/sample_data.py) — training users + User Permission ของ operator2
- [`services/maintenance_service.py`](../../factory_training/maintenance_management/services/maintenance_service.py) — `_get_for_action()`, `has_permlevel_access_to()` ใน `assign_technician()`
- [`maintenance_management/tests/test_permissions.py`](../../factory_training/maintenance_management/tests/test_permissions.py)
- `apps/frappe/frappe/permissions.py` (ใน bench) — `has_permission`, `has_controller_permissions`

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

### ขั้นที่ 1 — ดู permission matrix ใน UI
login เป็น Administrator → `/app/permission-manager` → เลือก `Maintenance Work Order`
เทียบกับ `permissions` ใน JSON — หาแถว level 1 และ role ที่มี submit

### ขั้นที่ 2 — ทดสอบแต่ละชั้นด้วย console

```python
frappe.set_user("ft.operator1@example.com")
frappe.get_list("Maintenance Request", pluck="name")               # If Owner → เฉพาะของตัวเอง
frappe.has_permission("Maintenance Request", "read", "MR-2026-00003")   # False (ของ operator2)

frappe.set_user("ft.tech1@example.com")
frappe.get_list("Maintenance Work Order", pluck="name")            # query condition → เฉพาะที่ assign
frappe.has_permission("Maintenance Work Order", "read", "MWO-2026-00002")   # False (ของ tech2)

frappe.set_user("ft.auditor@example.com")
frappe.has_permission("Machine", "write", "CNC-001")                # False
frappe.set_user("Administrator")
```

**ผลลัพธ์ที่คาดหวัง:** ตรงตามคอมเมนต์ (ชื่อเอกสารอาจต่างถ้าข้อมูลถูกเปลี่ยน ให้เลือกเอกสารของผู้ใช้อื่นมาทดสอบ)

### ขั้นที่ 3 — พิสูจน์ว่า permlevel คืนค่าเงียบ ๆ

```python
frappe.set_user("ft.tech2@example.com")
name = frappe.get_list("Maintenance Work Order", filters={"status": "In Progress"}, pluck="name")[0]
wo = frappe.get_doc("Maintenance Work Order", name)
old_rate = wo.labor_rate
wo.labor_rate = 1             # permlevel 1 — ช่างแก้ไม่ได้
wo.findings = "Cooler fins were blocked with dust."   # permlevel 0 — ช่างแก้ได้
wo.save()
wo.reload(); wo.labor_rate == old_rate, wo.findings
# (True, 'Cooler fins were blocked with dust.')
frappe.db.rollback(); frappe.set_user("Administrator")
```

### ขั้นที่ 4 — User Permission ด้วยมือ

1. login Administrator → `/app/user-permission/new`
2. User = `ft.operator1@example.com`, Allow = `Factory Location`, For Value = `Plant A - Assembly`, Apply To All Document Types ✔
3. login เป็น operator1 → `/app/machine` เห็นเฉพาะ CMP-002, CNV-001, RBT-001
4. **ลบ User Permission นี้ทิ้ง** หลังทดลอง (ไม่งั้น drill อื่นจะได้ผลผิด)

### ขั้นที่ 5 — โจมตีระบบของตัวเอง (ethical hacking บน site ฝึก)

ใช้ curl login เป็น `ft.tech1@example.com` แล้วลอง (ทุกข้อควร **ล้มเหลว**):

```bash
H=http://factory-training.localhost
curl -s -c tech1.txt -X POST $H/api/method/login -H "Content-Type: application/json" \
  -d '{"usr": "ft.tech1@example.com", "pwd": "Train#Factory2026"}'

# 1) อ่านงานของ tech2
curl -s -w "\nHTTP %{http_code}\n" -b tech1.txt "$H/api/resource/Maintenance%20Work%20Order/MWO-2026-00002"
# 2) แก้ labor_rate ของงานตัวเอง
curl -s -b tech1.txt -X PUT "$H/api/resource/Maintenance%20Work%20Order/MWO-2026-00004" \
  -H "Content-Type: application/json" -d '{"labor_rate": 1}'
#    → 200 แต่ labor_rate ใน response ยังเป็นค่าเดิม (permlevel)
# 3) ตั้ง status เป็น Completed ตรง ๆ
curl -s -w "\nHTTP %{http_code}\n" -b tech1.txt -X PUT "$H/api/resource/Maintenance%20Work%20Order/MWO-2026-00004" \
  -H "Content-Type: application/json" -d '{"status": "Completed"}'
# 4) สร้าง Spare Part
curl -s -w "\nHTTP %{http_code}\n" -b tech1.txt -X POST "$H/api/resource/Spare%20Part" \
  -H "Content-Type: application/json" -d '{"part_code": "HACK-01", "part_name": "x"}'
```

**ผลลัพธ์ที่คาดหวัง:** (1) 403 (2) 200 แต่ค่าไม่เปลี่ยน (3) error — Workflow ไม่อนุญาต transition Open → Completed
หรือ controller ปฏิเสธเพราะ status ไม่ตรงกับ docstatus (4) 403 — ช่างไม่มี create บน Spare Part
(ชื่อ work order ใช้ตามข้อมูลบน site ของคุณ: งานของ tech1 คือที่ `get_list` ในขั้นที่ 2 คืนมา)

### ขั้นที่ 6 — รัน permission tests

```bash
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_permissions
```

อ่านแต่ละ test แล้วจับคู่กับชั้นในแผนภาพ 2.2

---

## 5. แบบฝึกหัด (Practical Exercises)

### Drill 6.1 — หาจุดอ่อน
อ่านโค้ดนี้ (สมมติว่าเป็น API ใหม่) แล้วระบุปัญหาอย่างน้อย 4 ข้อ:

```python
@frappe.whitelist(allow_guest=True)
def get_work_orders(technician):
    return frappe.get_all("Maintenance Work Order",
        filters={"assigned_technician": technician}, fields=["*"])
```

**ผลลัพธ์ที่คาดหวัง:** guest เรียกได้, ไม่จำกัด method, `get_all` ข้ามสิทธิ์, ใครก็ขอข้อมูลของ technician คนอื่นได้,
`fields=["*"]` ส่งทุก field, ไม่มี type hint

### Drill 6.2 — hook ที่คืน None
ถ้าแก้ `has_work_order_permission` ให้ `return` (ไม่มีค่า) ในกรณีที่ผู้ใช้ไม่ใช่ technician จะเกิดอะไรกับ Manager?
ทดลองบน **branch ทดลอง** แล้วรัน `test_permissions` (อย่าลืม revert)

**ผลลัพธ์ที่คาดหวัง:** Manager/Auditor ถูกปฏิเสธทุก work order — test หลายตัว fail; ยืนยันกฎ "None = deny" ของ v16

### Drill 6.3 — ออกแบบสิทธิ์
บริษัทอยากให้ "หัวหน้ากะ (Shift Lead)" อนุมัติ request ได้เฉพาะเครื่องใน Plant ของตัวเอง
เขียนแผน (ไม่ต้องลงมือ) ว่าจะใช้ชั้นไหนบ้าง: role ใหม่, DocPerm, User Permission, hook?

**ผลลัพธ์ที่คาดหวัง:** role ใหม่ + DocPerm submit บน Request + User Permission บน Factory Location + (เพราะ Request
ไม่มี Link ไป Location) hook/query condition ที่ join ผ่าน Machine หรือเพิ่ม field location ที่ fetch_from machine.location

### แบบฝึกหัดหลัก
- [EX08 — API permission checks](practice/ex08-api-permission-checks.md)

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- อธิบาย permission matrix ของทุก DocType ได้พร้อมเหตุผลทางธุรกิจ
- ทำขั้นที่ 5 และได้ผล "ล้มเหลว" ครบทุกข้อ พร้อมบอกได้ว่าชั้นไหนป้องกัน
- เล่าเรื่องบั๊กใน 2.7 ด้วยคำพูดของตัวเอง และอธิบายว่าทำไม regression test ต้อง fail กับโค้ดเก่า
- EX08 ผ่าน (รวม test กรณี unauthorized)

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ผลเสีย | ทางที่ถูก |
|---|---|---|
| ซ่อนปุ่ม/เมนูแล้วคิดว่าปลอดภัย | API ยังเรียกได้ | ตรวจสิทธิ์ฝั่ง server ทุกครั้ง |
| ใช้ `frappe.get_all` / `frappe.qb.from_` ใน API ที่คืนข้อมูลให้ผู้ใช้ | ข้อมูลรั่ว | `get_list` / `qb.get_query(..., ignore_permissions=False)` |
| ทำแค่ `has_permission` ไม่ทำ `permission_query_conditions` (หรือกลับกัน) | list รั่ว หรือ เปิดด้วยชื่อได้ | ทำทั้งคู่ |
| hook ไม่ `return True` กรณีทั่วไป | v16: `None` = ปฏิเสธ → ทุกคนโดนล็อก | `return True` อย่างชัดเจน |
| hook ตัดสินจากค่าใน `doc` ที่ client แก้ได้ | ยึดเอกสารของคนอื่นได้ (บั๊กจริงใน 2.7) | ใช้ `doc.get_db_value(...)` สำหรับเอกสารเดิม |
| ต่อ string user เข้า SQL ใน query condition | SQL injection | `frappe.db.escape(user)` |
| เชื่อว่า Workflow "Only Allow Edit For" กันการแก้ฝั่ง server | ใช้แค่ใน Desk UI | permlevel + กฎใน controller |
| `ignore_permissions=True` ใน API เพื่อ "แก้ PermissionError" | ทำลายระบบสิทธิ์ทั้งหมด | แก้ DocPerm ให้ถูก หรือใช้เฉพาะผลข้างเคียงของระบบ |
| แก้สิทธิ์ใน Role Permission Manager แล้วลืม export | สิทธิ์อยู่แค่บน site นั้น ไม่อยู่ใน git | แก้ที่ DocType (developer mode) ให้ลง JSON |
| test สิทธิ์ในฐานะ Administrator | Administrator ข้ามเกือบทุกการตรวจ | test ด้วย user จริงของแต่ละ role (`self.set_user`) |

---

## 8. คำถามทบทวน (Knowledge Check)

> คำตอบอยู่ที่ `instructor/answer_key/lesson_06.md`

1. ทำไมการซ่อนปุ่ม "Approve" จาก Maintenance User จึงไม่พอ? ยกตัวอย่างว่าเขาจะพยายามอนุมัติได้อย่างไร และอะไรหยุดเขาไว้
2. `permission_query_conditions` กับ `has_permission` ต่างกันอย่างไร? ถ้ามีแค่อย่างใดอย่างหนึ่งจะเกิดช่องโหว่อะไร?
3. ใน Frappe v16 ถ้า `has_permission` hook คืน `None` จะเกิดอะไรขึ้น? เพราะอะไร (อ้างอิงโค้ด)
4. ทำไม technician ต้องมีสิทธิ์ `submit` บน Work Order และความเสี่ยงจากสิทธิ์นี้ถูกปิดอย่างไร?
5. permlevel ทำงานอย่างไรเมื่อ technician ส่ง `labor_rate` ใหม่มา? ทำไม service `assign_technician()` จึงยังตรวจ `has_permlevel_access_to()` เองอีกครั้ง?
6. อธิบายบั๊กใน 2.7 ด้วยคำพูดของตัวเอง: ทำไม permlevel ที่คืนค่า `assigned_technician` ให้แล้ว ยังไม่พอจะกันความเสียหาย?
7. User Permission บน `Factory Location` ของ operator2 มีผลกับ Maintenance Request หรือไม่? ถ้า operator2 เรียก API สร้าง request ให้เครื่องใน Plant A จะเกิดอะไรขึ้น และจะปิดช่องนี้อย่างไร?
8. If Owner ใช้ field อะไรตัดสิน? ทำให้เกิดข้อจำกัดอะไรกับ request ที่ manager สร้างแทน operator?
9. เมื่อไรที่การใช้ `ignore_permissions` ถือว่าถูกต้อง? ยกตัวอย่างจากแอปนี้ 2 จุด
10. ทำไม Query Report "Maintenance Request Summary" จึงให้ใช้ได้เฉพาะ Manager/Auditor/System Manager?

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] อธิบายแผนภาพชั้นของสิทธิ์ (2.2) และยกตัวอย่างจากแอปได้ทุกชั้น
- [ ] ทำขั้นที่ 2–6 ได้ผลตามที่คาดหวัง (รวมการลบ User Permission ที่สร้างทดลอง)
- [ ] ตอบ Drill 6.1–6.3 ได้ครบ
- [ ] EX08 ผ่าน exercise tests + baseline tests
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 8 จาก 10 ข้อ
