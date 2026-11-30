# Answer Key — Lesson 07: Business Logic and Service Layer

> สำหรับผู้สอนเท่านั้น อย่าแจกให้ผู้เรียนก่อนส่งคำตอบ

## คำตอบคำถามทบทวน

**1. ย้ายกฎ "ปฏิเสธต้องมีเหตุผล" ไปไว้ใน service จะเกิดช่องโหว่อะไร?**
กฎจะทำงานเฉพาะเมื่อเรียกผ่าน `reject_maintenance_request()` เท่านั้น ช่องทางที่ข้ามได้: (ก) ปุ่ม **Actions → Reject** ใน Desk ซึ่งเรียก `apply_workflow` ตรง ไม่ผ่าน service ของเรา (ข) REST `POST /api/method/frappe.model.workflow.apply_workflow` (ค) `doc.submit()` จาก console/script/patch (ง) โค้ดทีมอื่นในอนาคตที่เรียก workflow เอง จุดเดียวที่ทุกช่องทางผ่านคือ controller (`before_submit`) จึงต้องอยู่ที่นั่น
*ให้คะแนนเต็มถ้า:* ระบุอย่างน้อยหนึ่งช่องทางที่ไม่ผ่าน service และสรุปหลัก "กฎที่ต้องจริงเสมอ → controller"

**2. HTTP request ล้มเหลวไม่ทิ้งข้อมูลครึ่งเดียวเพราะอะไร แล้วทำไมยังต้อง `@atomic`?**
Frappe ห่อทุก request ด้วย transaction: exception หลุดออกจาก handler → `frappe.db.rollback()` ทั้งหมด แต่ service ถูกเรียกจากที่อื่นด้วย — ลูปที่ `try/except` แล้วทำต่อ, background job ที่จับ error, test ที่ `assertRaises` แล้ว query ต่อ — ในกรณีเหล่านั้นการเขียนครั้งแรกค้างอยู่ใน transaction และถูก commit ไปพร้อมงานอื่น `@atomic` ใช้ savepoint ย้อนเฉพาะงานของฟังก์ชันนั้นแล้ว raise ต่อ ทำให้ service "ทั้งหมดหรือไม่มีเลย" ในทุก context (พิสูจน์ด้วย `test_failed_completion_does_not_keep_partial_changes`, `test_failed_assignment_also_undoes_the_work_order_insert`)

**3. ทำไม `create_sample_data()` commit ได้แต่ `create_work_order()` ห้าม?**
`create_sample_data()` คือ **entry point** ที่ถูกเรียกจาก `bench execute` — ไม่มี request/job ห่ออยู่ ไม่มีใคร commit ให้ มันจึงเป็นเจ้าของ transaction ส่วน `create_work_order()` เป็นชิ้นส่วนที่ถูกเรียก "ภายใน" transaction ของคนอื่น (HTTP request, job, sample data เอง, test) การ commit กลางทางจะทำลาย atomicity ของผู้เรียก และทำให้ test rollback ไม่ได้ หลัก: **ผู้ที่เริ่ม transaction เป็นผู้ commit**

**4. Idempotent คืออะไร + ตัวอย่างในโรงงาน**
การเรียก action ซ้ำกี่ครั้งให้ผลลัพธ์เหมือนเรียกครั้งเดียว ไม่ทำงานซ้ำ ไม่ error ที่ไม่จำเป็น ตัวอย่าง: ผู้จัดการกด "Approve" สองครั้งเพราะ Wi-Fi ในโรงงานช้า, แท็บเล็ตของช่างส่งคำขอ "Complete" ซ้ำเมื่อสัญญาณกลับมา, ผู้ดูแลรัน Postman collection ซ้ำ, frontend retry อัตโนมัติ

**5. สลับให้ทางลัด idempotent อยู่ก่อนตรวจสิทธิ์จะเกิดอะไร?**
ผู้ใช้ที่ไม่มีสิทธิ์ (เช่น Maintenance User) เรียก `approve_request` กับคำขอที่ Approved แล้ว จะได้ response "สำเร็จ" พร้อมข้อมูลเอกสาร (status, reviewed_by) — เป็นทั้งการรั่วข้อมูลและพฤติกรรมที่สับสน (API บอกว่าผู้ใช้ทำ action ที่ไม่มีสิทธิ์ทำได้) test `test_operator_cannot_approve_even_an_already_approved_request` ป้องกันไว้

**6. `for_update=True` lock อะไร ปล่อยเมื่อไร?**
`SELECT ... FOR UPDATE` lock **แถว** ของ Maintenance Request นั้น (row lock ของ InnoDB) transaction อื่นที่ขอ lock แถวเดียวกันต้องรอ ปล่อยเมื่อ transaction ที่ถือ lock **commit หรือ rollback ทั้งหมด** การ rollback ไปที่ savepoint **ไม่** ปล่อย lock (lock ยังอยู่จนจบ transaction)

**7. ทำไมเขียนทับ `unit_cost` เฉพาะแถวใหม่/เปลี่ยนอะไหล่?**
(ก) Snapshot: ราคาที่บันทึกในใบสั่งงานคือราคา ณ เวลาที่ใช้ ถ้าราคาใน master เปลี่ยนภายหลัง ต้นทุนย้อนหลังต้องไม่เปลี่ยน (เหมือนใบเสร็จ) (ข) ถ้าเขียนทับทุกครั้งที่ save การแก้ field อื่นเล็กน้อย (เช่น findings) จะเปลี่ยนต้นทุนโดยไม่ตั้งใจ (ค) แถวใหม่ต้องถูกเขียนทับเสมอเพื่อไม่ให้ client กำหนดราคาเอง (test: `test_recorded_unit_cost_does_not_change_when_the_master_price_changes`, `test_unit_cost_sent_by_the_client_is_ignored`)

**8. 50 แถวใช้กี่ query?**
`set_unit_costs_from_master()` ใช้ **1 query** (`frappe.get_all` ด้วย `["in", part_names]`) ถ้าใช้ `get_value` ในลูปจะเป็น **50 query** (N+1: บวก query หลักอีก 1 ถ้านับรวม) ความต่างจะเห็นชัดเมื่อเครือข่ายระหว่าง app กับ DB มี latency

**9. `apply_workflow()` ทำอะไรกับค่าที่ยังไม่ save?**
มันเรียก `frappe.get_doc(...)` + `doc.load_from_db()` → โหลดค่าจาก DB ทับ → ค่าใน memory ที่ยังไม่ save **หาย** ระบบแก้ด้วย `_save_field_if_given()` (save ก่อน แล้วค่อย apply_workflow) และใน `complete_maintenance()` ก็ `work_order.save()` ก่อนเรียก workflow ข้อสังเกตเพิ่ม: ต้องส่ง Document/dict ไม่ใช่ชื่อ string

**10. ทำไมต้องเปลี่ยนข้อมูลผ่าน ORM?**
SQL `UPDATE` ตรง ๆ (หรือ `frappe.db.set_value`) ข้าม: `validate()` และ hooks ทั้งหมด (กฎธุรกิจ, การคำนวณต้นทุน), การตรวจสิทธิ์และ permlevel, link validation, Workflow validation, Version history/audit trail (`track_changes`), การอัปเดต `modified`/`modified_by` (ถ้าไม่ระวัง), realtime notify/cache clear, `doc_events` ของแอปอื่น, global search index (ตอบได้ 3 ข้อขึ้นไป = เต็ม)

## เฉลยแบบฝึกสั้น

**ข้อ 1 — จัดหมวดกฎ**

| กฎ | ที่ถูก | เหตุผล |
|---|---|---|
| (ก) `part_code` ห้ามซ้ำ | DocType JSON (`unique: 1` + `autoname: field:part_code`) | framework บังคับให้ทุกช่องทาง |
| (ข) ห้ามปิดเครื่องที่ยังมีงานค้าง | Controller (`Machine.validate_status_change`) | ต้องจริงเสมอ |
| (ค) `parts` ต้องเป็น JSON array | API (`_parse_parts`) | เป็นเรื่องรูปแบบ input ของ HTTP เท่านั้น |
| (ง) อนุมัติแล้วสร้าง Work Order ทันที | Service | เป็น use case หลายขั้น (ไม่ใช่กฎที่ต้องจริงเสมอ — บางทีผู้จัดการอยากอนุมัติก่อนแล้ววางแผนทีหลัง) |
| (จ) ราคาอะไหล่มาจาก master | Controller → เรียก cost service | ต้องจริงเสมอ (กัน client ส่งราคาเอง) |
| (ฉ) ผู้ใช้ทั่วไปเห็นเฉพาะคำขอของตัวเอง | Role Permission "If Owner" (config) | framework-native, บังคับทุกช่องทาง |
| (ช) Labor Rate เริ่มต้นจาก Settings | Controller `before_insert` + Single DocType | ค่าเริ่มต้นของเอกสารใหม่ทุกใบ |
| (ซ) ส่ง notification หลังอนุมัติ | Controller `on_submit` + `enqueue_after_commit` | ต้องเกิดไม่ว่าอนุมัติจากช่องทางไหน; ทำงานหนักใน background |

ยอมรับ (ง) ถ้าตอบ controller พร้อมเหตุผลว่า "ธุรกิจต้องการทุกครั้ง" — แต่ต้องอธิบายผลข้างเคียง (สร้างจาก Desk ด้วย, ต้องรู้ช่าง)

**ข้อ 2 — หา commit:** ผลที่คาดหวังจาก `grep` มีเฉพาะ `factory_training/setup/sample_data.py` (CLI entry points) ถ้าผู้เรียนเจอที่อื่นในโค้ดของตัวเอง ให้ถือเป็นข้อผิดพลาดที่ต้องแก้

**ข้อ 3 — log:** `frappe.logger("factory_training")` เขียนลงไฟล์ `factory_training.log` ในโฟลเดอร์ `logs/` ของ bench (และ log ของ site) ผู้เรียนควรหาบรรทัด `Maintenance Request MR-... approved by ft.manager@example.com` เจอ

## จุดที่ต้องสังเกตระหว่างทำ Step

- Step 3: ถ้าผู้เรียนได้ `findings` ไม่ใช่ `None` แปลว่าทดลองบนฟังก์ชันที่ไม่มี `@atomic` หรือเรียกผิดใบ (ใบที่ status ไม่ใช่ In Progress จะได้ `InvalidStatusTransitionError` ก่อนเขียนอะไร)
- Step 4: ถ้าหน้าต่าง B ไม่รอ แปลว่าคำขอที่เลือกมี Work Order อยู่แล้ว (service คืนใบเดิมโดยไม่ lock นาน) หรือหน้าต่าง A ไม่ได้ใช้ `for_update=True` ให้เลือกคำขอ Approved ที่ยังไม่มีใบสั่งงาน (sample data: สร้างคำขอใหม่แล้ว approve ก่อน)
- ผู้เรียนบางคนลืม `frappe.db.rollback()` แล้วปิด console — console ไม่ commit อัตโนมัติ ข้อมูลจึงไม่ถูกบันทึก แต่ควรสร้างนิสัย rollback ให้ชัดเจน

## เกณฑ์ตรวจ EX09 / EX10 / EX14 / EX16 (สรุป)
ดูรายละเอียดใน `instructor/solutions/exNN/SOLUTION.md` จุดที่ใช้ตัดสินในบทนี้: กฎอยู่ใน controller เมื่อต้องจริงเสมอ, service ใช้ `@atomic`, ตรวจสิทธิ์ก่อนทางลัด idempotent, ไม่มี commit, มี test ในนามผู้ใช้จริง
