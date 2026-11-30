# Answer Key — Lesson 09: Vue 3 and Frappe UI

> สำหรับผู้สอนเท่านั้น · คำตอบอ้างอิงโค้ดจริงใน `frontend/` และ frappe-ui 1.2.0

## ข้อ 1 — ทำไม "อนุมัติ" ใช้ `call()` แต่ "เพิ่มอะไหล่" ใช้ `useNewDoc()`

**คำตอบ:** การเพิ่มอะไหล่คือการ insert เอกสาร master ธรรมดา — กฎทั้งหมด (code ไม่ซ้ำ, ราคาไม่ติดลบ, รูปแบบ code)
อยู่ใน DocType JSON + `SparePart.validate()` ซึ่งทำงานอัตโนมัติกับ REST insert (`POST /api/v2/document/Spare Part`)
ส่วน "อนุมัติ" เป็น business action: ต้องผ่าน Workflow transition (ตรวจ role + self-approval),
submit เอกสาร (docstatus 0 → 1), บันทึก `reviewed_by/reviewed_date`, และ enqueue notification
ทั้งหมดอยู่ใน `maintenance_service.approve_maintenance_request()` (มี `@atomic` และ idempotency)
ถ้าใช้ generic update จะข้าม service และ controller จะปฏิเสธ (`InvalidStatusTransitionError`)

**คำตอบที่ดี:** พูดถึง "business action vs CRUD" และชี้ว่ากฎยังอยู่ที่ server ทั้งสองกรณี
**คำตอบอ่อน:** "เพราะ call() ใช้ง่ายกว่า" — ไม่เข้าใจเหตุผลเชิงสถาปัตยกรรม

## ข้อ 2 — `useCall` vs `call()`

| | `call()` | `useCall()` |
|---|---|---|
| รูปแบบ | function → Promise | composable → reactive object (`data`, `loading`, `error`, `reload`) |
| HTTP method | POST เสมอ | กำหนดได้ (`method`, default GET) |
| URL | dotted path → `/api/method/<path>` (v1) | URL เต็มที่เรากำหนด — ต้องเป็น `/api/v2/...` |
| Response | resolve ด้วย `message` | อ่าน `data` จาก `{data: ...}` |
| Error | reject ด้วย error ที่มี `exc_type`, `messages[]` | `error` เป็น `FrappeResponseError` (`type`, `title`, `message`) |

อ้างอิง: `node_modules/frappe-ui/src/utils/call.ts`, `src/data-fetching/useCall/useCall.ts`

## ข้อ 3 — ลบ `r.requested_by !== user` ออกแล้วปลอดภัยน้อยลงไหม

**ไม่** — เงื่อนไขนี้แค่ซ่อนปุ่มที่กดแล้วจะ error อยู่ดี server ป้องกันสองชั้น:
1. Workflow transition "Approve" ตั้ง `allow_self_approval: 0` (`fixtures/workflow.json`) → `has_approval_access()` ปฏิเสธเมื่อ user = owner
2. `MaintenanceRequest.validate_review_decision()` ห้าม `session.user == requested_by` (ยกเว้น Administrator)
ผลกระทบมีแค่ UX: ผู้ใช้เห็นปุ่มแล้วกดได้ error
**จุดที่ควรได้ยินจากผู้เรียน:** "UI ไม่ใช่ security boundary"

## ข้อ 4 — `window.csrf_token` มาจากไหน

`factory_training/www/maintenance.py:get_context()` ใส่ `frappe.sessions.get_csrf_token()` ลงใน `context.boot`
→ `maintenance.html` (ที่ build แล้ว) มี Jinja loop ที่ plugin `jinjaBootData` แทรกไว้: `window["csrf_token"] = ...`
→ frappe-ui (`setHeaders` ใน `useFrappeFetch.ts` และ `frappeRequest`) ส่งเป็น header `X-Frappe-CSRF-Token`
Dev server (`vite`) เสิร์ฟ `index.html` ดิบ ไม่ผ่าน Frappe/Jinja จึงไม่มีค่านี้ → ใช้ `allowed_referrers` บน dev site
(`frappe/auth.py:HTTPRequest.validate_csrf_token` ยอมรับ request ที่ Origin/Referer อยู่ใน allowed_referrers)
คะแนนเต็มเมื่อพูดถึง `frappe.local.flags.commit = True` (GET ถูก rollback ถ้าไม่สั่ง commit — token ใน session ต้องถูกบันทึก)

## ข้อ 5 — ทำไมช่างเห็น 2 งาน แต่ Manager เห็น 6

**ไม่มีโค้ด Vue ส่วนไหนกรอง** — `WorkOrderList.vue` ส่ง request เดียวกันทุก role
การกรองเกิดที่ server: `hooks.py` → `permission_query_conditions["Maintenance Work Order"]` →
`permissions.work_order_query_conditions()` คืน `` `tabMaintenance Work Order`.`assigned_technician` = 'ft.tech1@example.com' ``
สำหรับ "restricted technician" (มี role Technician แต่ไม่มี Manager/Auditor/System Manager)
และเปิดเอกสารรายตัวถูกตรวจด้วย `has_work_order_permission()` (ใช้ค่าจาก DB — ดูเรื่อง bug ใน Lesson 06)
**คำตอบอ่อน:** "Vue filter ตาม user" — แสดงว่าไม่ได้อ่านโค้ด

## ข้อ 6 — ทำไมไม่ส่ง `unit_cost`

ราคาต่อหน่วยต้องมาจาก Spare Part master ณ เวลาบันทึก (snapshot) — `maintenance_cost_service.set_unit_costs_from_master()`
ทับค่าที่ client ส่งมาสำหรับแถวใหม่ทุกแถว ถ้า client กำหนดราคาได้ ผู้ใช้อาจส่ง `unit_cost: 0` เพื่อซ่อนต้นทุน
Vue แสดงแค่ "ประมาณการ" จาก `standard_cost` เพื่อ UX เท่านั้น (test: `test_unit_cost_sent_by_the_client_is_ignored`)

## ข้อ 7 — `resetOnFilterChange()` แก้อะไร

`useList` ทำ pagination แบบ load-more: `next()` เพิ่ม `start` และ `handleAfterFetch` จะ **ต่อท้าย** ผลลัพธ์เมื่อ `start > 0`
(`frappe-ui/src/data-fetching/useList/useList.ts`) ถ้าผู้ใช้โหลดหน้า 2 แล้วเปลี่ยน filter, URL ใหม่ยังมี `start=20`
→ ได้หน้า 2 ของผลลัพธ์ใหม่มาต่อท้ายแถวเก่า helper เรียก `previous()` จน `start` = 0 เมื่อ filter เปลี่ยน
(`start` เป็น readonly จึงตั้งค่าตรงไม่ได้) — request แรกที่ยังเป็น `start=20` ถูก abort โดย useFetch

## ข้อ 8 — ตรวจ API หลังอัปเกรด

1. ดู `node_modules/frappe-ui/package.json` (version) และ `package-lock.json`
2. อ่าน `node_modules/frappe-ui/src/data-fetching/useDoc/useDoc.ts` → `UseDocOptions.name: MaybeRefOrGetter<string>`
3. รัน `npm run typecheck` — ถ้า type เปลี่ยน vue-tsc จะฟ้อง
4. อ่าน CHANGELOG/ADR ในแพ็กเกจถ้ามี
**ห้าม:** เชื่อบล็อกหรือเอกสารเว็บโดยไม่ตรวจเวอร์ชัน (frappe-ui 0.1.x กับ 1.x ต่างกันมาก เช่น `createResource` vs `useCall`)

## ข้อ 9 — ทำไม `get_technicians()` เป็น custom API

Maintenance Manager ไม่มี read permission บน DocType `User` (และไม่ควรมี — จะเห็นข้อมูลผู้ใช้ทุกคน)
`useList({doctype: 'User'})` จึงได้ PermissionError การกรองตาม role ก็ต้อง join ตาราง `Has Role`
API `factory_training.api.maintenance_work_order.get_technicians()` คืนเฉพาะ `name`, `full_name`
ของผู้ใช้ที่ enabled + มี role Technician และอนุญาตเฉพาะผู้ที่มีสิทธิ์ create Work Order
→ หลัก "least privilege": เปิดข้อมูลเท่าที่ use case ต้องใช้

## Inline drills — สิ่งที่ผู้สอนควรตรวจ

| Drill | ตรวจ |
|---|---|
| 1 StatusBadge size | ใช้ `withDefaults`/optional prop, type `'sm' \| 'md'`, typecheck ผ่าน |
| 2 filter UOM | ใส่ใน `computed filters` (ไม่สร้าง useList ใหม่ทุกครั้ง), ใช้ `resetOnFilterChange` |
| 3 days_ahead | `params` เป็น getter + `refetch: true`, ระบุ generic ตัวที่ 2 ของ `useCall` |
| 4 error state | อธิบายได้ว่าข้อความมาจาก `frappe.desk.query_report.run` ตรวจ report roles |
