# Code Review Checklist

> ใช้ตรวจ PR ของตัวเอง **ก่อน** ขอ review และใช้เมื่อ review PR ของเพื่อน
> (ผู้สอนมีคู่มือละเอียดกว่าใน `instructor/CODE_REVIEW_GUIDE.md`)
> ทุกข้อที่ตอบ "ไม่" ต้องมีเหตุผลเขียนไว้ใน PR

## 1. ความถูกต้อง (Correctness)

- [ ] ทำครบตาม requirement และ acceptance criteria ของงาน
- [ ] กรณีผิดพลาด (input ว่าง, ค่าติดลบ, เอกสารไม่มีอยู่, สถานะไม่ถูก) ถูกจัดการด้วย `frappe.throw(..., exc=...)` ที่มีข้อความเข้าใจได้
- [ ] การเปรียบเทียบวันที่/ตัวเลขใช้ `getdate()`, `get_datetime()`, `flt()` (ค่าจาก API อาจเป็น string)
- [ ] ไม่มีโค้ดที่ตายแล้ว, `print()`, หรือ debug ค้าง

## 2. Security & Permissions

- [ ] ทุก `@frappe.whitelist()` ระบุ `methods=[...]` (GET อ่าน / POST เปลี่ยนข้อมูล) และไม่มี `allow_guest=True` โดยไม่จำเป็น
- [ ] ตรวจสิทธิ์ที่ server (`doc.check_permission`, `frappe.has_permission(..., throw=True)`) — ไม่พึ่งการซ่อนปุ่ม
- [ ] `ignore_permissions=True` ใช้เฉพาะงานของระบบที่อธิบายเหตุผลไว้ในคอมเมนต์
- [ ] ไม่เชื่อค่าจาก client สำหรับ field ที่ server ควรกำหนด (ผู้แจ้ง, ผู้อนุมัติ, ราคา, ยอดรวม, status)
- [ ] permission hook ตัดสินจากค่าใน DB ไม่ใช่ค่าที่ client ส่งมา
- [ ] SQL ใช้ Query Builder หรือ parameter (`%s`, `frappe.db.escape`) — ไม่มี f-string ประกอบค่าจากผู้ใช้
- [ ] ไม่มี secret (password, API key) ในโค้ด, test, หรือ commit

## 3. Data integrity & Transactions

- [ ] กฎที่ต้องเป็นจริงเสมออยู่ใน controller (ไม่ใช่แค่ใน API/service/frontend)
- [ ] ไม่มี `frappe.db.commit()` ใน controller/service/API (ยกเว้น CLI entry point ที่อธิบายไว้)
- [ ] action ที่เขียนหลายครั้งเป็น all-or-nothing (`@atomic` / savepoint)
- [ ] action ที่อาจถูกเรียกซ้ำ (double click, retry) เป็น idempotent หรือมีการป้องกันซ้ำ
- [ ] ไม่ใช้ `frappe.db.set_value` แทน `doc.save()` เมื่อ validation ของเอกสารต้องทำงาน
- [ ] status กับ docstatus สอดคล้องกัน (ดู [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md))

## 4. Framework First

- [ ] ใช้ความสามารถของ Frappe ก่อนเขียนเอง: `reqd`, `unique`, `non_negative`, `fetch_from`, naming, permlevel, Workflow, Report
- [ ] ไม่มี custom CRUD API ที่ซ้ำกับ REST API มาตรฐาน
- [ ] ไม่แก้ไฟล์ใน `apps/frappe` — ใช้ hooks (`doc_events`, `override_*`) แทน
- [ ] DocType JSON ที่แก้มี `modified` ใหม่ หรือ export จาก Desk ใน developer mode
- [ ] งานที่ช้า/ส่ง notification อยู่ใน background job (`frappe.enqueue`, `enqueue_after_commit=True` เมื่อขึ้นกับข้อมูลที่ยังไม่ commit)

## 5. Performance

- [ ] ไม่มี query ใน loop (N+1) — ใช้ `filters={"name": ["in", names]}` หรือ JOIN/GROUP BY
- [ ] list/report ใช้ `fields=[...]` เฉพาะที่ต้องใช้ และมี limit/pagination
- [ ] field ที่ใช้ filter บ่อยมี `search_index` (ถ้าจำเป็น)

## 6. Tests

- [ ] มี test ใหม่สำหรับกฎใหม่ทุกข้อ (ทั้งกรณีผ่านและไม่ผ่าน)
- [ ] test รันในฐานะผู้ใช้จริง (`with self.set_user(...)`) สำหรับเรื่องสิทธิ์
- [ ] ไม่พึ่งข้อมูล sample/production — สร้างข้อมูลเองด้วย helper ใน `tests/utils.py`
- [ ] รันแล้วจริง: baseline `bench --site ft-test.localhost run-tests --app factory_training` ผ่าน และใส่ผลใน PR
- [ ] (ถ้ามี) exercise test ของงานนั้นผ่านเมื่อเปิด `enable_exercise_tests`

## 7. Frontend (ถ้ามีการแก้ `frontend/`)

- [ ] `npm run typecheck` และ `npm run build` ผ่าน
- [ ] business action ผ่าน `src/api/maintenance.ts` (`call()`), CRUD ผ่าน `useList/useDoc/useNewDoc`
- [ ] มี loading, error, empty state และแสดง error จาก server
- [ ] validation ฝั่ง client เป็นแค่ UX — กฎเดียวกันมีที่ server

## 8. Readability & Git

- [ ] ชื่อ function/ตัวแปรบอกความหมาย, function สั้นทำงานเดียว
- [ ] คอมเมนต์อธิบาย **ทำไม** ไม่ใช่ **ทำอะไร**
- [ ] `ruff check factory_training` และ `ruff format --check factory_training` ผ่าน
- [ ] branch/commit/PR ตาม [GIT_WORKFLOW.md](GIT_WORKFLOW.md), PR เล็กและเรื่องเดียว
