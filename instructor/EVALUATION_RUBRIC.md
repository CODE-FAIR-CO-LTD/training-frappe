# Evaluation Rubric — เกณฑ์ประเมินผล 100 คะแนน

> **สำหรับผู้สอน** ผู้เรียนเห็นได้ว่ามีหมวดอะไรและน้ำหนักเท่าไร (ระบุใน [docs/FINAL_EXAM.md](../docs/FINAL_EXAM.md))
> แต่ตัวบ่งชี้ละเอียดและหลักฐานที่ผู้สอนบันทึก เก็บไว้ในเอกสารนี้

## 1. ภาพรวม

| # | หมวด | คะแนน |
|---|---|---|
| A | Frappe Fundamentals | 10 |
| B | DocType and Data Modeling | 15 |
| C | Python Controller | 15 |
| D | API Implementation | 15 |
| E | Permission and Security | 15 |
| F | Frontend Integration | 10 |
| G | Testing | 10 |
| H | Code Quality and Git Workflow | 10 |
| | **รวม** | **100** |

### ระดับผลการประเมิน

| คะแนน | ระดับ | ความหมาย | สิ่งที่ทำต่อ |
|---|---|---|---|
| 90–100 | **Ready for independent junior development** | รับงาน feature ขนาดเล็กถึงกลางได้เอง review ตามรอบปกติ | มอบหมายงานจริงในโปรเจกต์ทีม |
| 75–89 | **Good understanding, minor supervision needed** | เข้าใจหลักครบ ยังพลาดบางเรื่อง | รับงานจริง แต่มี mentor review ทุก PR 1–2 เดือน |
| 60–74 | **Needs additional practice** | รู้ "how" แต่ยังไม่ค่อยรู้ "why" พลาดเรื่องสำคัญซ้ำ | ทำแบบฝึกหัดของหมวดที่ต่ำกว่า 60% ซ้ำ แล้วสอบ Final Exam ใหม่ (โจทย์ variant) |
| ต่ำกว่า 60 | **Repeat foundational lessons** | พื้นฐานยังไม่พอ | เรียนบท 01–08 ใหม่ พร้อม pair programming |

### เงื่อนไขพิเศษ (guardrails)

คะแนนรวมสูงอย่างเดียวไม่พอ เพราะบางเรื่องพลาดแล้วเสียหายมาก

1. **ระดับ "Ready" (90+)** ต้องได้หมวด E (Permission and Security) อย่างน้อย **12/15** และหมวด G (Testing) อย่างน้อย **8/10**
2. **Security blocker ใน Final Exam** (ตรวจสิทธิ์แค่ฝั่ง frontend, `ignore_permissions=True` กับการกระทำของผู้ใช้, SQL injection, เชื่อราคาหรือสิทธิ์จาก client) ทำให้หมวด E ได้ **ไม่เกิน 5/15** จนกว่าจะแก้และ review ใหม่
3. **Baseline suite พัง** ในงานที่ส่ง Final Exam (ทำให้ฟีเจอร์เดิมเสีย) ทำให้หมวด G ได้ไม่เกิน 5/10
4. **คัดลอกเฉลย** (`instructor/solutions/`) หรือโค้ดของเพื่อนใน Final Exam ถือว่าสอบไม่ผ่าน และต้องสอบใหม่ด้วยโจทย์ variant

---

## 2. แหล่งหลักฐานและการรวมคะแนน

ผู้สอนให้คะแนนแต่ละหมวด **ครั้งเดียว** ตอนจบหลักสูตร โดยดูหลักฐานจาก 3 แหล่ง

| แหล่งหลักฐาน | น้ำหนัก | เหตุผล |
|---|---|---|
| แบบฝึกหัด EX01–EX22 + คำถามทบทวน | 30% | ดูพัฒนาการ และว่าผู้เรียนแก้ตาม review ได้หรือไม่ |
| Capstone "Safety Inspection" (บทที่ 12) | 30% | ดูการออกแบบเองทั้ง feature โดยมี mentor ช่วยได้ |
| Final Exam "Spare Part Requisition" | 40% | ดูความสามารถทำงานเองโดยไม่มีความช่วยเหลือ |

**วิธีคำนวณ** ในแต่ละหมวด ให้ score band (ดูหัวข้อ 3) แยกต่อแหล่ง แล้วถ่วงน้ำหนัก

```text
คะแนนหมวด = (คะแนนจากแบบฝึกหัด × 0.3) + (คะแนนจาก capstone × 0.3) + (คะแนนจาก final exam × 0.4)
ปัดเศษเป็นจำนวนเต็มที่ใกล้ที่สุด
```

ตัวอย่าง หมวด E (เต็ม 15): แบบฝึกหัด 12, capstone 13, final exam 10 → 3.6 + 3.9 + 4.0 = 11.5 → **12**

> ถ้าแหล่งใดไม่มีหลักฐานของหมวดนั้น (เช่นผู้เรียนไม่ได้ทำ Vue page ใน capstone) ให้กระจายน้ำหนักไปยังแหล่งที่เหลือตามสัดส่วน
> ยกเว้นหมวด F ถ้าไม่มีหลักฐานจาก Final Exam เลย ให้ใช้แบบฝึกหัด EX21/EX22 เป็นหลัก

---

## 3. เกณฑ์รายหมวด

แต่ละหมวดแบ่งเป็น 4 band ได้แก่ **Excellent / Good / Developing / Insufficient**
ช่วงคะแนนของหมวดเต็ม 15 คือ 13–15 / 10–12 / 6–9 / 0–5 และของหมวดเต็ม 10 คือ 9–10 / 7–8 / 4–6 / 0–3

### A. Frappe Fundamentals (10)

**ประเมินอะไร** เข้าใจ bench, site, app, module, DocType, request lifecycle, developer mode, migrate และ fixtures ว่าทำงานอย่างไรและทำไม

| Band | ตัวบ่งชี้ |
|---|---|
| 9–10 | ติดตั้ง/อัปเดตแอปบน site ใหม่ได้เองโดยไม่ต้องดูเอกสาร อธิบายได้ว่าทำไมต้อง `migrate`, `bench restart`, `clear-cache` และรู้ว่า fixtures เขียนทับการแก้ใน Desk แก้ปัญหา environment ได้เองจาก log |
| 7–8 | ใช้คำสั่งหลักถูก แต่ต้องดูเอกสารบ้าง อธิบายความต่างของ site กับ app ได้ |
| 4–6 | ทำตามขั้นตอนได้ แต่อธิบายไม่ได้ว่าแต่ละคำสั่งทำอะไร ติดปัญหา environment ซ้ำ |
| 0–3 | สับสนระหว่าง site, app, bench แก้ไฟล์ใน `apps/frappe` |

**หลักฐาน:** EX01, คำถามทบทวนบท 01 / 02 / 10, capstone (ตอนติดตั้งและ migrate), Final Exam ข้อ "ส่งมอบ" (ติดตั้งบน site สะอาดได้)

### B. DocType and Data Modeling (15)

**ประเมินอะไร** ออกแบบ DocType, field type, naming, Link / Child Table, submittable และใช้ property ของ framework แทนโค้ด

| Band | ตัวบ่งชี้ |
|---|---|
| 13–15 | ออกแบบ DocType ใหม่ได้เหมาะสมโดยไม่ต้องบอก เลือก Date/Datetime, Currency/Float, Link/Select ถูก ใช้ `reqd`, `unique`, `non_negative`, `fetch_from`, `no_copy`, `set_only_once` อย่างตั้งใจ แยก `status` กับ `docstatus` และอธิบาย trade-off ได้ (เช่น ทำไมเลือก submittable) |
| 10–12 | ออกแบบถูกเป็นส่วนใหญ่ พลาดเล็กน้อย เช่น ลืม `no_copy` หรือใช้ Data แทน Link 1–2 จุด |
| 6–9 | ทำงานได้ แต่ใช้ Python ตรวจสิ่งที่ประกาศใน DocType ได้ หรือเลือก type ผิดจนกระทบ logic |
| 0–5 | โครงสร้างข้อมูลทำให้ทำ requirement ไม่ได้ เช่น เก็บหลายค่าใน Data field เดียวแทน child table |

**หลักฐาน:** EX02, EX03, EX04, EX05, EX13 (field ใหม่), EX20, capstone data model, Final Exam data model

### C. Python Controller (15)

**ประเมินอะไร** ใช้ lifecycle hooks ถูกจังหวะ ทำให้กฎธุรกิจอยู่ฝั่ง server และครอบทุกช่องทาง

| Band | ตัวบ่งชี้ |
|---|---|
| 13–15 | ใส่กฎใน hook ที่ถูก (`before_insert` สำหรับค่าที่ใช้ตั้งชื่อ, `validate`, `before_submit`, `before_cancel`, `on_submit` / `on_cancel` สำหรับ side effect) ใช้ `has_value_changed()` / `get_doc_before_save()` รักษา invariant ของ status↔docstatus และ allowed transitions ใช้ exception class ที่เจาะจง ไม่มี side effect ใน `validate` |
| 10–12 | ใช้ hook ถูกเป็นส่วนใหญ่ บางกฎอยู่ผิดจังหวะ (เช่น กฎตอนปิดงานอยู่ใน `validate` แทน `before_submit`) แต่ยังถูกต้อง |
| 6–9 | กฎบางข้ออยู่ใน API หรือ JS แทน controller หรือเปลี่ยนเอกสารอื่นด้วย `frappe.db.set_value` |
| 0–5 | กฎธุรกิจหลักไม่อยู่ฝั่ง server หรือ controller ทำให้ข้อมูลไม่สอดคล้อง |

**หลักฐาน:** EX02, EX04, EX05, EX06, EX10, EX11, EX14, capstone, Final Exam (on_submit ที่เพิ่มอะไหล่เข้า work order)

### D. API Implementation (15)

**ประเมินอะไร** แยก native REST กับ custom API ได้ API บาง, HTTP method ถูก, input validation, error handling, response คงที่, idempotent และไม่ commit

| Band | ตัวบ่งชี้ |
|---|---|
| 13–15 | ไม่เขียน CRUD ซ้ำ ใช้ `methods=["POST"]`/`["GET"]` ถูก มี type hints API เรียก service ตัวเดียว คืน response คงที่ การกระทำเปลี่ยนสถานะ idempotent (คืน `changed: false`) มี savepoint เมื่อเขียนหลายครั้ง และเขียนตัวอย่าง curl ใน PR ได้ |
| 10–12 | API ทำงานถูก แต่ logic บางส่วนอยู่ใน handler หรือ response ไม่คงที่ หรือ idempotent ไม่ครบทุกกรณี |
| 6–9 | ใช้ GET กับการเปลี่ยนข้อมูล หรือไม่ตรวจ input หรือเรียกซ้ำแล้วสร้างข้อมูลซ้ำ |
| 0–5 | API ไม่ทำงาน หรือ `commit()` ใน API/service |

**หลักฐาน:** EX07, EX09, EX15, EX16, EX20, capstone API, Final Exam API (`approve` / `create` เรียกซ้ำได้อย่างปลอดภัย)

### E. Permission and Security (15)

**ประเมินอะไร** Role Permission, If Owner, permlevel, User Permission, row-level hooks และ API security ทั้งหมดบังคับใช้ฝั่ง server

| Band | ตัวบ่งชี้ |
|---|---|
| 13–15 | permission matrix ครบและพอดีกับหน้าที่ ใช้ `has_permission` + `permission_query_conditions` คู่กันและตรวจจากค่าใน DB ใช้ permlevel กับ field ที่บาง role ห้ามแก้ ตรวจสิทธิ์ก่อน idempotent shortcut ไม่ใช้ `ignore_permissions` โดยไม่มีเหตุผล ไม่ต่อ SQL string และมี test กรณีไม่มีสิทธิ์ทุก endpoint |
| 10–12 | ปลอดภัยในกรณีหลัก แต่พลาด 1 จุดที่ไม่ร้ายแรง เช่น report เห็นข้อมูลเกินเล็กน้อย หรือขาด test unauthorized บาง endpoint |
| 6–9 | มีช่องโหว่ที่ผู้ใช้ทั่วไปทำได้ผ่าน API ตรง เช่น technician แก้งานคนอื่นได้ |
| 0–5 | security blocker (ดู guardrail ข้อ 2) |

**หลักฐาน:** EX08, EX12 (report permission), EX15, EX16, EX20, capstone, Final Exam (หมวดที่น้ำหนักสูงสุดของการสอบ)

### F. Frontend Integration (10)

**ประเมินอะไร** Vue 3 Composition API + frappe-ui 1.2.0: `useList`, `useDoc`, `useNewDoc`, `useCall`, `call()`, loading/error/empty state และความเข้าใจว่า frontend คุยกับ backend อย่างไร

| Band | ตัวบ่งชี้ |
|---|---|
| 9–10 | ใช้ API ที่เหมาะกับงาน (REST v2 composables สำหรับ CRUD, `call()` สำหรับ business action) มี loading/error/empty state, form validation เพื่อ UX แต่พึ่ง server จริง component แยกดี props/emits ชัด typecheck และ build ผ่าน |
| 7–8 | ทำงานครบ แต่ state บางแบบหายไป หรือมี logic ซ้ำที่ควรเป็น composable |
| 4–6 | ทำงานได้บางส่วน หรือสร้าง HTTP client เอง หรือ hard-code ค่าที่ควรมาจาก server |
| 0–3 | ไม่ทำงาน หรือใช้การซ่อนปุ่มแทนการตรวจสิทธิ์ |

**หลักฐาน:** EX21, EX22, บทที่ 09, capstone หรือ Final Exam ส่วน Vue (optional แต่ให้คะแนนหมวดนี้)

**ตัวอย่างอ้างอิงใน baseline** (ใช้เทียบกับงานผู้เรียน): `frontend/src/api/maintenance.ts` (wrapper ของ `call()` สำหรับ business action ที่ path ของ method อยู่ที่เดียว), `frontend/src/pages/MachineList.vue` (`useList` + filter แบบ getter + load more), `frontend/src/pages/MachineDetail.vue` (`useDoc` คู่กับ `useList`), `frontend/src/pages/Dashboard.vue` (`useCall` กับ GET API แบบ v2)

### G. Testing (10)

**ประเมินอะไร** เขียน test ที่พิสูจน์ behavior ได้จริง ด้วยข้อมูลที่ควบคุมเอง และรันในนามผู้ใช้จริง

| Band | ตัวบ่งชี้ |
|---|---|
| 9–10 | มี test ครอบ happy path, business rule, unauthorized, duplicate/idempotency และ rollback ใช้ `set_user` assert exception ที่เจาะจง mock `frappe.enqueue` สำหรับ job ใช้ `assertQueryCount` เมื่อเกี่ยวกับ performance test fail เมื่อถอดโค้ดใหม่ออก และ baseline suite ยังผ่าน |
| 7–8 | ครอบกรณีหลักครบ ขาดกรณีขอบ 1–2 กรณี |
| 4–6 | มีแต่ happy path หรือรันเป็น Administrator ทั้งหมด หรือพึ่ง sample data |
| 0–3 | ไม่มี test หรือ test ผ่านเสมอแม้โค้ดผิด (ตรวจด้วย buggy variant แบบ EX19) |

**หลักฐาน:** EX19 (สำคัญที่สุด), test ที่ผู้เรียนเขียนเพิ่มในทุกแบบฝึกหัด, capstone, Final Exam

### H. Code Quality and Git Workflow (10)

**ประเมินอะไร** โค้ดอ่านง่าย, ไม่ซ้ำซ้อน, ไม่สร้าง abstraction เกินจำเป็น, ruff ผ่าน, branch/commit/PR ตาม [docs/GIT_WORKFLOW.md](../docs/GIT_WORKFLOW.md) และรับ feedback อย่างมืออาชีพ

| Band | ตัวบ่งชี้ |
|---|---|
| 9–10 | ruff ผ่าน function สั้นและชื่อสื่อความหมาย comment อธิบาย "ทำไม" branch name ถูก commit เล็กและข้อความดี PR description ครบตาม template ตอบ review ชัดเจน แก้ merge conflict ได้เอง |
| 7–8 | คุณภาพดี มีจุดเล็กน้อย เช่น commit ใหญ่ไป PR description ขาดวิธีทดสอบ |
| 4–6 | โค้ดซ้ำหลายจุด commit ปน หลายเรื่องใน PR เดียว ต้องเตือนเรื่อง template บ่อย |
| 0–3 | push ตรงเข้า `main` ไม่มี PR หรือมีไฟล์ที่ไม่ควร commit (build output, secrets) |

**หลักฐาน:** ทุก PR ตลอดหลักสูตร, Final Exam (PR ที่ส่ง)

---

## 4. Scoring Sheet (copy ไปใช้ต่อผู้เรียนหนึ่งคน)

```markdown
# Scoring Sheet — <ชื่อผู้เรียน>   ผู้ประเมิน: <ชื่อ>   วันที่: <YYYY-MM-DD>

## 4.1 คะแนนรายหมวด
| หมวด | เต็ม | แบบฝึกหัด (30%) | Capstone (30%) | Final Exam (40%) | รวม (ปัดเศษ) | หลักฐานสำคัญ (PR / commit / หมายเหตุ) |
|---|---|---|---|---|---|---|
| A Frappe Fundamentals | 10 | | | | | |
| B DocType and Data Modeling | 15 | | | | | |
| C Python Controller | 15 | | | | | |
| D API Implementation | 15 | | | | | |
| E Permission and Security | 15 | | | | | |
| F Frontend Integration | 10 | | | | | |
| G Testing | 10 | | | | | |
| H Code Quality and Git Workflow | 10 | | | | | |
| **รวม** | **100** | | | | | |

## 4.2 Guardrails
- [ ] E ≥ 12 และ G ≥ 8 (จำเป็นสำหรับระดับ Ready)
- [ ] ไม่มี security blocker ค้างใน Final Exam
- [ ] Baseline suite ผ่านในงาน Final Exam
- [ ] ไม่พบการคัดลอกเฉลย

## 4.3 ความคืบหน้าแบบฝึกหัด
| EX | สถานะ (✅ ผ่าน / 🔁 แก้ตาม review / ❌ ไม่ส่ง) | จำนวนรอบ review | หมายเหตุ |
|---|---|---|---|
| EX01 | | | |
| … | | | |
| EX22 | | | |

## 4.4 Knowledge checks (ระดับ 0–3 ต่อบท ดู ANSWER_KEY.md)
| บท | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ระดับ | | | | | | | | | | | | |

## 4.5 สรุปผล
- คะแนนรวม: ____ / 100 → ระดับ: ____________________
- จุดแข็ง (2–3 ข้อ, เจาะจง):
- สิ่งที่ต้องพัฒนา (2–3 ข้อ, เจาะจง พร้อมแบบฝึกหัดที่แนะนำ):
- แผนถัดไป (ตามตารางระดับ):
```

**วิธีใช้คอลัมน์ "แบบฝึกหัด"** ให้ดูแบบฝึกหัดที่เป็นหลักฐานของหมวดนั้น (ระบุในหัวข้อ 3) แล้วเลือก band จากงานรอบสุดท้ายหลัง review
แต่ถ้าผู้เรียนต้องได้ hint ที่บอกวิธีแก้ตรง ๆ ในข้อนั้น ให้ลด 1 band

---

## 5. ความสัมพันธ์ระหว่างงานกับหมวด (สรุป)

| งาน | A | B | C | D | E | F | G | H |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| EX01 | ● | | | | | | | ○ |
| EX02–EX05 | ○ | ● | ● | | | | ○ | ○ |
| EX06 | | ○ | ● | | | | ○ | ○ |
| EX07, EX15 | | | ○ | ● | ○ | | ○ | ○ |
| EX08 | | | | ○ | ● | | ● | ○ |
| EX09, EX10, EX14, EX16 | | | ● | ● | ○ | | ○ | ○ |
| EX11 | ○ | | ● | | ○ | | ○ | ○ |
| EX12, EX17 | | | | ○ | ○ | | ● | ○ |
| EX13, EX18 | ○ | ○ | ○ | | | | ● | ○ |
| EX19 | | | | | | | ● | ○ |
| EX20 | ○ | ● | ● | ● | ● | | ● | ● |
| EX21, EX22 | | | | | ○ | ● | | ○ |
| Capstone | ● | ● | ● | ● | ● | ○ | ● | ● |
| Final Exam | ● | ● | ● | ● | ● | ○ | ● | ● |

● หลักฐานหลัก ○ หลักฐานรอง
