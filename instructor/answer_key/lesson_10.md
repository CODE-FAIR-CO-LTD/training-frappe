# Answer Key — Lesson 10: Hooks and Background Jobs

> สำหรับผู้สอนเท่านั้น

## คำตอบคำถามทบทวน

**1. ทำไมแก้ `user.py` ของ Frappe core เป็นวิธีที่ผิด?**
(1) `bench update` / `git pull` ของแอป frappe จะทับการแก้ หรือเกิด merge conflict (2) กระทบทุกแอปและทุก site บน bench (3) โค้ดไม่อยู่ใน repo ของเรา — review, test, deploy ร่วมกับแอปไม่ได้ ทีมอื่นไม่รู้ว่ามีการแก้ (4) อัปเกรด Frappe version ยากมาก (5) Frappe Cloud / production ส่วนใหญ่ไม่อนุญาตให้แก้ core วิธีที่ถูก: `doc_events = {"User": {"on_update": ...}}` ใน hooks.py ของเรา

**2. `doc_events` vs controller**
Controller = class ของ DocType เอง ใช้กับ DocType **ที่แอปเราเป็นเจ้าของ** (ผู้อ่านคาดว่าจะเจอ logic ที่นั่น, มี type hints, ลำดับชัดเจน) `doc_events` = ฟังก์ชันภายนอกที่ Frappe เรียกเพิ่มหลัง method ของ controller ใช้กับ DocType ของแอปอื่น (User, File, ToDo, Customer ของ ERPNext) หรือ cross-cutting ทุก DocType (`"*"`) ไม่ควรใช้ doc_events กับ DocType ของเราเอง เพราะ logic จะกระจายสองที่

**3. ปัญหาถ้าไม่มี `enqueue_after_commit=True` ใน `on_submit`**
(ก) **แจ้งสิ่งที่ไม่เกิดขึ้น**: job ถูกส่งเข้า Redis ทันที ถ้าขั้นตอนหลังจากนั้นใน request เดียวกันพัง (เช่น อีก hook throw) transaction rollback แต่ job ยังอยู่ → ผู้ขอได้ข้อความ "Approved" ทั้งที่ไม่ได้อนุมัติ (ข) **Race condition**: worker หยิบ job ไปทำก่อน web request commit → อ่าน DB แล้วเจอสถานะเก่า/ไม่เจอเอกสาร (เอกสารใหม่) → ข้อความผิดหรือ job error

**4. ทำไม scheduler enqueue อีก job + job_id/deduplicate**
Scheduler process รัน scheduled events ของทุกแอปต่อกัน ถ้าฟังก์ชันของเราช้า (มีเครื่องจักรหลายร้อยเครื่อง × ผู้จัดการหลายคน) จะดีเลย์งานของแอปอื่น และถูกจำกัดเวลาของ scheduler ฟังก์ชัน entry จึงแค่ "ตัดสินใจว่ามีงานไหม" แล้วส่งงานจริงไป queue `long` (timeout 1500 วินาที) `job_id` ที่ผูกกับวัน + `deduplicate=True` ทำให้ถ้า job ของวันนั้นยังอยู่ในคิว/กำลังทำ จะไม่ถูกส่งซ้ำ (เช่น scheduler ถูก trigger ซ้ำด้วยมือ)

**5. Queue ต่างกันอย่างไร**
`short` และ `default` timeout 300 วินาที, `long` timeout 1500 วินาที (`get_queues_timeout()` ใน `frappe/utils/background_jobs.py`, ปรับได้ใน `common_site_config.json` → `workers`) แยก queue เพื่อไม่ให้งานยาวบังงานสั้น worker ฟังแต่ละ queue แยกได้ แจ้งเตือน 1 ข้อความ → `short`

**6. `ModuleNotFoundError` หลัง install-app**
Worker เป็น process ที่เริ่มก่อนแอปถูกติดตั้ง (`uv pip install -e` เพิ่ม path ใหม่ แต่ process เดิมไม่อ่านใหม่) → import โมดูลของแอปไม่ได้ แก้: restart workers (`bench restart`; ใน Frappe Manager: `docker restart fm__<bench>__short-worker fm__<bench>__long-worker fm__<bench>__schedule`) แล้ว requeue job ที่ fail (RQ Job list / RQ FailedJobRegistry) — เคสนี้เกิดจริงระหว่างสร้างแอปนี้

**7. savepoint ต่อเครื่องจักร**
ข้อดี: เครื่องที่พังไม่ทำให้เครื่องอื่นไม่ได้แจ้งเตือน, งานที่สำเร็จแล้วถูก commit ตอนจบ job, มี Error Log บอกเครื่องที่พังพร้อม reference ข้อเสีย/ข้อควรระวัง: job "สำเร็จ" แม้มีบางรายการพัง → ต้องดู Error Log/ค่าที่ return (`{"notified": n, "failed": m}`), ต้องแน่ใจว่ารายการอิสระต่อกัน (ถ้ารายการต้องสำเร็จพร้อมกัน ควรปล่อยให้ exception หลุดเพื่อ rollback ทั้ง job)

**8. ทำไม after-commit job ไม่ถูกเรียกใน test**
`enqueue_after_commit=True` แค่เพิ่ม callback ใน `frappe.db.after_commit` — IntegrationTestCase ไม่ commit ระหว่าง test และ rollback ตอนจบ class (rollback ล้าง after_commit callbacks) วิธีทดสอบ: เรียก job function ตรง ๆ (`create_maintenance_reminders([...])`), mock `frappe.enqueue` แล้วตรวจ `call_args`, หรือ (integration เต็ม) ทดสอบด้วยมือบน dev site

**9. `after_migrate` ต้องมีคุณสมบัติ?**
**Idempotent** — รันซ้ำกี่ครั้งก็ได้ผลเท่าเดิม เพราะรันทุก `bench migrate` (ทุก deploy) ตัวอย่าง `ensure_roles()` ตรวจ `frappe.db.exists` ก่อนสร้าง ห้ามสร้างข้อมูลซ้ำหรือเขียนทับค่าที่ผู้ใช้ตั้งไว้

**10. Notification Log มี แต่ไม่มีอีเมล + Error Log "Failed to send notification email"**
Notification Log (กระดิ่งใน Desk) สร้างสำเร็จ — การแจ้งเตือนในระบบทำงานถูกต้อง แต่การส่งอีเมลสำเนาล้มเหลวเพราะไม่มี outgoing Email Account บน site เป็นปัญหาการตั้งค่า ไม่ใช่บั๊กของแอป แก้โดยตั้ง Email Account (บน Frappe Manager ใช้ Mailpit) หรือปิดอีเมลใน Notification Settings ของผู้ใช้

## เฉลยแบบฝึกสั้น

**ข้อ 1 — cron**
- (ก) วันทำการ 07:30: `"30 7 * * 1-5"`
- (ข) วันที่ 1 ของเดือน 06:00: `"0 6 1 * *"`
- (ค) ทุก 15 นาที: `"*/15 * * * *"`
ใน hooks: `scheduler_events = {"cron": {"30 7 * * 1-5": ["myapp.jobs.fn"]}}` หมายเหตุ: เวลาเป็นตาม system timezone ของ site

**ข้อ 2 — โค้ดที่มีปัญหา**
ปัญหา: (1) ส่ง Document object (`doc=self`) — serialize ใหญ่, ข้อมูลเป็น snapshot เก่า, อาจ pickle ไม่ได้ (2) ไม่มี `enqueue_after_commit=True` (3) ไม่ระบุ queue (4) ไม่บอกว่า "ใครทำ" — job รันในนาม user เดิม แต่ข้อมูลที่ต้องการบันทึกควรส่งชัดเจน (5) ไม่มี job_id ถ้าต้องกันซ้ำ
เวอร์ชันที่ถูก:
```python
def on_submit(self):
    frappe.enqueue(
        "myapp.jobs.send_report",
        queue="short",
        enqueue_after_commit=True,
        docname=self.name,
        submitted_by=frappe.session.user,
    )
```
และใน job: `doc = frappe.get_doc("<DocType>", docname)`

**ข้อ 3 — wildcard:** `"*"` ทำงานกับ **ทุก** การบันทึกของ **ทุก** DocType ในระบบ (รวม Version, Comment, Error Log, Notification Log ...) ต้อง: ออกจากฟังก์ชันให้เร็วที่สุด (ตรวจ `doc.doctype` ก่อน), ห้าม query หนัก, ระวัง recursion (ถ้า handler สร้างเอกสารอีกชนิด handler จะถูกเรียกซ้ำ), ระวังผลกับ performance ของ data import/patch

## Step checkpoints
- Step 2: ถ้าไม่เห็น notification ให้ดู `/app/rq-job?status=failed` ส่วนใหญ่เป็นเรื่อง worker ไม่เห็นโค้ด (ข้อ 6) หรือ `ft.tech2` ไม่มีงาน Open/In Progress (ใช้ sample data ใหม่)
- Step 3: ถ้าจำนวน notification เพิ่มทุกครั้ง แปลว่า subject เปลี่ยน (เช่น `next_maintenance_date` เปลี่ยน) — dedupe ผูกกับ subject โดยตั้งใจ
- Step 4: ต้องมี worker ทำงาน (`bench start` หรือ FM worker containers) ไม่อย่างนั้นทั้งสองกรณีไม่เห็น Error Log
