# Lesson 05: Creating Custom APIs

> ระยะเวลาโดยประมาณ: 5–6 ชั่วโมง · ต้องผ่านก่อน: [Lesson 04](lesson_04.md)
> อ่านประกอบ: [API_DOCUMENTATION.md](../API_DOCUMENTATION.md) (endpoint ครบทุกตัวพร้อมตัวอย่าง request/response)

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ คุณจะสามารถ:

1. แยกได้ว่างานไหนใช้ **Native REST API** ของ Frappe และงานไหนต้องเขียน **Custom Whitelisted API**
2. เขียน API ด้วย `@frappe.whitelist(methods=[...])` พร้อม type hints ที่ Frappe ตรวจให้
3. ออกแบบ response ที่คาดเดาได้ และ error ที่ client แยกแยะได้ (exception class + HTTP status)
4. อธิบายความต่างของ endpoint v1 (`/api/method`, `/api/resource`) และ v2 (`/api/v2/...`)
5. ทดสอบ API ด้วย curl และ Postman ทั้งแบบ session cookie และ API key/secret
6. เขียน API handler แบบ "บาง" (thin) ที่เรียก service function และอธิบายได้ว่าทำไม

---

## 2. แนวคิด (Concepts)

### 2.1 Native REST API — ได้มาฟรีจาก DocType

ทุก DocType มี CRUD API อัตโนมัติ **ใช้ permission ชุดเดียวกับ Desk**:

| งาน | v1 | v2 |
|---|---|---|
| list (filter, fields, pagination) | `GET /api/resource/Machine?fields=[...]&filters=[...]&limit_start=0&limit_page_length=20` | `GET /api/v2/document/Machine?fields=[...]&filters={...}&start=0&limit=20` |
| อ่าน 1 รายการ | `GET /api/resource/Machine/CNC-001` | `GET /api/v2/document/Machine/CNC-001` |
| สร้าง | `POST /api/resource/Machine` | `POST /api/v2/document/Machine` |
| แก้ | `PUT /api/resource/Machine/CNC-001` | `PATCH` / `PUT /api/v2/document/Machine/CNC-001` |
| ลบ | `DELETE /api/resource/Machine/CNC-001` | `DELETE /api/v2/document/Machine/CNC-001` |

ตัวอย่างจริง (login เป็น `ft.operator1@example.com`):

```text
GET /api/resource/Maintenance Request?fields=["name","status"]&limit_page_length=3
→ 200 {"data":[{"name":"MR-2026-00001","status":"Approved"},{"name":"MR-2026-00002","status":"Approved"},{"name":"MR-2026-00004","status":"Approved"}]}

GET /api/v2/document/Maintenance Request?fields=["name","status"]&limit=3
→ 200 {"has_next_page":true,"data":[{"name":"MR-2026-00001","status":"Approved"}, ...]}
```

สังเกตว่า operator1 ไม่เห็น `MR-2026-00003` — เพราะ **If Owner** ใน Role Permission (Lesson 06) ทำงานกับ REST API ด้วย
นี่คือเหตุผลที่หลักสูตรนี้ **ไม่เขียน API CRUD เอง**: เขียนเองเท่ากับต้องทำ permission, filter, pagination ซ้ำ
และเสี่ยงลืมจุดใดจุดหนึ่ง

### 2.2 เมื่อไรต้องเขียน Custom API

เขียนเมื่อเป็น **business action** ที่ CRUD ธรรมดาทำไม่ได้หรือทำได้ไม่ปลอดภัย:

| ลักษณะ | ตัวอย่างในแอป |
|---|---|
| เปลี่ยนสถานะตามกฎ (workflow transition) | `approve_request`, `start_maintenance`, `complete_maintenance` |
| ทำหลายขั้นในครั้งเดียว (atomic) | `create_work_order` (insert + assign + release) |
| idempotent action ที่กดซ้ำได้ปลอดภัย | ทุก action ใน `api/maintenance_work_order.py` คืน `"changed": false` เมื่อทำไปแล้ว |
| ข้อมูลสรุป/aggregate ที่ไม่ใช่ document | `dashboard.get_summary` |

### 2.3 `@frappe.whitelist()` — ประตูเดียวสู่ HTTP

ฟังก์ชัน Python ทั่วไป **เรียกผ่าน HTTP ไม่ได้** จนกว่าจะติด decorator `@frappe.whitelist()`
URL คือ dotted path ของฟังก์ชัน:

```text
POST /api/method/factory_training.api.maintenance_request.approve_request      (v1 → {"message": ...})
POST /api/v2/method/factory_training.api.maintenance_request.approve_request   (v2 → {"data": ...})
```

พารามิเตอร์ของ decorator:

| พารามิเตอร์ | ความหมาย | ในแอปนี้ |
|---|---|---|
| `methods=["POST"]` | อนุญาตเฉพาะ HTTP method ที่ระบุ | action ที่เปลี่ยนข้อมูล = `POST`, อ่าน = `GET` |
| `allow_guest=True` | ผู้ที่ไม่ได้ login เรียกได้ | **ไม่ใช้เลย** — ทุก API ต้อง login |
| `xss_safe=True` | ไม่ sanitize HTML ใน response | ไม่ใช้ |

**ทำไม action ต้องเป็น POST?** GET ถูกเรียกได้จากลิงก์, `<img src=...>`, การ prefetch ของ browser
ถ้า `approve_request` รับ GET ได้ แค่หลอกให้ manager เปิดหน้าเว็บที่มีรูปชี้ไป URL นั้นก็ approve ได้แล้ว
ผลจริงเมื่อเรียก action ด้วย GET:

```text
GET /api/method/factory_training.api.maintenance_request.approve_request?request=MR-2026-00007
→ 403 {"exc_type": "PermissionError", "exception": "frappe.exceptions.PermissionError: Not permitted", ...}
```

### 2.4 Type hints คือสัญญา (และ Frappe ตรวจให้)

```python
@frappe.whitelist(methods=["GET"])
def get_summary(days_ahead: int | None = None) -> dict:
```

Frappe v16 ตรวจชนิดของ argument ตาม type hint **ก่อน** ฟังก์ชันจะทำงาน (`frappe/utils/typing_validations.py`):

```text
GET /api/method/factory_training.api.dashboard.get_summary?days_ahead=abc
→ 417 {"exc_type": "FrappeTypeError",
       "exception": "frappe.exceptions.FrappeTypeError: Argument 'days_ahead' in 'factory_training.api.dashboard.get_summary'
                     should be of type 'int | None' but got 'str' instead."}
```

ค่าใน query string เป็น string เสมอ Frappe แปลง `"7"` → `7` ให้ แต่ `"abc"` แปลงไม่ได้จึงปฏิเสธ
สำหรับข้อมูลซับซ้อน (list ของ dict) ที่อาจมาเป็น JSON string จาก form-encoded request ให้รับเป็น `list | str`
แล้ว `frappe.parse_json()` เอง — ดู `_parse_parts()` ใน `api/maintenance_work_order.py`

### 2.5 Thin handler → Service → Controller

```python
# factory_training/api/maintenance_request.py
@frappe.whitelist(methods=["POST"])
def approve_request(request: str, review_comment: str | None = None) -> dict:
    """Approve an Open request. Calling it again on an approved request changes nothing."""
    previous_status = frappe.db.get_value(MAINTENANCE_REQUEST, request, "status")
    doc = maintenance_service.approve_maintenance_request(request, review_comment=review_comment)
    return request_response(doc, changed=doc.status != previous_status)
```

```mermaid
sequenceDiagram
    participant C as Client (curl / Vue / Postman)
    participant A as api/maintenance_request.py
    participant S as services/maintenance_service.py
    participant W as apply_workflow (Frappe)
    participant D as MaintenanceRequest controller
    C->>A: POST approve_request {request}
    A->>S: approve_maintenance_request(request)
    S->>S: check_permission("submit"), idempotency, status == Open
    S->>W: apply_workflow(doc, "Approve")
    W->>D: doc.submit() → validate, before_submit (reviewed_by)
    D-->>W: ok / frappe.throw(...)
    W-->>S: doc
    S-->>A: doc
    A-->>C: {"message": {"name":..., "status":"Approved", "changed": true}}
```

ทำไม handler ต้องบาง:
- **กฎอยู่ที่เดียว**: Desk ปุ่ม "Approve" ไม่ผ่าน API ของเรา ถ้ากฎอยู่ใน API ปุ่มใน Desk จะข้ามกฎ
- **ทดสอบง่าย**: service ถูกเรียกจาก test, script, background job ได้โดยไม่ต้องจำลอง HTTP
- **API เปลี่ยนได้โดยไม่แตะกฎ**: เพิ่ม API v2, GraphQL หรือ webhook ใหม่ได้ เรียก service เดิม

หน้าที่ของ handler จึงเหลือ: รับ/ตรวจ "รูปร่าง" ของ input, เรียก service หนึ่งตัว, จัดรูป response
(`api/_responses.py` คืนเฉพาะ key ที่ตกลงไว้ — เพิ่ม field ใน DocType ภายหลังไม่ทำให้ client พัง)

### 2.6 Error handling: ใช้ exception ไม่ใช่ `return {"error": ...}`

| สิ่งที่เกิด | ทำอะไร | HTTP status |
|---|---|---|
| ไม่มีสิทธิ์ | `frappe.throw(..., frappe.PermissionError)` หรือ `doc.check_permission()` | 403 |
| ไม่พบ document | `frappe.DoesNotExistError` (get_doc โยนให้เอง) | 404 |
| ผิดกฎธุรกิจ | `frappe.throw(...)` → `ValidationError` | 417 |
| สถานะขัดแย้ง / ซ้ำ | exception ของเราใน `exceptions.py` ที่ตั้ง `http_status_code = 409` | 409 |
| ชนิด argument ผิด | Frappe โยน `FrappeTypeError` ให้ | 417 |

เมื่อ exception หลุดจากฟังก์ชัน Frappe จะ **rollback transaction** ทั้ง request และส่ง error กลับในรูปแบบมาตรฐาน:

```text
# v1 — operator พยายาม approve
POST /api/method/factory_training.api.maintenance_request.approve_request
→ 403 {"exc_type":"PermissionError",
       "_server_messages":"[\"{\\\"message\\\":\\\"User <strong>ft.operator1@example.com</strong> does not have doctype access via role permission for document <strong>Maintenance Request</strong>\\\", ...}\"]",
       "_error_message":"No permission for Maintenance Request"}

# v2 — request เดียวกัน
POST /api/v2/method/factory_training.api.maintenance_request.approve_request
→ 403 {"errors":[{"type":"PermissionError","message":"User <strong>ft.operator1@example.com</strong> does not have doctype access ...","title":"Message"}]}
```

`exc_type` (v1) / `errors[0].type` (v2) คือสิ่งที่ client ใช้ตัดสินใจ เช่น `DuplicateMaintenanceRequestError`
→ แสดง "มีคนแจ้งปัญหานี้แล้ว" ใน developer mode response จะมี traceback (`exc`) ติดมาด้วย — บน production จะไม่มี

**ห้าม** `try: ... except Exception: return {"ok": False}` — client จะได้ HTTP 200 พร้อมข้อมูลที่ยังไม่ถูก rollback

### 2.7 Authentication: cookie, CSRF และ API key

| วิธี | ใช้เมื่อ | วิธีส่ง |
|---|---|---|
| Session cookie | browser (Desk, Vue frontend), ทดลองด้วย curl | `POST /api/method/login` แล้วเก็บ cookie `sid` |
| API key + secret | ระบบอื่น, script, Postman | header `Authorization: token <api_key>:<api_secret>` |

**CSRF:** เมื่อ browser เปิด Desk หรือหน้า `/maintenance` Frappe สร้าง CSRF token เก็บไว้ใน session
หลังจากนั้นทุก `POST/PUT/DELETE` ที่ใช้ cookie ต้องส่ง header `X-Frappe-CSRF-Token` ด้วย
(frappe-ui ทำให้อัตโนมัติจาก `window.csrf_token`) session ที่ได้จาก `/api/method/login` ด้วย curl ยังไม่มี token
จึง POST ได้โดยไม่ต้องส่ง — ดูเงื่อนไขจริงใน `validate_csrf_token()` ที่ `apps/frappe/frappe/auth.py`
สำหรับระบบภายนอกให้ใช้ API key (ไม่มีเรื่อง CSRF และ revoke ได้รายผู้ใช้)

สร้าง API key: Desk → `/app/user/ft.manager@example.com` → ส่วน **API Access** → **Generate Keys**
(secret แสดงครั้งเดียว — เก็บไว้ให้ดี)

### 2.8 Logging

service ใช้ `logger = frappe.logger("factory_training")` เขียนลง `logs/factory_training.log` ใน bench:

```python
logger.info(f"Maintenance Request {doc.name} approved by {frappe.session.user}")
```

log สิ่งที่ช่วยตามรอย (ใคร ทำอะไร กับเอกสารไหน) — **ห้าม log รหัสผ่าน, token, ข้อมูลส่วนบุคคลเกินจำเป็น**
error ที่ไม่ได้ตั้งใจ Frappe บันทึกเองใน DocType **Error Log** และ `frappe.log`

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

- [`factory_training/api/__init__.py`](../../factory_training/api/__init__.py) — หลักการของชั้น API
- [`factory_training/api/maintenance_request.py`](../../factory_training/api/maintenance_request.py) — `create_request`, `approve_request`, `reject_request`
- [`factory_training/api/maintenance_work_order.py`](../../factory_training/api/maintenance_work_order.py) — 4 actions + `_parse_parts()`
- [`factory_training/api/dashboard.py`](../../factory_training/api/dashboard.py) — GET API + validation ของ argument
- [`factory_training/api/_responses.py`](../../factory_training/api/_responses.py) — รูปร่าง response
- [`maintenance_management/exceptions.py`](../../factory_training/maintenance_management/exceptions.py) — exception + `http_status_code`
- [`maintenance_management/services/maintenance_service.py`](../../factory_training/maintenance_management/services/maintenance_service.py) — ฝั่งที่ API เรียก
- [`maintenance_management/tests/test_api.py`](../../factory_training/maintenance_management/tests/test_api.py) — test ของ API (response, methods, guest, types)
- `apps/frappe/frappe/handler.py`, `apps/frappe/frappe/api/v1.py`, `apps/frappe/frappe/api/v2.py` (ใน bench)

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

ตัวอย่าง curl ด้านล่างรันจากเครื่องของคุณ (host) ไปที่ `http://factory-training.localhost`
ถ้าใช้ bench ปกติ (ไม่ใช้ Frappe Manager) เปลี่ยนเป็น `http://localhost:8000` และใส่ header `Host` ตามชื่อ site

### ขั้นที่ 1 — Login และเก็บ cookie

```bash
H=http://factory-training.localhost
curl -s -c manager.txt -X POST $H/api/method/login \
  -H "Content-Type: application/json" \
  -d '{"usr": "ft.manager@example.com", "pwd": "Train#Factory2026"}'
# {"message":"Logged In","home_page":"desk","full_name":"Prasert Manager"}

curl -s -c operator.txt -X POST $H/api/method/login \
  -H "Content-Type: application/json" \
  -d '{"usr": "ft.operator1@example.com", "pwd": "Train#Factory2026"}'
```

### ขั้นที่ 2 — เรียก GET API (v1 vs v2)

```bash
curl -s -b manager.txt "$H/api/method/factory_training.api.dashboard.get_summary?days_ahead=7"
# {"message":{"generated_on":"2026-11-30","requests_by_status":{"Approved":5,...},"work_orders_by_status":{...}, ...}}

curl -s -b manager.txt "$H/api/v2/method/factory_training.api.dashboard.get_summary?days_ahead=7"
# {"data":{"generated_on":"2026-11-30", ...}}
```

ลองเรียกด้วย cookie ของ operator — สังเกตว่า response **ไม่มี** `work_orders_by_status`
(`get_dashboard_summary()` ใส่แต่ละส่วนเฉพาะเมื่อผู้ใช้มีสิทธิ์อ่าน DocType นั้น)

### ขั้นที่ 3 — เดิน business flow ผ่าน API

```bash
# 1) operator แจ้งปัญหา
curl -s -b operator.txt -X POST $H/api/method/factory_training.api.maintenance_request.create_request \
  -H "Content-Type: application/json" \
  -d '{"machine": "CNV-001", "problem_description": "Belt is slipping at station 2 during startup.", "priority": "High"}'
# {"message":{"name":"MR-2026-000NN","status":"Open","docstatus":0,"machine":"CNV-001","priority":"High",
#             "requested_by":"ft.operator1@example.com","reviewed_by":null,"changed":true}}

# 2) operator พยายาม approve เอง → 403
curl -s -w "\nHTTP %{http_code}\n" -b operator.txt -X POST \
  $H/api/method/factory_training.api.maintenance_request.approve_request \
  -H "Content-Type: application/json" -d '{"request": "MR-2026-000NN"}'

# 3) manager approve → changed: true, กดซ้ำ → changed: false (idempotent)
curl -s -b manager.txt -X POST $H/api/method/factory_training.api.maintenance_request.approve_request \
  -H "Content-Type: application/json" -d '{"request": "MR-2026-000NN", "review_comment": "Check belt tension."}'
```

> ถ้าขั้นที่ 1 ได้ `409` + `DuplicateMaintenanceRequestError` แปลว่าเครื่องนี้มี request ที่ Open อยู่แล้ว
> (ตั้งใจ — กฎกันแจ้งซ้ำ) ให้เปลี่ยน `machine` เป็นเครื่องอื่น

ทำต่อจนครบ flow ด้วย `create_work_order` → `start_maintenance` (login เป็น technician) → `complete_maintenance`
โดยดู parameter และตัวอย่างจาก [API_DOCUMENTATION.md](../API_DOCUMENTATION.md)

### ขั้นที่ 4 — ทำให้ API ปฏิเสธ แล้วอ่าน error

| ลองทำ | คาดว่าจะได้ |
|---|---|
| เรียก `approve_request` ด้วย GET | 403 `PermissionError: Not permitted` |
| `get_summary?days_ahead=abc` | 417 `FrappeTypeError` |
| `get_summary?days_ahead=1000` | 417 `ValidationError: days_ahead must be between 0 and 365` |
| `create_request` โดยไม่ login (ไม่ส่ง cookie) | 403 + ข้อความ "not whitelisted" (สำหรับ Guest) |
| `create_request` ด้วย `problem_description` สั้นกว่า 10 ตัวอักษร | 417 `ValidationError` จาก controller |
| `complete_maintenance` ด้วย `parts` = `'[{"quantity": 1}]'` | 417 `parts[1] must be an object with a spare_part and a quantity.` |

### ขั้นที่ 5 — Postman

1. สร้าง Environment: `base_url = http://factory-training.localhost`
2. Request `POST {{base_url}}/api/method/login` body raw JSON `{"usr": "...", "pwd": "..."}` — Postman เก็บ cookie ให้อัตโนมัติ
3. หรือใช้ API key: แท็บ Authorization → Type **No Auth** แล้วเพิ่ม header `Authorization: token {{api_key}}:{{api_secret}}`
4. สร้าง Collection "Factory Training" แยก folder ตาม API module และบันทึกตัวอย่าง response (Save as example)
5. Export collection เก็บไว้ใน PR ของ EX07 (ไม่ต้องใส่ secret)

### ขั้นที่ 6 — อ่าน test ของ API

เปิด `maintenance_management/tests/test_api.py` แล้วดู 3 test นี้ — เป็นแม่แบบที่คุณจะใช้ใน EX07/EX08/EX15:

```python
def test_http_methods_are_restricted(self):
    ...
    self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[fn], ["POST"], fn.__name__)

def test_guest_cannot_call_business_apis(self):
    with self.set_user("Guest"):
        ...
        with self.assertRaises(frappe.PermissionError):
            frappe.is_whitelisted(fn)

def test_operator_cannot_approve_even_an_already_approved_request(self):
    # Permission is checked before the idempotency shortcut.
```

รันเฉพาะไฟล์นี้:

```bash
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_api
```

---

## 5. แบบฝึกหัด (Practical Exercises)

### Drill 5.1 — จำแนก API
สำหรับแต่ละความต้องการ ตอบว่าใช้ Native REST หรือ Custom API และเหตุผล:
1. หน้าจอแสดงรายการ Spare Part ที่ active เรียงตามชื่อ
2. ปุ่ม "ปิดงาน" ที่ต้องบันทึก findings, solution, parts แล้ว submit
3. แก้เบอร์ serial ของเครื่องจักร
4. สรุปจำนวน work order แยกตาม technician

**ผลลัพธ์ที่คาดหวัง:** 1 Native, 2 Custom (`complete_maintenance`), 3 Native (PUT), 4 Custom หรือ Report (aggregate)

### Drill 5.2 — idempotency
เรียก `create_work_order` สองครั้งด้วย request เดิม เปรียบเทียบ `name` และ `changed` ของสองครั้ง

**ผลลัพธ์ที่คาดหวัง:** `name` เดียวกัน, ครั้งแรก `changed: true`, ครั้งที่สอง `changed: false`, ใน Desk มี work order เดียว

### Drill 5.3 — เขียน API ร่าง (ไม่ต้อง commit)
บนกระดาษ เขียน signature และ decorator ของ API "ดูรายการ spare part ที่ใช้กับเครื่อง X"
ต้องตอบ: HTTP method อะไร, type hints, ใช้ `get_list` หรือ `get_all`, response มี key อะไร

**ผลลัพธ์ที่คาดหวัง:** `@frappe.whitelist(methods=["GET"])`, `machine: str`, query ที่เคารพสิทธิ์, response เป็น list ของ dict ที่ key ตายตัว

### แบบฝึกหัดหลัก
- [EX07 — Machine history API](practice/ex07-machine-history-api.md)
- [EX15 — Idempotent cancel work order](practice/ex15-idempotent-cancel-work-order.md) (Advanced — ทำหลัง Lesson 07 ก็ได้)

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- เดิน flow Request → Approve → Work Order → Start → Complete ผ่าน curl ได้ครบด้วยตัวเอง
- Postman collection ที่มีทุก endpoint ของแอป + ตัวอย่าง response
- อธิบาย error response ทั้ง v1 และ v2 และ HTTP status ของแต่ละชนิด exception ได้
- EX07 ผ่าน exercise test

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ผลเสีย | ทางที่ถูก |
|---|---|---|
| เขียน `get_machines()`, `create_machine()` เอง | ทำซ้ำสิ่งที่ Frappe มี และมักลืม permission | ใช้ `/api/resource` หรือ `/api/v2/document` |
| `@frappe.whitelist()` โดยไม่ระบุ `methods` กับ action ที่เปลี่ยนข้อมูล | เรียกด้วย GET ได้ (CSRF/link attack) | `methods=["POST"]` |
| `allow_guest=True` "เพื่อให้ทดสอบง่าย" | ใครก็เรียกได้โดยไม่ login | login หรือใช้ API key ในการทดสอบ |
| ใส่กฎธุรกิจทั้งหมดใน API handler | Desk / script / job ข้ามกฎ | handler บาง, กฎใน controller/service |
| `except Exception: return {"success": False}` | HTTP 200 + transaction ไม่ rollback + client แยก error ไม่ได้ | ปล่อย exception (ใช้ `frappe.throw` + exception class) |
| คืน `doc.as_dict()` ทั้งก้อน | ส่ง field ที่ไม่ควรเห็น, contract เปลี่ยนเมื่อเพิ่ม field | คืนเฉพาะ key ที่ตกลง (`_responses.py`) |
| ไม่มี type hints | รับค่าผิดชนิดเข้า business logic | ใส่ type hints ทุก argument |
| ใช้ `frappe.get_all` ใน GET API | ข้อมูลรั่วข้ามสิทธิ์ | `frappe.get_list` / `get_query(..., ignore_permissions=False)` |
| `frappe.db.commit()` ใน API | ถ้าขั้นต่อไป fail ข้อมูลครึ่งทางถูกบันทึก | ปล่อยให้ Frappe commit ตอนจบ request |
| ทดสอบแค่ "happy path" | ช่องโหว่ permission ไม่ถูกจับ | test ทั้ง unauthorized, wrong method, wrong type, duplicate |

---

## 8. คำถามทบทวน (Knowledge Check)

> คำตอบอยู่ที่ `instructor/answer_key/lesson_05.md`

1. ทำไมแอปนี้จึงไม่มี API `create_machine` หรือ `get_machine_list` ทั้งที่หน้าจอ Vue ต้องใช้ข้อมูลเหล่านี้?
2. อธิบายการโจมตีที่เป็นไปได้ถ้า `approve_request` อนุญาต GET
3. `approve_request` อ่าน `previous_status` ก่อนเรียก service เพื่ออะไร? ถ้าไม่มี client จะเสียข้อมูลอะไร?
4. ทำไม `_parse_parts()` ตรวจเฉพาะ "รูปร่าง" ของ input (list, มี spare_part, quantity เป็นตัวเลข) แต่ไม่ตรวจ quantity > 0?
5. response ของ v1 และ v2 ต่างกันอย่างไรทั้งกรณีสำเร็จและกรณี error? frappe-ui `useCall()` ต้องใช้แบบไหน?
6. `DuplicateWorkOrderError` ตั้ง `http_status_code = 409` ประโยชน์ต่อ client คืออะไรเมื่อเทียบกับ 417 ทั่วไป?
7. ทำไม curl ที่ login ด้วย `/api/method/login` จึง POST ได้โดยไม่ส่ง CSRF token แต่ Vue frontend ต้องส่ง?
8. ถ้า service โยน exception หลังจาก `doc.save()` ไปแล้วหนึ่งครั้งในระหว่าง HTTP request ข้อมูลที่ save ไปจะเป็นอย่างไร? เพราะอะไร?
9. `test_operator_cannot_approve_even_an_already_approved_request` ป้องกัน bug แบบไหน?

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] เดิน business flow ครบผ่าน curl และ Postman
- [ ] ทำให้เกิด error ครบทุกแถวในตารางขั้นที่ 4 และอธิบายได้
- [ ] อธิบายเหตุผลของ thin handler → service → controller ได้ด้วยตัวอย่าง
- [ ] EX07 ผ่าน (exercise test + baseline + ruff), PR มี curl/Postman example
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 7 จาก 9 ข้อ
