# เฉลย Lesson 02: Creating Your First DocType

> สำหรับผู้สอนเท่านั้น

---

### 1. ทำไม `machine_code` เป็น `name` ได้ แต่ Maintenance Request ไม่ควรใช้ field ที่ผู้ใช้พิมพ์?

**คำตอบ:** `machine_code` เป็นรหัสธุรกิจที่ **ไม่ซ้ำ คงที่ และมีความหมาย** (ป้ายติดเครื่อง) จึงเหมาะเป็น primary key
และทำให้ Link field อ่านง่าย (`CNC-001`) ส่วน Maintenance Request เป็น "เหตุการณ์" ที่ไม่มีรหัสธรรมชาติ
ถ้าให้ผู้ใช้พิมพ์ชื่อเองจะซ้ำ/สะกดต่าง/ต้องคิดชื่อ จึงใช้ naming series (`MR-.YYYY.-`) ให้ระบบออกเลขเรียงต่อกัน

- อ่อน: "เพราะตั้งค่าไว้แบบนั้น"
- แข็งแรง: แยก master data กับ transaction และพูดถึงผลต่อ Link field / การเปลี่ยนชื่อ (rename ทำได้แต่แพง)

### 2. Link field เก็บอะไร? เปลี่ยน `machine_name` แล้ว `Maintenance Request.machine` / `.machine_name` เปลี่ยนไหม?

**คำตอบ:** Link เก็บ **`name`** ของเอกสารปลายทาง (`"CNC-001"`) เปลี่ยน `machine_name` ไม่กระทบค่า `machine`
ส่วน `Maintenance Request.machine_name` เป็น `fetch_from` = **สำเนา** ที่คัดลอกตอนเลือก/บันทึกเอกสาร
เอกสารเก่าจะยังเก็บชื่อเดิม (ไม่อัปเดตย้อนหลังอัตโนมัติ) ซึ่งมักเป็นสิ่งที่ต้องการ (เอกสารสะท้อนข้อมูล ณ เวลานั้น)

- แข็งแรง: เข้าใจคำว่า denormalize และข้อแลกเปลี่ยน (อ่านเร็ว/ประวัติถูก vs ข้อมูลไม่ sync)

### 3. ทำไม `standard_cost` ไม่ต้องเขียน Python ตรวจค่าติดลบ? เขียนซ้ำเสียอะไร?

**คำตอบ:** `non_negative: 1` ทำให้ Frappe ตรวจใน `_validate_non_negative()` ทุกช่องทาง → `frappe.NonNegativeError`
เขียนซ้ำใน controller = มีกฎสองที่ (ต้องแก้สองที่เมื่อกฎเปลี่ยน), ข้อความ error ไม่สม่ำเสมอ, โค้ดยาวขึ้นโดยไม่ได้อะไร —
ขัดหลัก Framework First

### 4. Machine.status เป็น Select แต่ location เป็น Link — หลักการตัดสิน?

**คำตอบ:** Select เมื่อค่ามีจำนวนจำกัด เปลี่ยนน้อย และ **โค้ดต้องรู้จักทุกค่า** (มีกฎผูกกับ "Retired", "Under Maintenance")
Link เมื่อผู้ใช้ต้องเพิ่มค่าเองได้, ต้องเก็บข้อมูลเพิ่มของค่านั้น, หรือต้องใช้จำกัดสิทธิ์ (User Permission บน Factory Location)

- แข็งแรง: พูดถึง User Permission เป็นเหตุผลข้อหนึ่ง

### 5. ทำไม `amount` / `total_parts_cost` คำนวณในเอกสารแม่?

**คำตอบ:** แถวลูกไม่ถูกบันทึกเดี่ยว — ถูกบันทึกพร้อมแม่เสมอ และแม่ต้องรวมยอด `total_parts_cost` อยู่แล้ว
การคำนวณทั้งหมดในที่เดียว (`calculate_maintenance_cost()` ที่ controller แม่เรียก) ทำให้มีแหล่งความจริงเดียว
และคำนวณใหม่ได้ครบเมื่อมีการเพิ่ม/ลบแถว (ถ้าคำนวณที่แถว การลบแถวจะไม่มีโค้ดของแถวนั้นทำงาน)

### 6. แก้ `machine.json` ด้วยมือแล้ว `bench migrate` ไม่สร้าง column — สาเหตุ?

**คำตอบ:** migrate import JSON ใหม่ **เฉพาะเมื่อค่า `modified` ในไฟล์ใหม่กว่าใน database** ถ้าแก้มือโดยไม่ bump `modified`
Frappe ถือว่าไม่มีการเปลี่ยนแปลง แก้โดย bump `modified` หรือแก้ผ่าน Desk ใน developer mode
(เราเจอกรณีนี้จริงกับ report JSON ระหว่างสร้างหลักสูตร)
สาเหตุรองที่ยอมรับได้: JSON ผิด syntax, แก้ไฟล์ใน repo แต่ไม่ได้ sync เข้า bench

### 7. `Maintenance Settings` เก็บข้อมูลที่ไหน เหมาะกับอะไร?

**คำตอบ:** ตาราง `tabSingles` (แถวละ field: `doctype`, `field`, `value`) เหมาะกับค่าตั้งระบบที่มีชุดเดียวทั้ง site
เช่น ค่าแรงมาตรฐาน, จำนวนวันเตือน — แทนการ hard-code ในโค้ด อ่านด้วย `frappe.db.get_single_value()`

### 8. ทำไมไม่มี FOREIGN KEY? Frappe กัน "ลิงก์เสีย" อย่างไร?

**คำตอบ:** Frappe ตรวจ Link ในระดับแอป: ตอน save ตรวจว่าเอกสารปลายทางมีอยู่ (`LinkValidationError`)
และตอนลบตรวจว่าไม่มีเอกสารอื่น link อยู่ (`frappe.LinkExistsError`) การไม่ใช้ FK ทำให้ทำงานกับ Dynamic Link,
child table, การ rename และหลายฐานข้อมูล (MariaDB/Postgres) ได้ยืดหยุ่น (ข้อเสีย: ถ้าเขียน SQL ตรง ๆ ลบข้อมูล จะไม่มีอะไรกัน)

- แข็งแรง: รู้ว่าการลบผ่าน ORM ปลอดภัย แต่ `frappe.db.delete`/SQL ตรงข้ามการตรวจนี้

### 9. `read_only: 1` กัน REST API ได้หรือไม่? แอปแก้ปัญหาอย่างไร?

**คำตอบ:** **ไม่ได้** — read_only มีผลแค่ใน UI client ส่งค่าผ่าน API ได้
ใน `maintenance_request.py` server เขียนทับค่าเองเสมอ: `before_insert` ตั้ง `status = Draft` และเรียก `set_requested_by()`
(ผู้ใช้ทั่วไปได้ `requested_by = frappe.session.user` เสมอ), `before_submit` ตั้ง `reviewed_by`/`reviewed_date`
อีกวิธีคือ `permlevel` (Lesson 06) ซึ่ง Frappe คืนค่าเดิมให้ถ้าผู้ใช้ไม่มีสิทธิ์ระดับนั้น

- อ่อน: "ได้ เพราะ read_only"
- แข็งแรง: ยกตัวอย่าง test `test_requested_by_is_always_the_current_user`

---

## หมายเหตุสำหรับผู้สอน
- ตรวจขั้นที่ 4 (สร้าง Practice Tool): ผู้เรียนควรชี้ได้ว่า "Desk = editor ของ JSON" และเก็บกวาดได้โดยไม่ทิ้งไฟล์ค้าง
- ข้อผิดพลาดที่เห็นบ่อยใน EX03: ใช้ Data แทน Link ไป Machine, ลืม naming series, คำนวณ `duration_hours` ฝั่ง JS อย่างเดียว
