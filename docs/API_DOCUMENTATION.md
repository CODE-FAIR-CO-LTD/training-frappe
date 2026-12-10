# API Documentation — Factory Maintenance Training Lab

เอกสารนี้อธิบายวิธีเรียกใช้ระบบผ่าน HTTP ทั้ง 2 แบบ:

1. **Native REST API** ที่ Frappe สร้างให้ทุก DocType อัตโนมัติ (CRUD: list / read / create / update / delete)
2. **Custom Whitelisted API** ที่เราเขียนเองใน `factory_training/api/*.py` สำหรับ *business action* (approve, assign, start, complete ...)

> ตัวอย่าง response ทุกตัวในเอกสารนี้ **รันจริง** กับ dev site `http://factory-training.localhost`
> (Frappe 16.61.0) ด้วย training users ข้อมูลตัวอย่าง — มีการตัดข้อมูลที่ยาวเกินไป (เช่น traceback) ออก
> และแทน secret ด้วย `<...>` เท่านั้น ยกเว้นส่วนที่ระบุว่า **(shape)** ซึ่งเขียนจาก source code เพราะยังไม่ได้ deploy ขึ้น bench ตอนจัดทำเอกสาร

สารบัญ

- [1. ภาพรวม: Native REST API vs Custom API](#1-ภาพรวม-native-rest-api-vs-custom-api)
- [2. Authentication](#2-authentication)
- [3. Native REST API (v1 และ v2)](#3-native-rest-api-v1-และ-v2)
- [4. Custom Business API](#4-custom-business-api)
- [5. Error Response และ HTTP Status](#5-error-response-และ-http-status)
- [6. Happy path แบบครบวงจร (curl script)](#6-happy-path-แบบครบวงจร-curl-script)
- [7. Postman](#7-postman)
- [8. Checklist สำหรับคนเขียน API ใหม่](#8-checklist-สำหรับคนเขียน-api-ใหม่)

---

## 1. ภาพรวม: Native REST API vs Custom API

```mermaid
flowchart LR
    Client["Client<br/>(curl / Postman / Vue frontend)"]
    subgraph Frappe["Frappe (factory-training.localhost)"]
        REST["/api/resource/&lt;DocType&gt; (v1)<br/>/api/v2/document/&lt;DocType&gt; (v2)<br/><b>Native CRUD</b>"]
        RPC["/api/method/&lt;dotted.path&gt; (v1)<br/>/api/v2/method/&lt;dotted.path&gt; (v2)<br/><b>Whitelisted functions</b>"]
        API["factory_training/api/*.py<br/>(thin handlers)"]
        SVC["services/maintenance_service.py"]
        CTRL["DocType controllers<br/>(validate, before_submit, ...)"]
        DB[(MariaDB)]
    end
    Client --> REST --> CTRL
    Client --> RPC --> API --> SVC --> CTRL
    CTRL --> DB
```

| | Native REST API | Custom Whitelisted API |
|---|---|---|
| ใช้ทำอะไร | CRUD ทั่วไป: ดูรายการ Machine, แก้ Spare Part, ลบ draft | Business action ที่มีหลายขั้นตอน/มีกฎ เช่น approve request, complete work order |
| ใครเขียน | Frappe สร้างให้อัตโนมัติจาก DocType | เราเขียนเอง + `@frappe.whitelist()` |
| Permission | Role Permission, User Permission, `has_permission` hook ถูกใช้อัตโนมัติ | ต้องคิดเองว่า action นี้ต้องใช้สิทธิ์อะไร (service ตรวจ `check_permission`) แล้ว ORM ตรวจซ้ำอีกชั้น |
| Validation | Controller (`validate`, `before_submit` ...) ทำงานเสมอ | Controller ทำงานเสมอเหมือนกัน (service เปลี่ยนข้อมูลผ่าน ORM เท่านั้น) |

### ทำไมเราไม่เขียน custom CRUD API

มือใหม่มักเขียน `get_machines()`, `create_spare_part()`, `update_machine()` เอง — **อย่าทำ** เพราะ:

1. **ซ้ำซ้อน**: `/api/resource/Machine` มี filter, field selection, pagination, sorting อยู่แล้ว
2. **เสี่ยงหลุด permission**: custom query ที่เขียนด้วย `frappe.get_all()` หรือ `frappe.qb` **ไม่ตรวจ permission** ถ้าลืมตรวจเอง ข้อมูลจะรั่ว ส่วน REST API ของ Frappe ตรวจให้ทุก request
3. **ต้องดูแลเพิ่ม**: ทุกครั้งที่เพิ่ม field ใหม่ ต้องแก้ API เอง ในขณะที่ REST API เห็น field ใหม่ทันที
4. **Validation อยู่ที่ controller อยู่แล้ว**: REST API เรียก `doc.insert()` / `doc.save()` ซึ่งรัน controller เหมือนกัน กฎธุรกิจไม่หาย

เราเขียน custom API **เฉพาะ** เมื่อเป็น *action* ที่ไม่ใช่การแก้ field ธรรมดา เช่น “complete work order” ที่ต้อง save ข้อมูลช่าง + เพิ่มอะไหล่ + submit + update machine ใน transaction เดียว (ดู [`../factory_training/maintenance_management/services/maintenance_service.py`](../factory_training/maintenance_management/services/maintenance_service.py))

### v1 vs v2 — ต่างกันที่ไหน

Frappe v16 มี REST API 2 เวอร์ชันทำงานพร้อมกัน (โค้ดอยู่ที่ `frappe/api/v1.py` และ `frappe/api/v2.py`)

| | v1 | v2 |
|---|---|---|
| CRUD | `/api/resource/<DocType>` | `/api/v2/document/<DocType>` |
| เรียก function | `/api/method/<dotted.path>` | `/api/v2/method/<dotted.path>` |
| ผลลัพธ์ของ function | `{"message": ...}` | `{"data": ...}` |
| ผลลัพธ์ของ CRUD | `{"data": ...}` | `{"data": ...}` (+ `has_next_page` ใน list) |
| Pagination | `limit_start`, `limit_page_length` | `start`, `limit` |
| Error | `exc_type`, `_server_messages`, `exception`, `exc` | `{"errors": [{"type", "message", "title", ...}]}` |
| ใช้โดย | Desk เดิม, `frappe.call()`, frappe-ui `call()` | frappe-ui `useCall`, `useList`, `useDoc`, `useNewDoc` |

ตัวอย่าง function เดียวกัน (dashboard) เรียกได้ทั้ง 2 แบบ — ดูหัวข้อ [4.4](#44-dashboard-api)

---

## 2. Authentication

ทุก API ในระบบนี้ **ต้อง login** (ไม่มี `allow_guest=True`) มี 2 วิธี

### 2.1 Session (cookie) — สำหรับ browser, curl, Postman

```bash
# login แล้วเก็บ cookie ไว้ใน op1.jar
curl -s -c op1.jar -X POST http://factory-training.localhost/api/method/login \
  -H 'Content-Type: application/json' \
  -d '{"usr": "ft.operator1@example.com", "pwd": "Train#Factory2026"}'
```

Response (จริง):

```json
{"message":"Logged In","home_page":"desk","full_name":"Somchai Operator"}
```

Header ที่ server ส่งกลับ (ค่า `sid` ถูกปิดไว้):

```text
HTTP/1.1 200 OK
Set-Cookie: sid=<redacted>; Expires=Mon, 07 Dec 2026 07:46:20 GMT; Max-Age=612000; HttpOnly; Path=/; SameSite=Lax
Set-Cookie: system_user=yes; Path=/; SameSite=Lax
Set-Cookie: full_name=Somchai%20Operator; Path=/; SameSite=Lax
Set-Cookie: user_id=ft.operator1%40example.com; Path=/; SameSite=Lax
Set-Cookie: user_lang=en; Path=/; SameSite=Lax
```

หลังจากนั้นส่ง cookie กลับไปทุก request ด้วย `-b op1.jar`

**CSRF token (สำคัญสำหรับ browser)**
Frappe ป้องกัน CSRF สำหรับ request ที่เปลี่ยนข้อมูล (POST/PUT/DELETE) ดูโค้ดได้ที่ `frappe/auth.py` → `validate_csrf_token()`:

- ถ้า session มี `csrf_token` (session ที่เปิดหน้าเว็บ Desk หรือหน้า `/maintenance` แล้ว) → ต้องส่ง header `X-Frappe-CSRF-Token: <token>` ให้ตรง ไม่งั้นได้ `CSRFTokenError`
- session ที่ login ผ่าน `/api/method/login` จาก curl/Postman ยังไม่มี token → ไม่ถูกตรวจ จึงไม่ต้องส่ง
- Vue frontend ได้ token จาก `window.csrf_token` ที่ [`../factory_training/www/maintenance.py`](../factory_training/www/maintenance.py) ใส่ไว้ใน `boot` และ frappe-ui แนบ header ให้อัตโนมัติ

Logout: `POST /api/method/logout`

### 2.2 Token (API key + secret) — สำหรับ integration / server-to-server

1. สร้าง key ให้ user (ต้องเป็น System Manager/Administrator):
   - Desk: เปิด `User` → เลือก user → แท็บ **Settings / API Access** → ปุ่ม **Generate Keys** (secret แสดงครั้งเดียว ให้จดไว้)
   - หรือผ่าน API:

```bash
curl -s -c admin.jar -X POST http://factory-training.localhost/api/method/login \
  -H 'Content-Type: application/json' -d '{"usr": "Administrator", "pwd": "admin"}'

curl -s -b admin.jar -X POST \
  http://factory-training.localhost/api/method/frappe.core.doctype.user.user.generate_keys \
  -H 'Content-Type: application/json' -d '{"user": "ft.auditor@example.com"}'
```

Response (จริง, secret ถูกปิด):

```json
{"message": {"api_key": "ae0d9b2b909bbe6", "api_secret": "<secret>"}}
```

2. เรียก API โดยส่ง header `Authorization: token <api_key>:<api_secret>` (ไม่ต้อง login, ไม่ต้องใช้ cookie)

```bash
curl -s -H "Authorization: token ae0d9b2b909bbe6:<secret>" \
  http://factory-training.localhost/api/method/frappe.auth.get_logged_user
```

```json
{"message":"ft.auditor@example.com"}
```

token ได้สิทธิ์ **เท่ากับ user เจ้าของ token** ทุกประการ — auditor อ่านได้แต่สร้างไม่ได้:

```bash
curl -s -H "Authorization: token ae0d9b2b909bbe6:<secret>" -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_request.create_request \
  -H 'Content-Type: application/json' \
  -d '{"machine": "CNV-001", "problem_description": "Auditor tries to create a request."}'
```

```json
{"exc_type":"PermissionError","_server_messages":"[\"{\\\"message\\\":\\\"User <strong>ft.auditor@example.com</strong> does not have doctype access via role permission for document <strong>Maintenance Request</strong>\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Message\\\"}\"]","_error_message":"No permission for Maintenance Request"}
```
HTTP 403

token ผิด:

```json
{"exc_type":"AuthenticationError"}
```
HTTP 401

> **หลักปฏิบัติ**: สร้าง user แยกสำหรับแต่ละ integration และให้ role เท่าที่จำเป็น (least privilege) อย่าใช้ token ของ Administrator ใน integration; เก็บ secret ใน secret manager ไม่ใช่ใน source code

---

## 3. Native REST API (v1 และ v2)

> URL ต้อง encode ช่องว่างในชื่อ DocType เป็น `%20` เช่น `/api/resource/Spare%20Part`
> (ถ้าใส่ช่องว่างตรง ๆ curl จะส่ง request ที่ผิดรูปแบบและได้ response ว่าง)

### 3.1 List (GET) — filter, field selection, sort, pagination

**v1** — `GET /api/resource/<DocType>`

| parameter | ความหมาย | ตัวอย่าง |
|---|---|---|
| `fields` | JSON array ของ field ที่ต้องการ (ค่าเริ่มต้นคือ `["name"]`) | `["name","machine_name","status"]` |
| `filters` | JSON: list ของ `[field, operator, value]` หรือ dict `{field: value}` | `[["status","=","Active"]]` |
| `or_filters` | เหมือน `filters` แต่เชื่อมด้วย OR | |
| `order_by` | เรียงลำดับ | `name asc`, `creation desc` |
| `limit_start` | offset เริ่มต้น | `0`, `20`, `40` |
| `limit_page_length` | จำนวนต่อหน้า (ค่าเริ่มต้น 20, `0` = ทั้งหมด) | `20` |

```bash
curl -s -b op1.jar -G "http://factory-training.localhost/api/resource/Machine" \
  --data-urlencode 'fields=["name","machine_name","status","location"]' \
  --data-urlencode 'filters=[["status","=","Active"]]' \
  --data-urlencode 'order_by=name asc' \
  --data-urlencode 'limit_start=0' \
  --data-urlencode 'limit_page_length=3'
```

```json
{"data":[
  {"name":"CMP-002","machine_name":"Screw Air Compressor 2","status":"Active","location":"Plant A - Assembly"},
  {"name":"CNC-001","machine_name":"CNC Lathe 1","status":"Active","location":"Plant A - Machining"},
  {"name":"CNC-002","machine_name":"CNC Milling Center 2","status":"Active","location":"Plant A - Machining"}
]}
```

หน้าถัดไป (`limit_start=3`, ไม่ใส่ filter):

```json
{"data":[{"name":"CNC-002"},{"name":"CNV-001"},{"name":"PRS-001"}]}
```

**v2** — `GET /api/v2/document/<DocType>` ใช้ `start` / `limit` และตอบ `has_next_page` มาให้ (frappe-ui `useList` ใช้ค่านี้ทำปุ่ม “load more”)

```bash
curl -s -b op1.jar -G "http://factory-training.localhost/api/v2/document/Machine" \
  --data-urlencode 'fields=["name","machine_name","status","location"]' \
  --data-urlencode 'filters={"status": "Active"}' \
  --data-urlencode 'order_by=name asc' \
  --data-urlencode 'start=0' --data-urlencode 'limit=3'
```

```json
{"has_next_page":true,"data":[
  {"name":"CMP-002","machine_name":"Screw Air Compressor 2","status":"Active","location":"Plant A - Assembly"},
  {"name":"CNC-001","machine_name":"CNC Lathe 1","status":"Active","location":"Plant A - Machining"},
  {"name":"CNC-002","machine_name":"CNC Milling Center 2","status":"Active","location":"Plant A - Machining"}
]}
```

**Filter operators** ที่ใช้บ่อย: `=`, `!=`, `>`, `>=`, `<`, `<=`, `like` / `not like` (ใช้ `%` เป็น wildcard), `in` / `not in` (ค่าเป็น list), `between` (list 2 ค่า), `is` (`"set"` / `"not set"`)

```bash
# เครื่องที่ถึงกำหนดบำรุงรักษาภายใน 10 ธ.ค. และยังใช้งานอยู่
curl -s -b op1.jar -G "http://factory-training.localhost/api/v2/document/Machine" \
  --data-urlencode 'fields=["name","next_maintenance_date"]' \
  --data-urlencode 'filters={"next_maintenance_date": ["<=", "2026-12-10"], "status": ["not in", ["Retired", "Inactive"]]}' \
  --data-urlencode 'order_by=next_maintenance_date asc'
```

```json
{"has_next_page":false,"data":[
  {"name":"CNC-002","next_maintenance_date":"2026-11-28"},
  {"name":"CMP-002","next_maintenance_date":"2026-12-03"},
  {"name":"CNV-001","next_maintenance_date":"2026-12-10"}
]}
```

> ระวัง: `between` กับ field ชนิด **Datetime** โดยใส่แค่วันที่ จะหยุดที่ `00:00:00` ของวันสุดท้าย ทำให้ข้อมูลทั้งวันสุดท้ายหายไป
> ในโค้ดเราใช้ `datetime_range_filter()` ใน `queries/maintenance_queries.py` เพื่อเติมเวลา `23:59:59.999999` ให้

**นับจำนวน** (v2): `GET /api/v2/doctype/<DocType>/count?filters=...`

```bash
curl -s -b mgr.jar -G "http://factory-training.localhost/api/v2/doctype/Maintenance%20Work%20Order/count" \
  --data-urlencode 'filters={"status": "Completed"}'
```

```json
{"data":3}
```

**Permission ถูกใช้อัตโนมัติใน list** — ตัวอย่างจริงจาก sample data:

- `ft.operator2` ถูกจำกัดด้วย User Permission ให้เห็นแค่ Factory Location = `Plant B - Press Shop`

```bash
curl -s -b op2.jar -G "http://factory-training.localhost/api/resource/Machine" \
  --data-urlencode 'fields=["name","location"]' --data-urlencode 'limit_page_length=0'
```

```json
{"data":[{"name":"CMP-001","location":"Plant B - Press Shop"},{"name":"PRS-001","location":"Plant B - Press Shop"},{"name":"PRS-002","location":"Plant B - Press Shop"}]}
```

- ช่าง `ft.tech2` เห็นเฉพาะ work order ที่ assign ให้ตัวเอง (`permission_query_conditions` hook):

```bash
curl -s -b t2.jar -G "http://factory-training.localhost/api/v2/document/Maintenance%20Work%20Order" \
  --data-urlencode 'fields=["name","status","assigned_technician"]' --data-urlencode 'limit=50'
```

```json
{"has_next_page":false,"data":[
  {"name":"MWO-2026-00002","status":"Completed","assigned_technician":"ft.tech2@example.com"},
  {"name":"MWO-2026-00003","status":"In Progress","assigned_technician":"ft.tech2@example.com"}
]}
```

รายละเอียดกลไก permission อยู่ใน [PERMISSION_GUIDE.md](PERMISSION_GUIDE.md)

### 3.2 Read (GET) — เอกสารเดียว

`GET /api/resource/<DocType>/<name>` หรือ `GET /api/v2/document/<DocType>/<name>` — ได้ทุก field ที่ผู้ใช้มีสิทธิ์อ่าน (รวม child table)

```bash
curl -s -b op1.jar http://factory-training.localhost/api/resource/Machine/CNC-001
```

```json
{"data":{"name":"CNC-001","owner":"Administrator","creation":"2026-11-30 12:10:14.526801","modified":"2026-11-30 12:10:15.238958","modified_by":"ft.tech1@example.com","docstatus":0,"idx":0,"machine_code":"CNC-001","machine_name":"CNC Lathe 1","machine_category":"CNC Machine","location":"Plant A - Machining","status":"Active","manufacturer":"Acme Machinery","model":"LX-200","serial_number":"ACM-LX-200-001","installation_date":"2022-03-15","last_maintenance_date":"2026-11-16","next_maintenance_date":"2027-02-14","description":"Fictional training machine: CNC Lathe 1.","doctype":"Machine"}}
```

(v2 ตอบรูปแบบเดียวกันสำหรับเอกสารนี้)

อ่าน work order ของช่างคนอื่น → ถูกปฏิเสธโดย `has_permission` hook:

```bash
curl -s -b t2.jar http://factory-training.localhost/api/v2/document/Maintenance%20Work%20Order/MWO-2026-00004
```

```json
{"errors": [{"type": "PermissionError", "message": "Not allowed via controller permission check", "as_table": false, "title": "Message"}]}
```
HTTP 403

### 3.3 Create (POST)

```bash
curl -s -b mgr.jar -X POST "http://factory-training.localhost/api/resource/Spare%20Part" \
  -H 'Content-Type: application/json' \
  -d '{"part_code": "doc-demo-01", "part_name": "Demo Coupling", "unit_of_measure": "Pcs", "standard_cost": 480}'
```

```json
{"data":{"name":"DOC-DEMO-01","owner":"ft.manager@example.com","creation":"2026-11-30 12:46:53.106205","modified":"2026-11-30 12:46:53.106205","modified_by":"ft.manager@example.com","docstatus":0,"idx":0,"part_code":"DOC-DEMO-01","part_name":"Demo Coupling","unit_of_measure":"Pcs","standard_cost":480.0,"is_active":1,"doctype":"Spare Part"}}
```

สังเกต: ส่ง `doc-demo-01` ไป แต่ได้ `DOC-DEMO-01` — `SparePart.before_insert()` normalise code ก่อนที่ Frappe จะตั้งชื่อเอกสาร ซึ่งพิสูจน์ว่า REST API รัน controller ตามปกติ

v2: `POST /api/v2/document/Spare%20Part` ตอบรูปแบบ `{"data": {...}}` เหมือนกัน

**Child table ใน payload** — ส่งเป็น list ของ object ใน fieldname ของ Table (`parts`)

```bash
curl -s -b mgr.jar -X POST "http://factory-training.localhost/api/resource/Maintenance%20Work%20Order" \
  -H 'Content-Type: application/json' \
  -d '{"machine": "CNV-001", "maintenance_type": "Inspection", "work_description": "Monthly belt inspection.",
       "parts": [{"spare_part": "RLR-CNV-50", "quantity": 2, "unit_cost": 1}]}'
```

ผลลัพธ์ (ตัดเหลือ field ที่สำคัญ):

```json
{"name": "MWO-2026-00008", "status": "Draft", "docstatus": 0, "machine": "CNV-001", "maintenance_type": "Inspection", "labor_rate": 350.0, "total_parts_cost": 700.0, "total_cost": 700.0}
[{"idx": 1, "spare_part": "RLR-CNV-50", "part_name": "Conveyor Roller 50mm", "quantity": 2.0, "unit_cost": 350.0, "amount": 700.0, "parenttype": "Maintenance Work Order", "parentfield": "parts"}]
```

client ส่ง `"unit_cost": 1` แต่ server เก็บ `350.0` (ราคามาตรฐานของอะไหล่) เพราะ `set_unit_costs_from_master()` ใน `maintenance_cost_service.py` ไม่เชื่อค่าจาก client — **กฎธุรกิจที่สำคัญต้องอยู่ฝั่ง server เสมอ**

### 3.4 Update (PUT)

ส่งเฉพาะ field ที่ต้องการแก้:

```bash
curl -s -b mgr.jar -X PUT "http://factory-training.localhost/api/resource/Spare%20Part/DOC-DEMO-01" \
  -H 'Content-Type: application/json' -d '{"standard_cost": 520}'
```

```json
{"data":{"name":"DOC-DEMO-01","owner":"ft.manager@example.com","creation":"2026-11-30 12:46:53.106205","modified":"2026-11-30 12:46:53.158693","modified_by":"ft.manager@example.com","docstatus":0,"idx":0,"part_code":"DOC-DEMO-01","part_name":"Demo Coupling","unit_of_measure":"Pcs","standard_cost":520.0,"is_active":1,"doctype":"Spare Part"}}
```

v2 รองรับทั้ง `PUT` และ `PATCH` ที่ `/api/v2/document/<DocType>/<name>`

> การ update child table ผ่าน PUT: ถ้าส่ง `parts` ไป Frappe จะถือว่านั่นคือ **รายการทั้งหมด** (แถวที่ไม่ได้ส่งจะถูกลบ) ให้ GET เอกสารมาก่อน แก้แล้วส่งกลับทั้ง list

> อย่าใช้ PUT เพื่อเปลี่ยน `status` — สถานะเปลี่ยนผ่าน workflow action หรือ custom API เท่านั้น ถ้าลองส่ง `{"status": "Completed"}` controller จะตอบ `InvalidStatusTransitionError` (ดู [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md))

### 3.5 Delete (DELETE)

```bash
curl -s -b mgr.jar -X DELETE "http://factory-training.localhost/api/resource/Spare%20Part/DOC-DEMO-01"
```

```json
{"data":"ok"}
```

ลบได้เฉพาะเอกสาร docstatus 0 (Draft) และต้องมีสิทธิ์ `delete` — เอกสารที่ submit แล้ว (เช่น work order ที่ Completed) ต้อง cancel ก่อน

### 3.6 สรุปสิทธิ์ที่ต้องใช้กับ REST API

| Request | Permission ที่ Frappe ตรวจ |
|---|---|
| `GET` list | `read` (+ User Permission, `permission_query_conditions`) |
| `GET` เอกสาร | `read` (+ `has_permission` hook) |
| `POST` | `create` |
| `PUT` / `PATCH` | `write` (field permlevel สูงกว่าที่มีสิทธิ์จะถูก reset เงียบ ๆ) |
| `DELETE` | `delete` |

---

## 4. Custom Business API

ไฟล์: [`../factory_training/api/`](../factory_training/api/)

```text
factory_training/api/
├── _responses.py               # รูปแบบ response กลาง (request_response, work_order_response)
├── maintenance_request.py      # create_request, approve_request, reject_request
├── maintenance_work_order.py   # create_work_order, get_technicians, assign_technician,
│                               # start_maintenance, complete_maintenance, cancel_work_order
├── dashboard.py                # get_summary
└── session.py                  # get_session_info
```

หลักการของทุก handler (ดู docstring ใน `factory_training/api/__init__.py`):

1. **รับ parameter + type hint** — Frappe ตรวจชนิดข้อมูลให้ก่อนรันฟังก์ชัน (ผิดชนิด → `FrappeTypeError`)
2. **เรียก service function เพียงตัวเดียว** — handler ไม่มีกฎธุรกิจ
3. **คืน dict ที่มี key คงที่** (`_responses.py`) — เพิ่ม field ใน DocType ภายหลังไม่ทำให้ client พัง และไม่ส่ง field ที่ผู้ใช้ไม่ควรเห็นไปโดยไม่ตั้งใจ
4. **HTTP method ถูกจำกัด** — action ที่เปลี่ยนข้อมูลใช้ `@frappe.whitelist(methods=["POST"])`, การอ่านใช้ `methods=["GET"]`

### 4.1 ตารางสรุป

| Endpoint (`/api/method/...` หรือ `/api/v2/method/...`) | Verb | ใครเรียกได้ | Idempotent |
|---|---|---|---|
| `factory_training.api.maintenance_request.create_request` | POST | Maintenance User, Manager | ไม่ (สร้างใหม่ทุกครั้ง แต่ป้องกันซ้ำด้วย `DuplicateMaintenanceRequestError`) |
| `factory_training.api.maintenance_request.approve_request` | POST | Manager (ไม่ใช่ผู้แจ้งเอง) | ใช่ (`changed: false`) |
| `factory_training.api.maintenance_request.reject_request` | POST | Manager (ไม่ใช่ผู้แจ้งเอง) | ใช่ |
| `factory_training.api.maintenance_work_order.create_work_order` | POST | Manager | ใช่ (คืน work order เดิม) |
| `factory_training.api.maintenance_work_order.get_technicians` | GET | ผู้ที่สร้าง work order ได้ (Manager) | อ่านอย่างเดียว |
| `factory_training.api.maintenance_work_order.assign_technician` | POST | Manager | ใช่ |
| `factory_training.api.maintenance_work_order.start_maintenance` | POST | ช่างที่ได้รับมอบหมาย, Manager | ใช่ |
| `factory_training.api.maintenance_work_order.complete_maintenance` | POST | ช่างที่ได้รับมอบหมาย, Manager | ใช่ |
| `factory_training.api.maintenance_work_order.cancel_work_order` | POST | Manager | ใช่ (`changed: false`) |
| `factory_training.api.dashboard.get_summary` | GET | ทุก maintenance role (ตัวเลขตามสิทธิ์) | อ่านอย่างเดียว |
| `factory_training.api.session.get_session_info` | GET | ผู้ใช้ที่ login | อ่านอย่างเดียว |

**`changed` flag**: ทุก action ตอบ `"changed": true` เมื่อมีการเปลี่ยนแปลงจริง และ `"changed": false` เมื่อเรียกซ้ำกับสิ่งที่ทำไปแล้ว (เช่น กด approve 2 ครั้ง, network retry) client จึงเรียกซ้ำได้อย่างปลอดภัย — แต่ **permission ถูกตรวจก่อน** idempotency เสมอ คนที่ไม่มีสิทธิ์จะได้ 403 แม้ action นั้นทำไปแล้ว (ทดสอบใน `test_operator_cannot_approve_even_an_already_approved_request`)

### 4.2 Maintenance Request

#### `create_request` — POST

| Parameter | Type | Required | หมายเหตุ |
|---|---|---|---|
| `machine` | `str` | ✔ | ชื่อ Machine เช่น `CMP-002` (ต้องไม่ใช่ Inactive/Retired) |
| `problem_description` | `str` | ✔ | อย่างน้อย 10 ตัวอักษร |
| `priority` | `str` | | `Low` / `Medium` (default) / `High` / `Urgent` |
| `request_date` | `str \| None` | | `YYYY-MM-DD` ห้ามเป็นอนาคต (default = วันนี้) |
| `send_for_review` | `bool` | | `true` (default) = ส่งเข้า workflow เป็น `Open` ทันที, `false` = เก็บเป็น `Draft` |

`requested_by` **ไม่ใช่ parameter** — server ตั้งเป็น user ที่ login เสมอ (ยกเว้น Manager ที่บันทึกแทนผู้อื่นผ่าน Desk/REST)

```bash
curl -s -b op1.jar -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_request.create_request \
  -H 'Content-Type: application/json' \
  -d '{"machine": "CMP-002", "priority": "High", "problem_description": "Compressor discharge pressure drops below 6 bar during the night shift."}'
```

```json
{"message":{"name":"MR-2026-00009","status":"Open","docstatus":0,"machine":"CMP-002","priority":"High","requested_by":"ft.operator1@example.com","reviewed_by":null,"changed":true}}
```

Errors ที่เป็นไปได้: `PermissionError` (403, เช่น auditor), `DuplicateMaintenanceRequestError` (409), `MachineNotServiceableError` (417), `ValidationError` (417, คำอธิบายสั้นไป/priority ไม่ถูกต้อง/วันที่อนาคต), `LinkValidationError` (417, machine ไม่มีอยู่)

#### `approve_request` — POST

| Parameter | Type | Required |
|---|---|---|
| `request` | `str` | ✔ |
| `review_comment` | `str \| None` | |

```bash
curl -s -b mgr.jar -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_request.approve_request \
  -H 'Content-Type: application/json' \
  -d '{"request": "MR-2026-00009", "review_comment": "Check the intake filter and the pressure switch."}'
```

```json
{"message":{"name":"MR-2026-00009","status":"Approved","docstatus":1,"machine":"CMP-002","priority":"High","requested_by":"ft.operator1@example.com","reviewed_by":"ft.manager@example.com","changed":true}}
```

เรียกซ้ำ (เช่น double click):

```json
{"message":{"name":"MR-2026-00009","status":"Approved","docstatus":1,"machine":"CMP-002","priority":"High","requested_by":"ft.operator1@example.com","reviewed_by":"ft.manager@example.com","changed":false}}
```

สังเกต `docstatus` เปลี่ยนจาก 0 → 1: การ approve คือการ **submit** เอกสาร (ล็อกคำตัดสิน) ส่วน `status` บอกสถานะทางธุรกิจ ดู [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md)

Errors: `PermissionError` (403: ไม่ใช่ manager หรือ approve request ที่ตัวเองแจ้ง), `DoesNotExistError` (404), `InvalidStatusTransitionError` (409: request ยังเป็น Draft หรือถูก reject ไปแล้ว)

#### `reject_request` — POST

| Parameter | Type | Required |
|---|---|---|
| `request` | `str` | ✔ |
| `review_comment` | `str` | ✔ (ต้องไม่ว่าง — ตรวจใน `MaintenanceRequest.validate_review_decision()`) |

ส่ง comment ว่าง (จริง):

```json
{"exception": "<traceback trimmed>", "exc_type": "ValidationError", "_exc_source": "factory_training (app)", "exc": "<traceback trimmed>", "_server_messages": "[\"{\\\"message\\\":\\\"Please enter a Review Comment that explains why the request is rejected.\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Review Comment Required\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"9f3dd5200d0e0c78f15196634184a906a932e6a2d7a1445f73da1d22\\\"}\"]"}
```
HTTP 417

### 4.3 Maintenance Work Order

#### `create_work_order` — POST

| Parameter | Type | Required | หมายเหตุ |
|---|---|---|---|
| `maintenance_request` | `str` | ✔ | ต้องเป็น request ที่ `Approved` |
| `assigned_technician` | `str \| None` | | ถ้าใส่: assign + release เป็น `Open` ทันที |
| `planned_start_date` / `planned_end_date` | `str \| None` | | `YYYY-MM-DD`, end ≥ start |
| `work_description` | `str \| None` | | |
| `maintenance_type` | `str` | | `Corrective` (default) / `Preventive` / `Inspection` |

```bash
curl -s -b mgr.jar -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_work_order.create_work_order \
  -H 'Content-Type: application/json' \
  -d '{"maintenance_request": "MR-2026-00009", "assigned_technician": "ft.tech1@example.com",
       "planned_start_date": "2026-11-30", "planned_end_date": "2026-12-01",
       "work_description": "Inspect intake filter and pressure switch."}'
```

```json
{"message":{"name":"MWO-2026-00007","status":"Open","docstatus":0,"machine":"CMP-002","maintenance_request":"MR-2026-00009","assigned_technician":"ft.tech1@example.com","actual_start_date":null,"actual_end_date":null,"total_labor_cost":0.0,"total_parts_cost":0.0,"total_cost":0.0,"changed":true}}
```

เรียกซ้ำกับ request เดิม → ได้ work order เดิม (ไม่สร้างซ้ำ):

```json
{"message":{"name":"MWO-2026-00007","status":"Open","docstatus":0,"machine":"CMP-002","maintenance_request":"MR-2026-00009","assigned_technician":"ft.tech1@example.com","actual_start_date":null,"actual_end_date":null,"total_labor_cost":0.0,"total_parts_cost":0.0,"total_cost":0.0,"changed":false}}
```

**Concurrency**: service ล็อกแถวของ request ด้วย `SELECT ... FOR UPDATE` (`frappe.db.get_value(..., for_update=True)`) ก่อนตรวจว่ามี work order แล้วหรือยัง ถ้า 2 request มาพร้อมกัน ตัวที่สองจะรอจนตัวแรก commit แล้วเจอ work order เดิม (ทดสอบใน `test_create_work_order_locks_the_request_row`) และถ้า assign technician ล้มเหลว การ insert work order ก็ถูกยกเลิกด้วย (`@atomic` savepoint)

Errors: `PermissionError` (403: ไม่มีสิทธิ์ create work order), `DoesNotExistError` (404), `ValidationError` (417: request ยังไม่ approved), `InvalidTechnicianError` (417: user ไม่ใช่ technician), `DuplicateWorkOrderError` (409: ใช้ได้เฉพาะเมื่อสร้างผ่าน REST/Desk; ผ่าน API นี้จะได้ work order เดิมแทน)

#### `get_technicians` — GET **(shape)**

ไม่มี parameter. ต้องมีสิทธิ์ `create` บน Maintenance Work Order (คือ Manager) — มี endpoint นี้เพราะ Manager **ไม่มีสิทธิ์อ่าน DocType `User`** (ถ้าให้จะเห็นทุกบัญชีในระบบ) frontend จึง list user ผ่าน REST API ไม่ได้ endpoint นี้คืนแค่ 2 field ที่จำเป็น (`get_active_technicians()` ใน `queries/maintenance_queries.py`)

```bash
curl -s -b mgr.jar http://factory-training.localhost/api/v2/method/factory_training.api.maintenance_work_order.get_technicians
```

```json
{"data": [
  {"name": "ft.tech1@example.com", "full_name": "Anan Technician"},
  {"name": "ft.tech2@example.com", "full_name": "Malee Technician"}
]}
```

(shape จาก source code; ลำดับตาม `full_name`; เฉพาะ user ที่ enabled และมี role `Maintenance Technician`) — เรียกโดยไม่มีสิทธิ์ → `PermissionError` 403

#### `assign_technician` — POST

| Parameter | Type | Required |
|---|---|---|
| `work_order` | `str` | ✔ |
| `technician` | `str` | ✔ (user ที่ enabled และมี role Maintenance Technician) |

ใช้ได้เมื่อ status เป็น `Draft` หรือ `Open` ถ้าเป็น Draft จะ release เป็น Open ให้ด้วย ช่างที่ได้รับมอบหมายจะได้ notification (background job หลัง commit)

```bash
curl -s -b mgr.jar -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_work_order.assign_technician \
  -H 'Content-Type: application/json' \
  -d '{"work_order": "MWO-2026-00005", "technician": "ft.tech2@example.com"}'
```

Response ใช้รูปแบบเดียวกับ `create_work_order` (`work_order_response`)

Errors: `PermissionError` (403: ไม่มีสิทธิ์ permlevel 1 บน `assigned_technician` — ช่างจึง assign เองไม่ได้), `InvalidStatusTransitionError` (409: In Progress/Completed แล้ว), `InvalidTechnicianError` (417)

#### `start_maintenance` — POST

| Parameter | Type | Required | หมายเหตุ |
|---|---|---|---|
| `work_order` | `str` | ✔ | ต้องเป็น `Open` |
| `actual_start_date` | `str \| None` | | `YYYY-MM-DD HH:MM:SS` ห้ามเป็นอนาคต (default = ตอนนี้) |

```bash
curl -s -b t1.jar -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_work_order.start_maintenance \
  -H 'Content-Type: application/json' -d '{"work_order": "MWO-2026-00007"}'
```

```json
{"message":{"name":"MWO-2026-00007","status":"In Progress","docstatus":0,"machine":"CMP-002","maintenance_request":"MR-2026-00009","assigned_technician":"ft.tech1@example.com","actual_start_date":"2026-11-30 12:47:06.900872","actual_end_date":null,"total_labor_cost":0.0,"total_parts_cost":0.0,"total_cost":0.0,"changed":true}}
```

ผลข้างเคียง: Machine เปลี่ยน status เป็น `Under Maintenance` (`MaintenanceWorkOrder.on_update()` → `Machine.mark_under_maintenance()`)

ช่างคนอื่นพยายาม start (จริง):

```json
{"exception": "<traceback trimmed>", "exc_type": "PermissionError", "_exc_source": "factory_training (app)", "exc": "<traceback trimmed>", "_server_messages": "[\"{\\\"message\\\":\\\"Not allowed via controller permission check\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Message\\\"}\"]", "_error_message": "You need the 'write' permission on <strong>Maintenance Work Order</strong> MWO-2026-00004 to perform this action."}
```
HTTP 403

#### `complete_maintenance` — POST

| Parameter | Type | Required | หมายเหตุ |
|---|---|---|---|
| `work_order` | `str` | ✔ | ต้องเป็น `In Progress` |
| `findings` | `str` | ✔ | ต้องไม่ว่าง |
| `solution` | `str` | ✔ | ต้องไม่ว่าง |
| `labor_hours` | `float` | ✔ | > 0 |
| `actual_end_date` | `str \| None` | | default = ตอนนี้, ≥ actual_start_date, ห้ามเป็นอนาคต |
| `parts` | `list \| str \| None` | | อะไหล่ที่ **เพิ่ม** เข้าไป: `[{"spare_part": "FLT-AIR-01", "quantity": 1}]` รับเป็น JSON array หรือ JSON string ก็ได้ (form-encoded ส่งเป็น string) |

```bash
curl -s -b t1.jar -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_work_order.complete_maintenance \
  -H 'Content-Type: application/json' \
  -d '{"work_order": "MWO-2026-00007", "findings": "Intake filter clogged; pressure switch OK.",
       "solution": "Replaced the air filter and cleaned the intake.", "labor_hours": 1.5,
       "parts": [{"spare_part": "FLT-AIR-01", "quantity": 1}]}'
```

```json
{"message":{"name":"MWO-2026-00007","status":"Completed","docstatus":1,"machine":"CMP-002","maintenance_request":"MR-2026-00009","assigned_technician":"ft.tech1@example.com","actual_start_date":"2026-11-30 12:47:06.900872","actual_end_date":"2026-11-30 12:47:06.987208","total_labor_cost":525.0,"total_parts_cost":650.0,"total_cost":1175.0,"changed":true}}
```

คำนวณ: labor 1.5 ชม. × 350 = 525, อะไหล่ FLT-AIR-01 1 × 650 = 650, รวม 1,175

เรียกซ้ำด้วยข้อมูลอื่น → ไม่เขียนทับของเดิม:

```json
{"message":{"name":"MWO-2026-00007","status":"Completed","docstatus":1,"machine":"CMP-002","maintenance_request":"MR-2026-00009","assigned_technician":"ft.tech1@example.com","actual_start_date":"2026-11-30 12:47:06.900872","actual_end_date":"2026-11-30 12:47:06.987208","total_labor_cost":525.0,"total_parts_cost":650.0,"total_cost":1175.0,"changed":false}}
```

**Transaction**: action นี้เขียน 2 ครั้ง (save ข้อมูลช่าง แล้ว submit) ถ้า submit ล้มเหลว (เช่น ไม่ได้กรอก solution) การ save ครั้งแรกก็ถูก rollback ด้วย (`@atomic` → savepoint) จึงไม่มีข้อมูลค้างครึ่ง ๆ กลาง ๆ

Errors: `IncompleteWorkOrderError` (417, บอกครบทุก field ที่ขาด), `InvalidStatusTransitionError` (409), `ValidationError` (417, `parts` ผิดรูปแบบ/quantity ≤ 0/อะไหล่ inactive), `FrappeTypeError` (417, เช่น `labor_hours: "a lot"`), `PermissionError` (403)

#### `cancel_work_order` — POST

| Parameter | Type | Required | หมายเหตุ |
|---|---|---|---|
| `work_order` | `str` | ✔ | ชื่อ Work Order |
| `reason` | `str` | ✔ | เหตุผลยกเลิก ต้องไม่ว่างหรือมีแต่ช่องว่าง |

ผู้เรียกต้องมีสิทธิ์ `cancel` บน Work Order (Maintenance Manager) และยกเลิกได้เฉพาะงานที่ `Completed` แล้วเท่านั้น งาน `Draft` หรือ `Open` ให้ลบแทน การยกเลิกใช้ Workflow action `Cancel` เพื่อให้ controller และ `on_cancel()` ทำงานตามปกติ

```bash
curl -s -b mgr.jar -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_work_order.cancel_work_order \
  -H 'Content-Type: application/json' \
  -d '{"work_order": "<COMPLETED_WORK_ORDER>", "reason": "Recorded on the wrong machine."}'
```

เรียกซ้ำได้อย่างปลอดภัย แม้ส่ง reason ใหม่ ระบบจะไม่เขียนทับเหตุผลเดิม และตอบ `changed: false`:

```bash
curl -s -b mgr.jar -X POST \
  http://factory-training.localhost/api/method/factory_training.api.maintenance_work_order.cancel_work_order \
  -H 'Content-Type: application/json' \
  -d '{"work_order": "<SAME_WORK_ORDER>", "reason": "Retry with a different reason."}'
```

Response shape (ยังต้องทดสอบ curl/Postman จริงก่อนอ้างว่าเป็นผลรันจริง):

```json
{"message":{"name":"<WORK_ORDER>","status":"Cancelled","docstatus":2,"machine":"<MACHINE>","maintenance_request":"<REQUEST>","assigned_technician":"<TECHNICIAN>","actual_start_date":"<DATETIME>","actual_end_date":"<DATETIME>","total_labor_cost":0.0,"total_parts_cost":0.0,"total_cost":0.0,"changed":true}}
```

ครั้งที่สองจะได้ response เดิมโดย `changed` เป็น `false` และค่า `cancellation_reason` / `modified` ไม่เปลี่ยน

Errors: `PermissionError` (403: ไม่มีสิทธิ์ cancel; ตรวจสิทธิ์ก่อน idempotency), `DoesNotExistError` (404), `InvalidStatusTransitionError` (409: สถานะไม่ใช่ Completed), `ValidationError` (417: reason ว่าง) หาก workflow ล้มเหลว การบันทึก reason ก่อนหน้า rollback ทั้งหมดด้วย `@atomic`

### 4.4 Dashboard API

#### `get_summary` — GET

| Parameter | Type | Required | หมายเหตุ |
|---|---|---|---|
| `days_ahead` | `int \| None` | | 0–365 (default = Maintenance Settings › Remind Days Before = 7) |

ตัวเลขทุกส่วนคำนวณด้วย query ที่ใช้ permission ของผู้เรียก (`frappe.qb.get_query(..., ignore_permissions=False)`) ส่วนไหนผู้ใช้ไม่มีสิทธิ์อ่านจะไม่มี key นั้นเลย

**v1** (Manager) — ผลอยู่ใน `message`:

```bash
curl -s -b mgr.jar http://factory-training.localhost/api/method/factory_training.api.dashboard.get_summary
```

```json
{"message":{"generated_on":"2026-11-30",
 "requests_by_status":{"Approved":6,"Draft":1,"Open":1,"Rejected":1},
 "work_orders_by_status":{"Completed":3,"Draft":1,"In Progress":1,"Open":2},
 "top_machines_by_cost_this_month":[
   {"machine":"PRS-001","machine_name":"Hydraulic Press 100T","machine_category":"Hydraulic Press","work_orders":1,"labor_cost":2800.0,"parts_cost":4850.0,"total_cost":7650.0},
   {"machine":"CNC-001","machine_name":"CNC Lathe 1","machine_category":"CNC Machine","work_orders":1,"labor_cost":1925.0,"parts_cost":350.0,"total_cost":2275.0},
   {"machine":"CMP-002","machine_name":"Screw Air Compressor 2","machine_category":"Air Compressor","work_orders":1,"labor_cost":525.0,"parts_cost":650.0,"total_cost":1175.0}],
 "total_cost_this_month":11100.0,
 "machines_due":[{"name":"CNC-002","machine_name":"CNC Milling Center 2","location":"Plant A - Machining","status":"Active","next_maintenance_date":"2026-11-28"}]}}
```

**v2** (ช่าง `ft.tech1`, `days_ahead=14`) — ผลอยู่ใน `data` และ work order/cost นับเฉพาะงานของตัวเอง:

```bash
curl -s -b t1.jar "http://factory-training.localhost/api/v2/method/factory_training.api.dashboard.get_summary?days_ahead=14"
```

```json
{"data":{"generated_on":"2026-11-30",
 "requests_by_status":{"Approved":6,"Draft":1,"Open":1,"Rejected":1},
 "work_orders_by_status":{"Completed":2,"Open":2},
 "top_machines_by_cost_this_month":[
   {"machine":"CNC-001","machine_name":"CNC Lathe 1","machine_category":"CNC Machine","work_orders":1,"labor_cost":1925.0,"parts_cost":350.0,"total_cost":2275.0},
   {"machine":"CMP-002","machine_name":"Screw Air Compressor 2","machine_category":"Air Compressor","work_orders":1,"labor_cost":525.0,"parts_cost":650.0,"total_cost":1175.0}],
 "total_cost_this_month":3450.0,
 "machines_due":[
   {"name":"CNC-002","machine_name":"CNC Milling Center 2","location":"Plant A - Machining","status":"Active","next_maintenance_date":"2026-11-28"},
   {"name":"CNV-001","machine_name":"Assembly Conveyor Line 1","location":"Plant A - Assembly","status":"Active","next_maintenance_date":"2026-12-10"}]}}
```

(Maintenance User จะไม่มี key `work_orders_by_status` เพราะไม่มีสิทธิ์อ่าน work order — ทดสอบใน `test_operator_summary_has_no_work_order_section`)

### 4.5 Session API

#### `get_session_info` — GET **(shape)**

ใช้โดย Vue frontend เพื่อเลือกเมนู/ปุ่มที่จะแสดง (การซ่อนปุ่มเป็นแค่ UX — server ตรวจสิทธิ์ซ้ำทุก action)

```bash
curl -s -b mgr.jar http://factory-training.localhost/api/v2/method/factory_training.api.session.get_session_info
```

```json
{"data": {
  "user": "ft.manager@example.com",
  "full_name": "Prasert Manager",
  "roles": ["Maintenance Manager"],
  "is_manager": true,
  "is_technician": false
}}
```

(shape จาก `factory_training/api/session.py`: `roles` คืนเฉพาะ 4 maintenance roles และ `System Manager` ที่ผู้ใช้มี เรียงตามตัวอักษร; `is_manager` = มี Maintenance Manager หรือ System Manager)

---

## 5. Error Response และ HTTP Status

### 5.1 รูปแบบ error

**v1** (`/api/method/...`, `/api/resource/...`):

| key | ความหมาย |
|---|---|
| `exc_type` | ชื่อ exception class — **ใช้ key นี้ในโค้ด client** เช่น `if (r.exc_type === "DuplicateMaintenanceRequestError")` |
| `_server_messages` | JSON string ของ list ข้อความ (แต่ละอันเป็น JSON string อีกชั้น) สำหรับแสดงผู้ใช้ |
| `_error_message` | ข้อความสรุป (บาง error เช่น PermissionError) |
| `exception`, `exc` | traceback — **มีเฉพาะเมื่อ `developer_mode` เปิด** บน production จะไม่ส่งออกมา |
| `_exc_source` | app ที่โยน exception (เช่น `factory_training (app)`) |

**v2** (`/api/v2/...`):

```json
{"errors": [{"type": "<ExceptionClass>", "message": "...", "title": "...", "indicator": "red", "exception": "<traceback ถ้า developer_mode>"}]}
```

frappe-ui แปลง `errors[0]` เป็น `FrappeResponseError` (`error.type`, `error.message`) ให้อัตโนมัติ

### 5.2 ตาราง exception → HTTP status

| Exception | HTTP | เกิดเมื่อ | กำหนดที่ |
|---|---|---|---|
| `AuthenticationError` | 401 | token/password ผิด | Frappe |
| `PermissionError` | 403 | ไม่มีสิทธิ์ / Guest / เรียกด้วย HTTP method ที่ไม่อนุญาต | Frappe |
| `DoesNotExistError` | 404 | ไม่พบเอกสาร | Frappe |
| `InvalidStatusTransitionError` | 409 | สถานะปัจจุบันไม่อนุญาต action นี้ | `maintenance_management/exceptions.py` (`http_status_code = 409`) |
| `DuplicateMaintenanceRequestError` | 409 | เครื่องนี้มี request ที่ active อยู่แล้ว | `exceptions.py` |
| `DuplicateWorkOrderError` | 409 | request นี้มี work order ที่ยังไม่ cancel แล้ว | `exceptions.py` |
| `ValidationError` | 417 | กฎธุรกิจ/ข้อมูลไม่ถูกต้อง | Frappe |
| `IncompleteWorkOrderError` | 417 | complete โดยข้อมูลไม่ครบ | `exceptions.py` (subclass ของ ValidationError ไม่ได้เปลี่ยน status) |
| `InvalidTechnicianError`, `MachineNotServiceableError` | 417 | user ไม่ใช่ช่าง / เครื่อง Inactive หรือ Retired | `exceptions.py` |
| `NonNegativeError`, `MandatoryError`, `LinkValidationError` | 417 | ข้อกำหนดจาก DocType JSON | Frappe |
| `FrappeTypeError` | 417 | parameter ผิดชนิดตาม type hint | Frappe (`frappe/utils/typing_validations.py`) |
| `CSRFTokenError` | 400 | browser session ส่ง CSRF token ไม่ถูก | Frappe |

> ทำไมต้องมี exception class ของเราเอง? เพื่อให้ client และ test แยก “กฎข้อไหนล้ม” ได้จาก `exc_type` โดยไม่ต้อง parse ข้อความภาษาคน และใช้ `http_status_code` บอกความหมายแบบ HTTP (409 Conflict = ขัดกับสถานะปัจจุบัน)

### 5.3 ตัวอย่างจริงของแต่ละกลุ่ม

**403 PermissionError** — operator พยายาม approve:

```bash
curl -s -b op1.jar -X POST http://factory-training.localhost/api/method/factory_training.api.maintenance_request.approve_request \
  -H 'Content-Type: application/json' -d '{"request": "MR-2026-00007"}'
```

```json
{"exc_type": "PermissionError", "_server_messages": "[\"{\\\"message\\\":\\\"User <strong>ft.operator1@example.com</strong> does not have doctype access via role permission for document <strong>Maintenance Request</strong>\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Message\\\"}\"]", "_error_message": "No permission for Maintenance Request"}
```
HTTP 403

**403 Guest** (ไม่ได้ login):

```json
{"exc_type": "PermissionError", "_server_messages": "[\"{\\\"message\\\":\\\"<p>You are not permitted to access this resource. Login to access</p><div>Function <strong>factory_training.api.maintenance_request.create_request</strong> is not whitelisted.</div>\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Method Not Allowed\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"281f2e063ece79a23338931d105dfdea3788872cf18f9b8200e239fa\\\"}\"]"}
```
HTTP 403

**403 ผิด HTTP method** — เรียก endpoint ที่เป็น `methods=["POST"]` ด้วย GET:

```bash
curl -s -b mgr.jar "http://factory-training.localhost/api/method/factory_training.api.maintenance_request.approve_request?request=MR-2026-00007"
```

```json
{"exception": "<traceback trimmed>", "exc_type": "PermissionError", "exc": "<traceback trimmed>", "_server_messages": "[\"{\\\"message\\\":\\\"Not permitted\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Message\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"37995d8a14a35fd489c2e2a652bc0ed7b7fbfe48d0611a3989f9308d\\\"}\"]"}
```
HTTP 403 — นี่คือเหตุผลที่ action ต้องเป็น POST: GET ถูกเรียกได้ง่ายจากลิงก์, `<img src>` หรือ browser prefetch

**404 DoesNotExistError**:

```json
{"exc_type": "DoesNotExistError", "_server_messages": "[\"{\\\"message\\\":\\\"Maintenance Request MR-2026-99999 not found\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Message\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"736c99d322978c3a8054241a1bd39033f116ae439c1e06a639c06939\\\"}\"]"}
```
HTTP 404

**409 DuplicateMaintenanceRequestError** — CNC-001 มี MR-2026-00007 สถานะ Open อยู่แล้ว (v1):

```json
{"exception": "<traceback trimmed>", "exc_type": "DuplicateMaintenanceRequestError", "_exc_source": "factory_training (app)", "exc": "<traceback trimmed>", "_server_messages": "[\"{\\\"message\\\":\\\"Machine <strong>CNC-001</strong> already has an active maintenance request: <strong>MR-2026-00007</strong>\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Duplicate Request\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"a24526b988c88e41abc988402af29899be4a32fc34ebdde293cfcf32\\\"}\"]"}
```
HTTP 409

request เดียวกันผ่าน **v2** (`/api/v2/method/...`):

```json
{"errors": [{"type": "DuplicateMaintenanceRequestError", "exception": "<traceback trimmed>", "message": "Machine <strong>CNC-001</strong> already has an active maintenance request: <strong>MR-2026-00007</strong>", "as_table": false, "title": "Duplicate Request", "indicator": "red"}]}
```
HTTP 409

**409 InvalidStatusTransitionError** — complete work order ที่ยังเป็น Open:

```json
{"exception": "<traceback trimmed>", "exc_type": "InvalidStatusTransitionError", "_exc_source": "factory_training (app)", "exc": "<traceback trimmed>", "_server_messages": "[\"{\\\"message\\\":\\\"Cannot complete Maintenance Work Order <strong>MWO-2026-00004</strong>: status is <strong>Open</strong>, expected In Progress.\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Invalid Status\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"d9365dbf23a25fb69fac92719f995baed6c9c128105b7aee6f9897f4\\\"}\"]"}
```
HTTP 409

**417 ValidationError** — คำอธิบายปัญหาสั้นเกินไป:

```json
{"exception": "<traceback trimmed>", "exc_type": "ValidationError", "_exc_source": "factory_training (app)", "exc": "<traceback trimmed>", "_server_messages": "[\"{\\\"message\\\":\\\"Please describe the problem in at least 10 characters.\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Problem Description Too Short\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"1e059ea1a197be60011f31e5b5a0efb98ff04d140118eb7fd2fc7ddf\\\"}\"]"}
```
HTTP 417

**417 IncompleteWorkOrderError** — บอกทุก field ที่ขาดในครั้งเดียว:

```json
{"exception": "<traceback trimmed>", "exc_type": "IncompleteWorkOrderError", "_exc_source": "factory_training (app)", "exc": "<traceback trimmed>", "_server_messages": "[\"{\\\"message\\\":\\\"The work order cannot be completed. Missing: Solution, Labor Hours (greater than zero)\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Incomplete Work Order\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"f077d151dc63b99548e565248cfb0a3471aaca0adcd50c12fbc3e62d\\\"}\"]"}
```
HTTP 417

**417 ValidationError จาก input shape** (`parts: [{"quantity": 1}]` — ไม่มี spare_part):

```json
{"exception": "<traceback trimmed>", "exc_type": "ValidationError", "_exc_source": "factory_training (app)", "exc": "<traceback trimmed>", "_server_messages": "[\"{\\\"message\\\":\\\"parts[1] must be an object with a spare_part and a quantity.\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Message\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"5eeb38eb0f8b21a297c317c59566cf320cf92ab387eb156509eecb8b\\\"}\"]"}
```
HTTP 417

**417 FrappeTypeError** — `labor_hours: "a lot"` (type hint คือ `float`):

```json
{"exception": "<traceback trimmed>", "exc_type": "FrappeTypeError", "exc": "<traceback trimmed>"}
```
HTTP 417

**417 NonNegativeError** (REST API, `standard_cost: -5`) — v1 และ v2:

```json
{"exception":"frappe.exceptions.NonNegativeError: Value cannot be negative for Spare Part: <strong>Standard Cost</strong>","exc_type":"NonNegativeError","exc":"<traceback trimmed>","_server_messages":"[\"{\\\"message\\\":\\\"Value cannot be negative for Spare Part: <strong>Standard Cost</strong>\\\",\\\"as_table\\\":false,\\\"title\\\":\\\"Negative Value\\\",\\\"indicator\\\":\\\"red\\\",\\\"raise_exception\\\":1,\\\"__frappe_exc_id\\\":\\\"c0034584c0b7a12f37b882afd92c6650174741ed660243fb0c1e4a30\\\"}\"]"}
```

```json
{"errors":[{"type":"NonNegativeError","exception":"<traceback trimmed>","message":"Value cannot be negative for Spare Part: <strong>Standard Cost</strong>","as_table":false,"title":"Negative Value","indicator":"red"}]}
```
HTTP 417

---

## 6. Happy path แบบครบวงจร (curl script)

บันทึกเป็น `happy_path.sh` แล้วรันบนเครื่องที่เข้าถึง `factory-training.localhost` ได้ (ถ้า host name resolve ไม่ได้ ให้เปลี่ยน `B` เป็น `http://127.0.0.1` และเติม `-H 'Host: factory-training.localhost'` ทุกคำสั่ง) ต้องมี `python3` สำหรับดึงค่า `name` จาก JSON

```bash
#!/usr/bin/env bash
set -euo pipefail
B=http://factory-training.localhost
PW='Train#Factory2026'
MACHINE=${1:-CMP-002}   # เครื่องที่ยังไม่มี request สถานะ Draft/Open

login() {  # login <jar> <user>
  curl -s -c "$1" -X POST "$B/api/method/login" -H 'Content-Type: application/json' \
    -d "{\"usr\": \"$2\", \"pwd\": \"$PW\"}" > /dev/null
}
call() {   # call <jar> <dotted.method> <json-body>
  curl -s -b "$1" -X POST "$B/api/method/$2" -H 'Content-Type: application/json' -d "$3"
}
name_of() { python3 -c "import sys, json; print(json.load(sys.stdin)['message']['name'])"; }

login op.jar   ft.operator1@example.com
login mgr.jar  ft.manager@example.com
login tech.jar ft.tech1@example.com

echo "1) operator reports a problem"
MR=$(call op.jar factory_training.api.maintenance_request.create_request \
  "{\"machine\": \"$MACHINE\", \"priority\": \"High\", \"problem_description\": \"Compressor discharge pressure drops below 6 bar during the night shift.\"}" | name_of)
echo "   request: $MR"

echo "2) manager approves"
call mgr.jar factory_training.api.maintenance_request.approve_request \
  "{\"request\": \"$MR\", \"review_comment\": \"Check the intake filter and the pressure switch.\"}"; echo

echo "3) manager creates the work order and assigns a technician"
WO=$(call mgr.jar factory_training.api.maintenance_work_order.create_work_order \
  "{\"maintenance_request\": \"$MR\", \"assigned_technician\": \"ft.tech1@example.com\", \"work_description\": \"Inspect intake filter and pressure switch.\"}" | name_of)
echo "   work order: $WO"

echo "4) technician starts"
call tech.jar factory_training.api.maintenance_work_order.start_maintenance "{\"work_order\": \"$WO\"}"; echo

echo "5) technician completes with parts"
call tech.jar factory_training.api.maintenance_work_order.complete_maintenance \
  "{\"work_order\": \"$WO\", \"findings\": \"Intake filter clogged; pressure switch OK.\", \"solution\": \"Replaced the air filter and cleaned the intake.\", \"labor_hours\": 1.5, \"parts\": [{\"spare_part\": \"FLT-AIR-01\", \"quantity\": 1}]}"; echo

echo "6) dashboard (v2)"
curl -s -b mgr.jar "$B/api/v2/method/factory_training.api.dashboard.get_summary"; echo
```

ผลลัพธ์ที่ได้จริงจากการรันแต่ละขั้น (รอบที่ใช้จัดทำเอกสาร) คือ response ในหัวข้อ 4.2–4.4: `MR-2026-00009` (Open → Approved, docstatus 0 → 1) → `MWO-2026-00007` (Open → In Progress → Completed, total_cost 1175.0)

> รันซ้ำกับเครื่องเดิมได้ทันทีหลังรอบแรกเสร็จ เพราะ request เดิมเป็น Approved แล้ว (ไม่นับเป็น request ที่ active) แต่ถ้ารอบก่อนค้างที่ Open คุณจะได้ `DuplicateMaintenanceRequestError` — นั่นคือกฎทำงานถูกต้อง

ตรวจผลข้างเคียงหลัง complete:

```bash
curl -s -b mgr.jar -G "http://factory-training.localhost/api/resource/Machine/CMP-002" | python3 -m json.tool | grep -E '"(status|last_maintenance_date|next_maintenance_date)"'
```

Machine จะกลับเป็น `Active`, `last_maintenance_date` = วันนี้, `next_maintenance_date` = วันนี้ + `maintenance_interval_days` ของ Machine Category (Air Compressor = 180 วัน)

---

## 7. Postman

ไฟล์ collection: [`postman/factory_training.postman_collection.json`](postman/factory_training.postman_collection.json) (Postman Collection v2.1)

### วิธีใช้

1. Postman → **Import** → เลือกไฟล์ `docs/postman/factory_training.postman_collection.json`
2. Collection มีตัวแปร (แท็บ **Variables** ของ collection) — แก้ค่าได้ตามต้องการ:

| ตัวแปร | ค่าเริ่มต้น | ใช้ทำอะไร |
|---|---|---|
| `base_url` | `http://factory-training.localhost` | URL ของ site |
| `usr` / `pwd` | `ft.manager@example.com` / `Train#Factory2026` | user ที่ใช้ login |
| `api_key` / `api_secret` | (ว่าง) | ถ้าจะใช้ token auth |
| `machine` | `CMP-002` | เครื่องที่ใช้ทดลอง |
| `request` / `work_order` | (ว่าง) | test script ของ request “Create Request” / “Create Work Order” จะเติมค่าให้อัตโนมัติ |

3. **Session auth**: รัน `00 Auth / Login` ก่อน — Postman เก็บ cookie `sid` ให้อัตโนมัติ request ถัดไปจะใช้ session นั้น เปลี่ยน user โดยแก้ `usr` แล้วรัน Login ใหม่ (หรือ `Logout` ก่อน)
4. **Token auth**: ใส่ `api_key`/`api_secret` แล้วใช้ request ในโฟลเดอร์ `00 Auth / Who am I (token)` เป็นตัวอย่าง header `Authorization: token {{api_key}}:{{api_secret}}` — ใส่ header เดียวกันใน request อื่นได้
5. ลำดับ happy path: Login (operator) → Create Request → Login (manager) → Approve → Create Work Order → Login (technician `ft.tech1@example.com`) → Start → Complete → Dashboard

> Postman ไม่ได้เปิดหน้าเว็บ จึงไม่มี CSRF token ใน session — ไม่ต้องส่ง `X-Frappe-CSRF-Token`
> ถ้าเคยเปิด Desk ด้วย cookie เดียวกัน (เช่นใช้ Postman Interceptor) อาจได้ `CSRFTokenError` ให้ logout/login ใหม่ผ่าน API

---

## 8. Checklist สำหรับคนเขียน API ใหม่

- [ ] เป็น business action จริงหรือไม่? ถ้าเป็นแค่ CRUD → ใช้ REST API ของ Frappe
- [ ] `@frappe.whitelist(methods=["POST"])` สำหรับการเปลี่ยนข้อมูล, `["GET"]` สำหรับการอ่าน; ไม่ใช้ `allow_guest=True` ถ้าไม่จำเป็นจริง ๆ
- [ ] parameter ทุกตัวมี type hint (Frappe ตรวจให้)
- [ ] handler บาง: แปลง input → เรียก service **ตัวเดียว** → คืน dict ที่ key คงที่
- [ ] service ตรวจสิทธิ์ของ action (`doc.check_permission(...)` / `frappe.has_permission(..., throw=True)`) **ก่อน** idempotency shortcut
- [ ] เปลี่ยนข้อมูลผ่าน ORM (`save`, `submit`, `apply_workflow`) เท่านั้น ห้าม `frappe.db.set_value` ข้าม controller
- [ ] action ที่เขียนหลายครั้ง ใช้ `@atomic` และ **ห้าม** `frappe.db.commit()` ใน service
- [ ] error ที่ client ต้องแยกได้ → สร้าง exception class (กำหนด `http_status_code` ถ้าจำเป็น)
- [ ] ไม่รับค่าที่ server ต้องเป็นคนตั้ง (`requested_by`, `reviewed_by`, `unit_cost`, `status`)
- [ ] เขียน test: happy path, ไม่มีสิทธิ์, input ผิด, เรียกซ้ำ (ดู [TESTING_GUIDE.md](TESTING_GUIDE.md))
- [ ] อัปเดตเอกสารนี้ + Postman collection
