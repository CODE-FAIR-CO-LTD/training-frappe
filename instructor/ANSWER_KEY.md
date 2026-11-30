# Answer Key — คู่มือเฉลยสำหรับผู้สอน

> **สำหรับผู้สอนเท่านั้น** ห้ามแจกไฟล์ในโฟลเดอร์ `instructor/` ให้ผู้เรียนก่อนจบบทเรียนหรือก่อนส่งงาน
> ถ้าทีมใช้ repository เดียวกัน ให้แยก `instructor/` ไปไว้ใน repository ส่วนตัวของผู้สอน หรือใน branch ที่ผู้เรียนเข้าไม่ได้

เอกสารนี้อธิบายว่าเฉลยแต่ละส่วนอยู่ที่ไหน และควรใช้ประเมินผู้เรียนอย่างไร
เฉลยในโครงการนี้มี 3 ระดับ

| ระดับ | ประเมินอะไร | เฉลยอยู่ที่ |
|---|---|---|
| คำถามทบทวนท้ายบท (Knowledge check) | ความเข้าใจแนวคิด เช่น "ทำไม" | `instructor/answer_key/lesson_NN.md` |
| แบบฝึกหัดปฏิบัติ EX01–EX22 | ทักษะเขียนโค้ดทีละเรื่อง | `instructor/EXERCISE_SOLUTIONS.md` และ `instructor/solutions/exNN/` |
| Capstone (บทที่ 12) และ Final Exam | การนำทุกอย่างมารวมกันได้เอง | `instructor/final_exam/GRADING_GUIDE.md` และ [EVALUATION_RUBRIC.md](EVALUATION_RUBRIC.md) |

---

## 1. เฉลยคำถามทบทวนท้ายบท

ผู้เขียนแต่ละบทเขียนเฉลยไว้คู่กับบทเรียน ชื่อไฟล์ตรงกับบทเรียนใน `docs/exercises/`

| บท | หัวข้อ | บทเรียน (ผู้เรียนเห็น) | เฉลย (ผู้สอนเท่านั้น) |
|---|---|---|---|
| 01 | Introduction to Frappe Framework | [lesson_01.md](../docs/exercises/lesson_01.md) | [answer_key/lesson_01.md](answer_key/lesson_01.md) |
| 02 | Creating Your First DocType | [lesson_02.md](../docs/exercises/lesson_02.md) | [answer_key/lesson_02.md](answer_key/lesson_02.md) |
| 03 | Python Controllers | [lesson_03.md](../docs/exercises/lesson_03.md) | [answer_key/lesson_03.md](answer_key/lesson_03.md) |
| 04 | Frappe ORM | [lesson_04.md](../docs/exercises/lesson_04.md) | [answer_key/lesson_04.md](answer_key/lesson_04.md) |
| 05 | Creating Custom APIs | [lesson_05.md](../docs/exercises/lesson_05.md) | [answer_key/lesson_05.md](answer_key/lesson_05.md) |
| 06 | Permission and Security | [lesson_06.md](../docs/exercises/lesson_06.md) | [answer_key/lesson_06.md](answer_key/lesson_06.md) |
| 07 | Business Logic and Service Layer | [lesson_07.md](../docs/exercises/lesson_07.md) | [answer_key/lesson_07.md](answer_key/lesson_07.md) |
| 08 | Workflow and Document Lifecycle | [lesson_08.md](../docs/exercises/lesson_08.md) | [answer_key/lesson_08.md](answer_key/lesson_08.md) |
| 09 | Vue 3 and Frappe UI | [lesson_09.md](../docs/exercises/lesson_09.md) | [answer_key/lesson_09.md](answer_key/lesson_09.md) |
| 10 | Hooks and Background Jobs | [lesson_10.md](../docs/exercises/lesson_10.md) | [answer_key/lesson_10.md](answer_key/lesson_10.md) |
| 11 | Reports and Testing | [lesson_11.md](../docs/exercises/lesson_11.md) | [answer_key/lesson_11.md](answer_key/lesson_11.md) |
| 12 | Final Capstone Project | [lesson_12.md](../docs/exercises/lesson_12.md) | [answer_key/lesson_12.md](answer_key/lesson_12.md) |

### วิธีใช้เฉลยคำถามทบทวน

1. **ให้ผู้เรียนตอบก่อนเปิดเฉลยเสมอ** จะตอบปากเปล่าใน stand-up หรือเขียนใน PR description ก็ได้
2. **ให้คะแนนจากเหตุผล ไม่ใช่จากคำ** เฉลยเป็นแค่ "คำตอบตัวอย่าง" ถ้าผู้เรียนใช้คำต่างไปแต่เหตุผลถูก ถือว่าถูก
3. **ถามต่ออีกหนึ่งชั้น (follow-up)** ทุกครั้งที่ผู้เรียนตอบถูก เพื่อแยก "จำได้" ออกจาก "เข้าใจ" เช่น
   - ผู้เรียนตอบ "`validate()` ทำงานก่อนบันทึก" → ถามต่อ "ถ้าเรียก `frappe.db.set_value()` ตรง ๆ `validate()` จะทำงานไหม แล้วเป็นปัญหาอย่างไร"
   - ผู้เรียนตอบ "`has_permission` hook ใช้จำกัดสิทธิ์รายเอกสาร" → ถามต่อ "แล้ว list view ใช้ hook ตัวไหน ถ้ามีแค่ตัวเดียวจะเกิดอะไรขึ้น"
4. **บันทึกผล** ลงในตาราง Scoring Sheet ของ [EVALUATION_RUBRIC.md](EVALUATION_RUBRIC.md) ช่อง "Knowledge checks"

### เกณฑ์ประเมินคำตอบปากเปล่า / คำตอบเขียน

| ระดับ | ลักษณะคำตอบ | ตัวอย่าง (คำถาม: "ทำไม service ไม่เรียก `frappe.db.commit()`") |
|---|---|---|
| 3 — เข้าใจลึก | อธิบายกลไก บอกผลกระทบ และยกตัวอย่างจากโค้ดในโปรเจกต์ได้ | "Frappe commit ให้เองตอนจบ request และ rollback เมื่อมี exception ถ้า service commit เองกลางทาง แล้วขั้นถัดไปพัง ข้อมูลครึ่ง ๆ กลาง ๆ จะค้างอยู่ใน DB ใน `maintenance_service.py` จึงใช้ `@atomic` (savepoint) แทน" |
| 2 — เข้าใจ | บอกเหตุผลถูก แต่ยังไม่เชื่อมกับโค้ดจริงหรือ edge case | "เพราะ Frappe commit ให้อัตโนมัติ" |
| 1 — จำได้ | ท่องกฎได้ แต่บอกเหตุผลไม่ได้ | "เพราะในเอกสารบอกว่าห้าม" |
| 0 — ไม่เข้าใจ / เข้าใจผิด | ไม่ตอบ หรือตอบสิ่งที่ผิด | "เพื่อให้เร็วขึ้น" |

ผู้เรียนที่ได้ระดับ 1 ซ้ำหลายข้อในบทเดียวกัน ควรให้ทำ inline drill ของบทนั้นซ้ำ แล้วถามใหม่ในอีก 1–2 วัน

---

## 2. เฉลยแบบฝึกหัดปฏิบัติ (EX01–EX22)

ดู [EXERCISE_SOLUTIONS.md](EXERCISE_SOLUTIONS.md) ซึ่งมี

- ตารางรวมแบบฝึกหัดทั้ง 22 ข้อ พร้อมลิงก์ไป `solutions/exNN/SOLUTION.md`
- วิธีตรวจงานผู้เรียน (baseline suite + exercise test)
- วิธี apply reference solution เพื่อสาธิต
- ตัวอย่าง "คำตอบที่ผิด" ที่พบบ่อย พร้อมเหตุผลว่าผิดเพราะอะไร

---

## 3. Final Exam และ Capstone

| งาน | โจทย์ (ผู้เรียนเห็น) | คู่มือให้คะแนน (ผู้สอนเท่านั้น) |
|---|---|---|
| Capstone "Safety Inspection" (บทที่ 12) | [lesson_12.md](../docs/exercises/lesson_12.md) | [answer_key/lesson_12.md](answer_key/lesson_12.md) + rubric |
| Final Exam "Spare Part Requisition" | [FINAL_EXAM.md](../docs/FINAL_EXAM.md) | [final_exam/GRADING_GUIDE.md](final_exam/GRADING_GUIDE.md) |

สรุปเฉลย Final Exam (รายละเอียดอยู่ใน GRADING_GUIDE)

- **Data model ที่ควรได้** เป็น DocType แบบ submittable เช่น `Spare Part Requisition` ที่ link ไป `Maintenance Work Order` มี child table รายการอะไหล่ (`spare_part`, `quantity`) และมี `status` แยกจาก `docstatus`
- **Workflow ที่ควรได้** Draft → Pending Approval → Approved (docstatus 1) / Rejected (docstatus 1) เมื่อ Approved ระบบต้องเพิ่มอะไหล่เข้า work order **ฝั่ง server** ใน `on_submit` (หรือใน service ที่ทำงานใน transaction เดียวกัน) และห้ามเพิ่มซ้ำ
- **Permission ที่ควรได้** technician สร้างได้เฉพาะ requisition ของ work order ที่ตัวเองได้รับมอบหมาย และต้องตรวจจากค่าที่บันทึกใน DB manager อนุมัติได้ แต่อนุมัติ requisition ของตัวเองไม่ได้ auditor อ่านได้อย่างเดียว
- **API ที่ควรได้** POST และต้อง idempotent คือเรียกซ้ำแล้วไม่สร้างหรือเพิ่มอะไหล่ซ้ำ
- **Tests ที่ควรมี** happy path, permission (คนอื่นแอบสร้างหรืออนุมัติไม่ได้), duplicate/idempotency, rollback, และการคิดราคาจาก master ไม่ใช่จาก client

### ข้อผิดพลาดที่ทำให้ไม่ผ่าน Final Exam ทันที (automatic fail ของหมวด Security)

- ตรวจสิทธิ์เฉพาะใน Vue/Desk JS (ซ่อนปุ่ม) แต่ API ไม่ตรวจ
- ใช้ `ignore_permissions=True` กับการกระทำของผู้ใช้ทั้งก้อน เพื่อ "ให้มันผ่าน"
- เอา input ผู้ใช้ไปต่อใน SQL string โดยไม่ escape
- รับ `unit_cost` จาก client มาใช้เป็นราคา

ถ้าพบข้อใดข้อหนึ่ง ให้คะแนนหมวด Permission and Security ไม่เกิน 5/15 และต้องแก้ แล้ว review ใหม่ก่อนประเมินขั้นสุดท้าย

---

## 4. ข้อควรระวังในการใช้เฉลย

- **อย่าส่งไฟล์เฉลยให้ผู้เรียนดู "เพื่อเปรียบเทียบ"** ระหว่างทำแบบฝึกหัด ถ้าผู้เรียนติด ให้ใช้ Hints ใน `docs/exercises/practice/exNN-*.md` ก่อน ถ้ายังติด ให้ pair programming 15 นาที
- **เฉลยไม่ได้เป็นคำตอบเดียวที่ถูก** ถ้าผู้เรียนใช้วิธีต่างจากเฉลยแต่ผ่าน exercise test ผ่าน baseline suite และไม่ละเมิดหลักใน [CODE_REVIEW_GUIDE.md](CODE_REVIEW_GUIDE.md) ให้ถือว่าถูก แล้วชวนคุยว่า trade-off ต่างกันอย่างไร
- **เฉลยอ้างอิง Frappe v16** (16.61.0) ถ้าทีมใช้เวอร์ชันอื่น ให้ตรวจ API ที่ใช้ใน source ของ Frappe ก่อน โดยเฉพาะเรื่อง permission hook และ query engine ที่เปลี่ยนใน v16
