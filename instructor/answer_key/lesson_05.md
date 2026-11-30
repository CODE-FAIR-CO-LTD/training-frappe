# เฉลย Lesson 05: Creating Custom APIs

> สำหรับผู้สอนเท่านั้น

---

### 1. ทำไมไม่มี `create_machine` / `get_machine_list` ทั้งที่ Vue ต้องใช้?

**คำตอบ:** Frappe มี Native REST API ให้ทุก DocType แล้ว (`/api/resource/Machine`, `/api/v2/document/Machine`)
พร้อม permission, filters, fields, pagination และ frappe-ui `useList`/`useDoc`/`useNewDoc` ใช้ v2 endpoint เหล่านี้โดยตรง
เขียนเองเท่ากับทำซ้ำ + เสี่ยงลืม permission/validation — Custom API ใช้สำหรับ business action เท่านั้น

### 2. ถ้า `approve_request` รับ GET ได้ จะถูกโจมตีอย่างไร?

**คำตอบ:** Cross-Site Request Forgery แบบง่าย: ผู้โจมตีส่งอีเมล/เว็บที่มี `<img src="https://site/api/method/...approve_request?request=MR-...">`
เมื่อ manager ที่ login อยู่เปิด browser จะส่ง GET พร้อม cookie → อนุมัติโดยไม่รู้ตัว GET ยังถูก cache/prefetch/log ใน proxy ได้
`methods=["POST"]` + CSRF token ปิดช่องนี้ (Frappe ตอบ 403 `Not permitted` เมื่อเรียกด้วย method ที่ไม่อนุญาต)

- แข็งแรง: ระบุชื่อ CSRF และบอกว่า GET ต้องเป็น safe/idempotent ตามหลัก HTTP

### 3. `previous_status` ใน `approve_request` มีไว้ทำไม?

**คำตอบ:** เพื่อคำนวณ `changed` ใน response: client รู้ว่า "action นี้ทำให้เกิดการเปลี่ยนแปลง" หรือ "ทำไปแล้วก่อนหน้า"
(idempotent replay) ไม่มีค่านี้ client แยกไม่ได้ว่าการกดซ้ำ/retry ประสบผลหรือแค่ไม่มีอะไรเกิด เช่น จะแสดง toast
"อนุมัติแล้ว" ซ้ำ หรือบันทึกสถิติผิด

### 4. ทำไม `_parse_parts()` ตรวจแค่รูปร่าง ไม่ตรวจ quantity > 0?

**คำตอบ:** หลัก "อย่าซ้ำ validation": quantity > 0 เป็นกฎธุรกิจที่ต้องใช้กับทุกช่องทาง (Desk grid, REST API, service)
จึงอยู่ใน controller (`validate_parts()`) ถ้าใส่ใน API ด้วย จะมีสองที่ต้องดูแล และ Desk จะได้รับการตรวจแค่ที่เดียว
API ตรวจเฉพาะสิ่งที่เป็นความรับผิดชอบของ HTTP boundary: ชนิดข้อมูล/โครงสร้าง (JSON string vs list, key ที่ต้องมี)

### 5. v1 vs v2 response (สำเร็จ/error) — `useCall()` ใช้แบบไหน?

**คำตอบ:**
| | v1 (`/api/method/...`) | v2 (`/api/v2/method/...`) |
|---|---|---|
| สำเร็จ | `{"message": <return value>}` | `{"data": <return value>}` |
| error | `{"exc_type": "...", "_server_messages": "...", "exception": ..., "exc": traceback (dev)}` | `{"errors": [{"type": "...", "message": "...", "title": ...}]}` |

frappe-ui 1.2.0 `useCall/useList/useDoc/useNewDoc` อ่าน `data`/`errors` → ต้องใช้ **v2** URL (`/api/v2/method/...`)
ส่วน `call()` POST ไปที่ `/api/method/...` (v1) และคืน `message` (ตรวจแล้วใน `node_modules/frappe-ui/src`)

### 6. ประโยชน์ของ `http_status_code = 409` ใน `DuplicateWorkOrderError`

**คำตอบ:** client (และ proxy/monitoring) แยกได้ด้วย status code ว่าเป็น "ขัดแย้งกับสถานะปัจจุบัน" ไม่ใช่ input ผิดรูปแบบ
เช่น frontend แสดง "มีใบสั่งงานอยู่แล้ว — เปิดดู" แทน "ข้อมูลผิด" และ retry logic รู้ว่า retry ซ้ำไม่ช่วย
ร่วมกับ `exc_type` ทำให้ไม่ต้อง parse ข้อความภาษาคน (ซึ่งเปลี่ยนตามภาษา/แปล)

### 7. ทำไม curl POST ได้โดยไม่ส่ง CSRF แต่ Vue ต้องส่ง?

**คำตอบ:** `validate_csrf_token()` (`frappe/auth.py`) ตรวจเฉพาะเมื่อ session มี `csrf_token` เก็บอยู่
session ที่สร้างจาก `/api/method/login` ด้วย curl ยังไม่มี token (token ถูกสร้างเมื่อ boot หน้า Desk หรือ `/maintenance`
— `www/maintenance.py` เรียก `frappe.sessions.get_csrf_token()`) เมื่อ browser เปิดหน้าเหล่านี้ session มี token แล้ว
ทุก POST ที่ใช้ cookie ต้องส่ง `X-Frappe-CSRF-Token` (frappe-ui ส่งจาก `window.csrf_token`)
ระบบภายนอกควรใช้ API key (`Authorization: token key:secret`) แทน cookie

- อ่อน: "curl ไม่ต้องใช้ CSRF"
- แข็งแรง: อธิบายได้ว่าเป็นคุณสมบัติของ session ไม่ใช่ของ client

### 8. service throw หลัง `doc.save()` ใน HTTP request — ข้อมูลที่ save ไปเป็นอย่างไร?

**คำตอบ:** ถูก rollback ทั้งหมด: Frappe ห่อทั้ง request ใน transaction เดียว และ rollback เมื่อมี exception หลุดออกจาก handler
(`frappe.app` → `frappe.db.rollback()`) นอกจากนี้ service ที่มี `@atomic` จะ rollback ไปที่ savepoint ทันที
ซึ่งสำคัญในกรณีที่ผู้เรียก catch exception เอง (loop, job, test)

### 9. `test_operator_cannot_approve_even_an_already_approved_request` ป้องกัน bug แบบไหน?

**คำตอบ:** bug ที่ "ทางลัด idempotency" อยู่ก่อนการตรวจสิทธิ์ — ถ้าเขียน `if doc.status == Approved: return doc` ก่อน
`check_permission` ผู้ไม่มีสิทธิ์จะได้ 200 + ข้อมูลเอกสาร (information leak) และทำให้เข้าใจผิดว่ามีสิทธิ์
`_get_for_action()` จึงตรวจสิทธิ์ก่อนเสมอ

---

## หมายเหตุสำหรับผู้สอน
- ขั้นที่ 3 ของบทเรียนสร้างข้อมูลจริงบน site ฝึก — หลังจบ cohort ใช้ `reset_sample_data` + `create_sample_data` ได้
- ตรวจ Postman collection ใน PR ของ EX07: ห้ามมี api_secret ฝังใน collection ที่ commit
