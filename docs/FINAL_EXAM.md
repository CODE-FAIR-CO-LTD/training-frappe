# Final Practical Examination — Spare Part Requisition

การสอบปฏิบัติครั้งสุดท้ายของ Factory Maintenance Training Lab
ผู้สอบต้อง **ออกแบบและพัฒนา feature ใหม่ด้วยตัวเองทั้งหมด** บนแอป `factory_training` ตั้งแต่ data model, business rules, workflow, permission, API, report จนถึง test
feature นี้ไม่มีในแบบฝึกหัด ไม่มีใน capstone และไม่มีเฉลยให้ดู

> อ่านทั้งเอกสารก่อนเริ่มเขียนโค้ด และวางแผนเวลาให้ดี การออกแบบที่ดีในชั่วโมงแรกจะช่วยประหยัดเวลาได้มาก

---

## 1. เรื่องราวทางธุรกิจ (Business story)

ปัจจุบัน technician บันทึกอะไหล่ที่ใช้ลงใน work order ได้เองโดยตรง ฝ่ายบริหารพบว่าอะไหล่ราคาสูงถูกเบิกโดยไม่มีใครตรวจ
โรงงานจึงต้องการขั้นตอน **ขอเบิกอะไหล่ (Spare Part Requisition)** ดังนี้

1. ระหว่างซ่อม (work order อยู่ในสถานะ **In Progress**) technician พบว่าต้องใช้อะไหล่ จึงสร้าง **ใบขอเบิก** ระบุอะไหล่ จำนวน และเหตุผล
2. technician ส่งใบขอเบิกให้ Maintenance Manager พิจารณา
3. Manager **อนุมัติ** หรือ **ปฏิเสธ** (ถ้าปฏิเสธต้องให้เหตุผล)
4. เมื่ออนุมัติ ระบบต้อง **เพิ่มอะไหล่ในใบขอเบิกเข้าไปในตาราง parts ของ work order อัตโนมัติ** ด้วยราคามาตรฐานจาก Spare Part และต้องเพิ่ม **เพียงครั้งเดียว** เท่านั้น
5. work order ที่ยังมีใบขอเบิกรอพิจารณาอยู่ **ปิดงาน (Complete) ไม่ได้**

---

## 2. Functional requirements

ทุกข้อเป็นข้อบังคับ ยกเว้นข้อที่ระบุว่า *(optional)*

### 2.1 ข้อมูล

| รหัส | Requirement |
|---|---|
| FR-01 | ใบขอเบิกมีเลขที่สร้างอัตโนมัติ รูปแบบ `SPR-<ปี>-<เลขลำดับ 5 หลัก>` |
| FR-02 | ใบขอเบิกอ้างถึง Maintenance Work Order ได้หนึ่งใบ และแสดง machine ของ work order นั้น |
| FR-03 | ผู้ขอ (`requested_by`) และวันที่ขอถูกบันทึกโดย server และ client แก้ไขไม่ได้ |
| FR-04 | ใบขอเบิกมีรายการอะไหล่ได้หลายรายการ แต่ละรายการมี spare part, จำนวน (มากกว่า 0) และหมายเหตุ (ไม่บังคับ) |
| FR-05 | ห้ามใช้อะไหล่ที่ `is_active = 0` และห้ามมีอะไหล่ซ้ำกันในใบเดียว |
| FR-06 | ต้องเก็บเหตุผลการขอเบิก (บังคับ) และเหตุผลการพิจารณา (บังคับเมื่อปฏิเสธ) |
| FR-07 | แสดงมูลค่าประมาณการรวมของใบขอเบิก (จำนวน × ราคามาตรฐาน) โดย server เป็นผู้คำนวณ |

### 2.2 กฎธุรกิจและ workflow

| รหัส | Requirement |
|---|---|
| FR-08 | สถานะการทำงานคือ **Draft → Pending Approval → Approved / Rejected** และต้องออกแบบความสัมพันธ์กับ `docstatus` เอง พร้อมอธิบายเหตุผล |
| FR-09 | สร้างใบขอเบิกได้เฉพาะ work order ที่อยู่ในสถานะ **In Progress** |
| FR-10 | technician สร้างใบขอเบิกได้เฉพาะ work order ที่ **ตัวเองได้รับมอบหมาย** ส่วน Manager สร้างแทนได้ |
| FR-11 | Manager อนุมัติหรือปฏิเสธใบขอเบิก **ที่ตัวเองเป็นผู้ขอไม่ได้** |
| FR-12 | เมื่ออนุมัติ อะไหล่ทุกรายการถูกเพิ่มเข้า work order **ใน transaction เดียวกับการอนุมัติ** ถ้าเพิ่มไม่สำเร็จ การอนุมัติต้องไม่ถูกบันทึก |
| FR-13 | การอนุมัติซ้ำ (กดซ้ำ, request ซ้ำ, network retry) ต้องไม่เพิ่มอะไหล่ซ้ำ |
| FR-14 | work order ที่มีใบขอเบิกสถานะ Pending Approval **Complete ไม่ได้** และต้องแสดงข้อความที่บอกเลขที่ใบขอเบิก |
| FR-15 | กฎทุกข้อต้องทำงานเหมือนกัน ไม่ว่าจะใช้งานผ่าน Desk, REST API หรือ custom API |
| FR-16 *(optional)* | Manager ยกเลิกใบขอเบิกที่อนุมัติแล้วได้เฉพาะเมื่อ work order ยังเป็น In Progress และต้องเอาอะไหล่ที่เพิ่มไว้ออกจาก work order ด้วย |

### 2.3 สิทธิ์ (Permissions)

| Role | สิทธิ์ที่ต้องการ |
|---|---|
| Maintenance Technician | สร้าง อ่าน และแก้ใบขอเบิก **ของ work order ที่ตัวเองรับผิดชอบ** เท่านั้น ส่งพิจารณาได้ อนุมัติไม่ได้ |
| Maintenance Manager | อ่านได้ทั้งหมด สร้างแทนได้ อนุมัติ/ปฏิเสธได้ (ยกเว้นใบของตัวเอง) |
| Maintenance Auditor | อ่านได้ทั้งหมดและดู report ได้ แก้ไขไม่ได้ |
| Maintenance User | ไม่มีสิทธิ์ |

- สิทธิ์ทุกข้อต้อง **บังคับใช้ฝั่ง server** การซ่อนปุ่มใน UI ไม่นับเป็นการตรวจสิทธิ์
- technician ต้องไม่เห็นใบขอเบิกของคนอื่น ทั้งใน list view, REST API และ report

### 2.4 API

| รหัส | Requirement |
|---|---|
| FR-17 | Custom API (POST) สำหรับ **สร้างและส่งพิจารณา**, **อนุมัติ** และ **ปฏิเสธ** ใบขอเบิก |
| FR-18 | API ต้อง idempotent และคืน response รูปแบบคงที่ พร้อมบอกว่ามีการเปลี่ยนแปลงหรือไม่ |
| FR-19 | การอ่านข้อมูลแบบมาตรฐาน (list, detail) ต้องใช้ native REST API ของ Frappe ห้ามเขียน CRUD API ซ้ำ |
| FR-20 | ต้องมีตัวอย่าง `curl` ของทุก custom API พร้อม response จริง ใส่ไว้ในเอกสารออกแบบ |

### 2.5 Background job และ notification

| รหัส | Requirement |
|---|---|
| FR-21 | เมื่อส่งพิจารณา Manager ทุกคนได้รับ in-app notification (ทำงานเป็น background job **หลัง commit**) |
| FR-22 | เมื่อพิจารณาแล้ว technician ผู้ขอได้รับ notification บอกผล |

### 2.6 Report

| รหัส | Requirement |
|---|---|
| FR-23 | Script Report "Spare Part Requisition Summary" แสดงต่อ spare part: จำนวนที่ขอ, จำนวนที่อนุมัติ, จำนวนใบที่ถูกปฏิเสธ และมูลค่าที่อนุมัติ โดยกรองตามช่วงวันที่ได้ |
| FR-24 | Report ต้องเคารพสิทธิ์ (technician ที่เปิด report ได้ ต้องเห็นเฉพาะข้อมูลของตัวเอง หรือจำกัด role ของ report แล้วอธิบายเหตุผล) และต้องไม่มี N+1 query |

### 2.7 Frontend *(optional — ได้คะแนนหมวด Frontend Integration)*

| รหัส | Requirement |
|---|---|
| FR-25 *(optional)* | หน้า Vue "My Requisitions" ใน `/maintenance` สำหรับ technician: list พร้อม filter สถานะ, ฟอร์มสร้างใบขอเบิกจากหน้า work order, loading / error / empty state |

---

## 3. Tests ขั้นต่ำที่ต้องมี

ต้องเขียน automated test ที่รันด้วย `bench --site ft-test.localhost run-tests` และครอบอย่างน้อย

1. Happy path: สร้าง → ส่งพิจารณา → อนุมัติ → อะไหล่อยู่ใน work order พร้อมราคาที่ถูกต้อง และ total ของ work order ถูกคำนวณใหม่
2. Validation: จำนวนเป็น 0 หรือติดลบ, อะไหล่ inactive, อะไหล่ซ้ำ, work order ที่ไม่ใช่ In Progress
3. Permission: technician คนอื่นสร้างหรือแก้ไม่ได้, technician อนุมัติไม่ได้, manager อนุมัติใบของตัวเองไม่ได้, auditor แก้ไม่ได้, technician ไม่เห็นใบของคนอื่นใน list
4. Idempotency: อนุมัติซ้ำแล้วอะไหล่ไม่ถูกเพิ่มซ้ำ
5. Transaction: ถ้าการเพิ่มอะไหล่เข้า work order ล้มเหลว การอนุมัติต้องไม่ถูกบันทึก
6. Integration: work order ที่มีใบรอพิจารณา Complete ไม่ได้
7. Background job: notification ถูก enqueue หลัง commit พร้อม argument ที่ถูกต้อง
8. Report: ตัวเลขถูกต้อง และเคารพสิทธิ์

**Baseline suite เดิมทั้งหมดต้องยังผ่าน** (`bench --site ft-test.localhost run-tests --app factory_training`)

---

## 4. ข้อกำหนดการสอบ

### 4.1 เวลา

- **2 วันทำการ** (ประมาณ 16 ชั่วโมง) นับจากเวลาที่ได้รับโจทย์
- แนะนำให้ใช้ช่วงแรกประมาณ 2 ชั่วโมงออกแบบ และเขียนเอกสารออกแบบก่อนเขียนโค้ด

### 4.2 วิธีทำงาน

1. แตก branch จาก `main` ล่าสุด ชื่อ `feature/spare-part-requisition`
2. commit เป็นระยะ ข้อความบอกว่าทำอะไรและทำไม ตาม [GIT_WORKFLOW.md](GIT_WORKFLOW.md)
3. เปิด Pull Request ไปยัง `main` โดยใช้ PR template และตรวจตัวเองด้วย [CODE_REVIEW_CHECKLIST.md](CODE_REVIEW_CHECKLIST.md) ก่อนขอ review
4. ห้าม merge เอง ผู้ประเมินจะ review แล้วแจ้งผล

### 4.3 สิ่งที่อนุญาต

- เอกสารทั้งหมดใน `docs/` ของโปรเจกต์นี้
- source code ของแอป `factory_training` (baseline) และงานแบบฝึกหัดของตัวเอง
- เอกสารทางการของ Frappe และ source code ของ Frappe Framework ใน `apps/frappe`
- ถามผู้ประเมินเพื่อ **ทำความเข้าใจ requirement** ได้ (ผู้ประเมินจะไม่ตอบคำถามว่า "ควรออกแบบอย่างไร")

### 4.4 สิ่งที่ไม่อนุญาต

- เปิดดูหรือคัดลอกไฟล์ใน `instructor/` (รวมถึงเฉลยแบบฝึกหัด)
- คัดลอกโค้ดของผู้เรียนคนอื่น หรือทำงานร่วมกัน
- ใช้ AI coding assistant สร้างโค้ดให้ (ถ้าผู้สอนของรุ่นอนุญาตเป็นอย่างอื่น จะแจ้งเป็นลายลักษณ์อักษรก่อนเริ่มสอบ)
- แก้ไฟล์ใน Frappe Framework (`apps/frappe`)

การละเมิดข้อ 4.4 ถือว่าสอบไม่ผ่าน และต้องสอบใหม่ด้วยโจทย์อื่น

---

## 5. สิ่งที่ต้องส่ง (Deliverables)

| # | สิ่งที่ส่ง | รายละเอียด |
|---|---|---|
| 1 | Pull Request | ลิงก์ PR ที่ CI/test ผ่าน พร้อม description ครบตาม template |
| 2 | โค้ด | DocType JSON, controller, service, API, workflow fixture, permission (role permissions + hooks), background job, report, tests |
| 3 | เอกสารออกแบบ | `docs/exam/SPARE_PART_REQUISITION.md` (ภาษาไทย) มี data model (ER diagram), ตาราง status ↔ docstatus พร้อมเหตุผล, workflow diagram, permission matrix, รายการ API พร้อมตัวอย่าง `curl` และ response จริง, การตัดสินใจสำคัญและ trade-off |
| 4 | ผล test | ผลของ `run-tests` ทั้ง baseline และ test ใหม่ (copy ลงใน PR description) |
| 5 | Demo | สาธิต 15 นาที: เดิน flow จริงในนามผู้ใช้ 3 role และตอบคำถาม 15 นาที |

ผู้ประเมินจะติดตั้ง branch ของคุณบน **site ที่สะอาด** แล้วรัน `bench migrate` ถ้าติดตั้งไม่ได้ จะถือว่าส่งงานไม่ครบ

---

## 6. การให้คะแนน

ใช้เกณฑ์ 100 คะแนนเดียวกับหลักสูตร (Final Exam มีน้ำหนัก 40% ของคะแนนรวม)

| หมวด | คะแนน | สิ่งที่ผู้ประเมินดูใน Final Exam |
|---|---|---|
| Frappe Fundamentals | 10 | ติดตั้งบน site สะอาดได้, ใช้ migrate/fixtures ถูก |
| DocType and Data Modeling | 15 | ความเหมาะสมของ DocType, field type, child table, naming, status กับ docstatus |
| Python Controller | 15 | กฎอยู่ใน hook ที่ถูกต้องและครอบทุกช่องทาง |
| API Implementation | 15 | API บาง, HTTP method ถูก, idempotent, response คงที่ |
| Permission and Security | 15 | สิทธิ์ทุกข้อบังคับฝั่ง server และตรวจจากข้อมูลที่บันทึกจริง |
| Frontend Integration | 10 | (ถ้าทำ FR-25) |
| Testing | 10 | test ครอบตามหัวข้อ 3 และ baseline ยังผ่าน |
| Code Quality and Git Workflow | 10 | อ่านง่าย, ruff ผ่าน, commit และ PR ดี |

**ข้อควรรู้:**

- ช่องโหว่ด้านความปลอดภัยร้ายแรง (เช่น ตรวจสิทธิ์เฉพาะใน UI, `ignore_permissions=True` กับการกระทำของผู้ใช้, SQL ที่ต่อ string จาก input, เชื่อราคาที่ client ส่งมา) ทำให้หมวด Permission and Security ได้ไม่เกิน 5/15
- ถ้า baseline suite พัง หมวด Testing ได้ไม่เกิน 5/10
- ผลการประเมินรวมแบ่งเป็น 4 ระดับ: 90–100 พร้อมพัฒนางานได้เองในระดับ junior, 75–89 เข้าใจดีต้องการคำแนะนำเล็กน้อย, 60–74 ต้องฝึกเพิ่ม, ต่ำกว่า 60 ต้องทบทวนบทเรียนพื้นฐาน

---

## 7. คำแนะนำ

- เริ่มจากคำถาม "ถ้ามีคนเรียก API นี้ตรง ๆ โดยไม่ผ่าน UI จะเกิดอะไรขึ้น" ทุกครั้งที่เขียนกฎ
- ดูว่า baseline แก้ปัญหาที่คล้ายกันอย่างไร เช่น การตรวจสิทธิ์รายเอกสารใน `maintenance_management/permissions.py` การทำ action ให้ idempotent และ atomic ใน `maintenance_management/services/maintenance_service.py` และการคิดราคาจาก master ใน `services/maintenance_cost_service.py`
- เขียน test ของกรณี "ไม่มีสิทธิ์" ตั้งแต่ต้น ไม่ใช่ตอนท้าย
- ถ้าเวลาไม่พอ ให้ทำ requirement บังคับให้ครบและถูกต้องก่อน ทำ optional ทีหลัง ฟีเจอร์ครบแต่มีช่องโหว่ ได้คะแนนน้อยกว่าฟีเจอร์ที่ขาดข้อ optional แต่ปลอดภัย
