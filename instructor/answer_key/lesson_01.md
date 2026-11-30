# เฉลย Lesson 01: Introduction to Frappe Framework

> สำหรับผู้สอนเท่านั้น — ใช้ตอน Checkpoint หรือรีวิวคำตอบของผู้เรียน
> แต่ละข้อมี: คำตอบ, เหตุผล, และสัญญาณของคำตอบที่ "อ่อน" vs "แข็งแรง"

---

### 1. Bench กับ Site ต่างกันอย่างไร? ลูกค้า 3 รายข้อมูลแยกกัน ใช้ 1 bench หลาย site หรือหลาย bench?

**คำตอบ:** Bench คือโฟลเดอร์ทำงาน + เครื่องมือ CLI ที่รวมโค้ด (`apps/`), virtualenv, config และ site ทั้งหมด
Site คือ "ระบบหนึ่งตัว" ที่มี database และ `site_config.json` ของตัวเอง
สำหรับลูกค้า 3 รายที่ใช้แอปเวอร์ชันเดียวกัน: **1 bench, 3 site** — ข้อมูลแยกกันระดับ database
โค้ดใช้ร่วมกัน อัปเดตครั้งเดียวได้ทุก site ถ้าลูกค้าต้องการเวอร์ชันแอปต่างกัน หรือต้องแยกทรัพยากร/ความเสี่ยงเด็ดขาด
จึงใช้หลาย bench

**ทำไม:** Frappe ออกแบบให้ multi-tenant ที่ระดับ site — `bench --site X migrate` ทำทีละ site

- อ่อน: "bench คือเซิร์ฟเวอร์ site คือเว็บ" / ตอบเลือกโดยไม่มีเหตุผล
- แข็งแรง: แยก "โค้ด vs ข้อมูล" ได้ และพูดถึงเงื่อนไขที่ต้องใช้หลาย bench (เวอร์ชันแอปต่างกัน, isolation)

### 2. ทำไม Frappe จึงเรียกว่า "metadata-driven"? ยกตัวอย่าง 3 สิ่งที่ได้จาก DocType

**คำตอบ:** พฤติกรรมส่วนใหญ่ของระบบถูกสร้างจาก "ข้อมูลที่อธิบายข้อมูล" (DocType JSON) แทนการเขียนโค้ดเอง
ตัวอย่าง: ตารางฐานข้อมูล + การ migrate schema, หน้า List/Form/Report Builder, REST API (`/api/resource/...`),
การตรวจ mandatory/unique/non_negative/select ฝั่ง server, permission, version history, search

- อ่อน: บอกได้แค่ "สร้างหน้าจอให้"
- แข็งแรง: ชี้ว่า rule ที่ประกาศใน JSON ถูกบังคับฝั่ง server ทุกช่องทาง (ไม่ใช่แค่ UI) และเชื่อมกับหลัก Framework First

### 3. module `Maintenance Management` กลายเป็นโฟลเดอร์อะไร? กฎนี้เรียกว่าอะไร?

**คำตอบ:** `maintenance_management` — ตัวพิมพ์เล็ก แทนช่องว่างด้วย `_` เรียกว่า "scrub" (`frappe.scrub()`)
กฎเดียวกันใช้กับ DocType → โฟลเดอร์/ไฟล์ (`Maintenance Request` → `maintenance_request/maintenance_request.py`)

- แข็งแรง: รู้ว่ากฎเดียวกันใช้กับชื่อ DocType และชื่อ report ด้วย

### 4. แก้ `jobs/notifications.py` แล้ว web เห็นโค้ดใหม่ แต่ notification ยังทำงานแบบเดิม — สาเหตุ?

**คำตอบ:** notification ถูกรันใน **background worker** ซึ่งเป็น process แยกจาก web server worker ที่ยังไม่ถูก restart
ใช้โค้ดที่ import ไว้ตอนเริ่ม process แก้โดย restart worker (`bench restart` หรือ `docker restart` container worker ใน Frappe Manager)
ระหว่างสร้างหลักสูตรเราเจอกรณีหนักกว่า: worker เปิดก่อน `install-app` → job fail ด้วย `ModuleNotFoundError`

- อ่อน: "cache" (ไม่ระบุว่า process ไหน)
- แข็งแรง: แยก web / worker / scheduler ได้ และบอกวิธี restart ใน environment ของตัวเอง

### 5. ทำไมกฎ "Problem Description ≥ 10 ตัวอักษร" ต้องอยู่ฝั่ง Python?

**คำตอบ:** เพราะ request สร้างได้หลายช่องทาง: Desk form, REST API, Vue frontend, Data Import, script
JavaScript ใน form ทำงานแค่ใน Desk และผู้ใช้ข้ามได้ (เรียก API ตรง) กฎใน controller (`validate_problem_description`)
ทำงานทุกครั้งที่ document ถูกบันทึก ไม่ว่าจากที่ไหน (จะเพิ่มการตรวจใน JS ก็ได้เพื่อ UX แต่ต้องมีฝั่ง server เสมอ)

- แข็งแรง: พูดถึง "ทุกช่องทางวิ่งเข้า Python เดียวกัน" และแยก "UX" กับ "การบังคับกฎ"

### 6. `sites/apps.txt` กับ `bench --site X list-apps` ต่างกันอย่างไร?

**คำตอบ:** `apps.txt` = app ที่ **อยู่ใน bench** (ติดตั้งเป็น Python package แล้ว) `list-apps` = app ที่ **ติดตั้งบน site นั้น**
(บันทึกใน database ของ site) app อาจอยู่ใน bench แต่ยังไม่ได้ `install-app` บน site ใดเลยก็ได้

### 7. ทำไม `ft.tech1` เห็น Work Order น้อยกว่า Administrator ทั้งที่ไม่มีโค้ดหน้าจอพิเศษ?

**คำตอบ (ระดับแนวคิด):** สิทธิ์ถูกตรวจฝั่ง server ใน query ของ list: Role Permission ให้ technician อ่าน Work Order ได้
แล้ว hook `permission_query_conditions` ของแอปเพิ่มเงื่อนไข "assigned_technician = user ปัจจุบัน"
หน้าจอ Desk แค่แสดงผลที่ server คืนมา (รายละเอียดใน Lesson 06)

- อ่อน: "ตั้งค่าใน Desk ให้ซ่อน"
- แข็งแรง: ระบุว่าเกิดฝั่ง server และมีผลกับ REST API ด้วย

### 8. 2 วิธีที่แอป "ขยาย" Framework โดยไม่แก้ไฟล์ของ Frappe

**คำตอบ (จาก `hooks.py`) เลือก 2 ข้อขึ้นไป:** `doc_events` บน DocType `User` ของ core (`events/user.py`),
`scheduler_events` (daily reminders), `permission_query_conditions` / `has_permission`, `fixtures` (Workflow),
`after_install` / `after_migrate`, `website_route_rules` (หน้า `/maintenance`), `before_tests`

- แข็งแรง: อธิบายได้ว่าทำไมการแก้ `apps/frappe` เป็นอันตราย (หายเมื่อ update, กระทบทุก site/app)

---

## หมายเหตุสำหรับผู้สอน
- ข้อ 1, 4, 5 สำคัญที่สุด — ถ้าผู้เรียนตอบผิดข้อเหล่านี้ ให้ทบทวน 2.2–2.4 ของบทเรียนก่อนไป Lesson 02
- ให้ผู้เรียนวาดแผนภาพสถาปัตยกรรมบนกระดาน แล้วถามว่า "ถ้า Redis queue ล่ม อะไรยังทำงาน อะไรหยุด?"
  (คำตอบ: web/Desk ยังใช้ได้ แต่ notification/job ค้าง; `frappe.enqueue` จะ error ถ้าเชื่อม Redis ไม่ได้)
