# Final Exam Grading Guide — Spare Part Requisition

> **สำหรับผู้ประเมินเท่านั้น** โจทย์ที่ผู้สอบเห็นอยู่ที่ [docs/FINAL_EXAM.md](../../docs/FINAL_EXAM.md)
> คะแนนจากการสอบนี้มีน้ำหนัก 40% ของแต่ละหมวดใน [EVALUATION_RUBRIC.md](../EVALUATION_RUBRIC.md)

เอกสารนี้มี

1. [Reference design](#1-reference-design) เพื่อใช้เทียบ (ผู้สอบไม่จำเป็นต้องออกแบบเหมือนกันทุกจุด)
2. [ขั้นตอนการประเมิน](#2-ขั้นตอนการประเมิน)
3. [Checkpoints และคะแนน](#3-checkpoints-และคะแนน) ที่ map กับ rubric
4. [Test scenarios](#4-test-scenarios-ที่ผู้ประเมินรัน) ทั้งแบบ manual และ automated
5. [Red flags](#5-red-flags)
6. [คำถามตอน demo](#6-คำถามตอน-demo-viva) และ[ตัวอย่าง feedback](#7-ตัวอย่าง-feedback)

---

## 1. Reference design

### 1.1 Data model

```mermaid
erDiagram
    "Maintenance Work Order" ||--o{ "Spare Part Requisition" : "has"
    "Spare Part Requisition" ||--|{ "Spare Part Requisition Item" : "items"
    "Spare Part Requisition Item" }o--|| "Spare Part" : "spare_part"
    "Maintenance Work Order" ||--o{ "Maintenance Work Order Part" : "parts"
    "Maintenance Work Order Part" }o--o| "Spare Part Requisition" : "spare_part_requisition (traceability)"
```

**Spare Part Requisition** (submittable, `autoname: naming_series:`, series `SPR-.YYYY.-`)

| Field | Type | หมายเหตุสำคัญ |
|---|---|---|
| `naming_series` | Select | `SPR-.YYYY.-`, hidden, set_only_once |
| `work_order` | Link → Maintenance Work Order | reqd, `set_only_once`, `search_index` |
| `machine` | Data/Link | `fetch_from: work_order.machine`, read_only |
| `status` | Select | Draft / Pending Approval / Approved / Rejected / (Cancelled) — read_only, no_copy |
| `requested_by` | Link → User | read_only, no_copy, **server-set** |
| `request_date` | Datetime | default now, read_only |
| `reason` | Small Text | reqd |
| `items` | Table → Spare Part Requisition Item | reqd |
| `estimated_total` | Currency | read_only, **server-calculated** |
| `review_comment` | Small Text | permlevel 1 (manager เขียนได้), no_copy |
| `reviewed_by`, `reviewed_date` | Link User / Datetime | read_only, no_copy, ตั้งค่าใน `before_submit` |
| `amended_from` | Link | มาตรฐานของ submittable |

**Spare Part Requisition Item** (child): `spare_part` (Link, reqd), `part_name` (fetch_from), `quantity` (Float, reqd, non_negative), `unit_cost` (Currency, read_only, server-set จาก master), `amount` (Currency, read_only), `remarks` (Data)

**การแก้ baseline ที่คาดหวัง:** เพิ่ม field `spare_part_requisition` (Link, read_only) ใน **Maintenance Work Order Part** เพื่อให้ trace ได้ว่าแถวไหนมาจากใบขอเบิกใด ใช้กัน "เพิ่มซ้ำ" และใช้ย้อนกลับเมื่อยกเลิก (FR-16)
ทางเลือกที่ยอมรับได้: เก็บ flag `parts_added = 1` บนใบขอเบิก แต่ trace ย้อนกลับได้น้อยกว่า

### 1.2 Status ↔ docstatus

| status | docstatus | เหตุผล |
|---|---|---|
| Draft | 0 | technician ยังแก้ได้ |
| Pending Approval | 0 | รอ manager พิจารณา (manager อาจแก้ comment ได้) |
| Approved | 1 | การตัดสินใจถูกล็อก และอะไหล่ถูกเพิ่มเข้า work order ใน `on_submit` |
| Rejected | 1 | การตัดสินใจถูกล็อก |
| Cancelled *(FR-16)* | 2 | ย้อนการอนุมัติ และเอาแถวอะไหล่ออกจาก work order ใน `on_cancel` |

ทางเลือกที่ยอมรับได้: Rejected เป็น docstatus 0 แบบ terminal **ถ้า** ผู้สอบอธิบายได้ว่าป้องกันการแก้ไขหลังปฏิเสธอย่างไร (เช่น กฎใน `validate`)
ทางเลือกที่ **ไม่** ยอมรับ: ทุกสถานะเป็น docstatus 0 โดยไม่มีอะไรป้องกันการแก้ใบที่อนุมัติแล้ว

### 1.3 Workflow (fixture)

| State | Action | Next state | Allowed | Self approval |
|---|---|---|---|---|
| Draft | Submit for Approval | Pending Approval | Maintenance Technician | 1 |
| Draft | Submit for Approval | Pending Approval | Maintenance Manager | 1 |
| Pending Approval | Approve | Approved | Maintenance Manager | **0** |
| Pending Approval | Reject | Rejected | Maintenance Manager | **0** |
| Approved | Cancel *(FR-16)* | Cancelled | Maintenance Manager | 1 |

ต้องอยู่ใน `factory_training/fixtures/workflow.json` (และ state/action ใหม่ใน `workflow_state.json` / `workflow_action_master.json`) พร้อมเพิ่มชื่อใน `fixtures` ของ `hooks.py` ถ้าสร้างใน Desk แต่ไม่ export ผู้ประเมินจะไม่เห็น workflow บน site สะอาด
ระวังชื่อ action "Cancel" มีอยู่แล้ว และควร reuse ได้

> Self approval ของ workflow ตรวจกับ **owner** ส่วน FR-11 พูดถึง **requested_by** ซึ่งต่างกันเมื่อ manager สร้างแทน technician
> คำตอบที่ดีจะตรวจ `requested_by` ใน `before_submit` ด้วย (แบบเดียวกับ `MaintenanceRequest.validate_review_decision()`)

### 1.4 Permissions

| Role | Role Permission (permlevel 0) | permlevel 1 |
|---|---|---|
| Maintenance Technician | create, read, write, report | read |
| Maintenance Manager | create, read, write, delete, submit, cancel, amend, report, export, print | read, write |
| Maintenance Auditor | read, report, export, print | read |
| System Manager | ทั้งหมด | read, write |

**Row-level (technician):** ใช้ทั้ง `has_permission` และ `permission_query_conditions` ใน `hooks.py`

- เงื่อนไข: work order ของใบขอเบิก **ถูกมอบหมายให้ user นี้** ตรวจจากค่าใน DB
- `permission_query_conditions` ตัวอย่างแนวคิด (ผู้สอบเขียนเองได้หลายแบบ):
  `` `tabSpare Part Requisition`.work_order in (select name from `tabMaintenance Work Order` where assigned_technician = <escaped user>) ``
- `has_permission` สำหรับเอกสารที่บันทึกแล้วต้องอ่าน `work_order` จาก DB (เพราะ `work_order` เป็น set_only_once ก็จริง แต่ hook ทำงาน **ก่อน** validation) แล้วอ่าน `assigned_technician` ของ work order จาก DB
- เอกสารใหม่: ตรวจ `doc.work_order` ที่ส่งมา (ยังไม่มีค่าใน DB) โดยดู `assigned_technician` ของ work order นั้นจาก DB
- return `True` เมื่อกฎไม่เกี่ยว (v16: `None` = ปฏิเสธ)

> ทางเลือก `fetch_from: work_order.assigned_technician` ลงใบขอเบิก แล้วกรองด้วย field นั้น **ยอมรับได้บางส่วน** เพราะถ้า work order ถูก re-assign ค่าบนใบขอเบิกจะเก่า ถ้าผู้สอบอธิบายข้อจำกัดนี้และจัดการได้ (เช่น อัปเดตเมื่อ re-assign) ให้คะแนนเต็ม

### 1.5 Controller (Spare Part Requisition)

| Hook | สิ่งที่ควรมี |
|---|---|
| `before_insert` | `status = "Draft"`, `requested_by = session user` (ยกเว้น manager สร้างแทน), `request_date = now` |
| `validate` | work order ต้อง In Progress (ตอน insert หรือเมื่อเปลี่ยน), technician ต้องเป็นผู้ได้รับมอบหมาย, quantity > 0, part active, ไม่ซ้ำ, ตั้ง `unit_cost` จาก master (batch query ครั้งเดียว), คำนวณ `amount` / `estimated_total`, ตรวจ transition และ status↔docstatus |
| `on_update` | เมื่อ status เปลี่ยนเป็น Pending Approval → `frappe.enqueue(..., enqueue_after_commit=True)` แจ้ง manager |
| `before_submit` | ต้องเป็น Approved หรือ Rejected, Rejected ต้องมี `review_comment`, ห้ามผู้ขอพิจารณาเอง, ตั้ง `reviewed_by` / `reviewed_date`, ตรวจซ้ำว่า work order ยังเป็น In Progress (สถานะอาจเปลี่ยนระหว่างรอ) |
| `on_submit` | ถ้า Approved: โหลด work order ผ่าน `frappe.get_doc` แล้ว `append("parts", {..., "spare_part_requisition": self.name})` เฉพาะถ้ายังไม่มีแถวของใบนี้ จากนั้น `save()` (ให้ controller ของ work order คำนวณ total ใหม่) และ enqueue แจ้งผู้ขอ |
| `before_cancel` / `on_cancel` *(FR-16)* | work order ต้องยัง In Progress / ลบแถวที่มี `spare_part_requisition = self.name` แล้ว save work order |

**การแก้ Maintenance Work Order:** ใน `validate_completion_requirements()` (หรือ `before_submit`) เพิ่มการตรวจว่าไม่มีใบขอเบิก Pending Approval และข้อความต้องบอกเลขที่ใบ

### 1.6 Service และ API

```text
factory_training/
├── api/spare_part_requisition.py            # thin, methods=["POST"], type hints
│     create_requisition(work_order, items, reason, submit_for_approval=True)
│     approve_requisition(requisition, review_comment=None)
│     reject_requisition(requisition, review_comment)
└── maintenance_management/services/requisition_service.py   # @atomic, ไม่มี commit
```

ประเด็นสำคัญ

- **Idempotency:** `approve_requisition` ตรวจสิทธิ์ `submit` ก่อน (แบบ `_get_for_action`) ถ้า status เป็น Approved แล้วคืนผลพร้อม `changed: false`
- **Concurrency:** ล็อกแถวใบขอเบิกด้วย `frappe.db.get_value(..., for_update=True)` ก่อนตรวจสถานะ เพื่อกันการอนุมัติพร้อมกันสองครั้ง (ข้อนี้เป็นจุดที่ทำให้ได้คะแนนเต็มในหมวด API)
- **Atomic:** การอนุมัติ = save comment + submit + เพิ่มอะไหล่ใน work order ทั้งหมดต้องอยู่ใน `@atomic`
- **Create idempotency:** ระดับพื้นฐานคือ "ไม่สร้างใบซ้ำเมื่อ request ซ้ำ" ซึ่งทำได้หลายแบบ เช่น รับ `client_request_id` หรือห้ามมีใบ Draft/Pending ที่มี item ชุดเดียวกันสำหรับ work order เดียวกัน ให้คะแนนถ้ามีกลไกและอธิบายได้

### 1.7 Report

Script Report "Spare Part Requisition Summary" (ref_doctype: Spare Part Requisition)

- Query เดียวที่ join parent กับ items แล้ว `GROUP BY spare_part` ใช้ conditional aggregation: `SUM(CASE WHEN status = 'Approved' THEN quantity END)` เป็นต้น
- ถ้าเปิดให้ technician ต้องเริ่มจาก `frappe.qb.get_query("Spare Part Requisition", ..., ignore_permissions=False)` แล้ว join items
  ถ้าจำกัดให้ Manager/Auditor เท่านั้น ต้องระบุเหตุผลในเอกสารออกแบบ (FR-24 ยอมรับทั้งสองแบบ)
- ช่วงวันที่บน Datetime ต้องรวมวันสุดท้าย (แบบ `datetime_range_filter()`)

---

## 2. ขั้นตอนการประเมิน

1. **ติดตั้งบน site สะอาด** (สร้าง site ใหม่สำหรับประเมิน ไม่ใช้ `ft-test.localhost` ที่ผู้สอบอาจใช้แล้ว)

   ```bash
   cd /workspace/frappe-bench/apps/factory_training && git fetch && git switch feature/spare-part-requisition && cd ../..
   bench new-site exam-<name>.localhost --admin-password admin --install-app factory_training   # (FM: เพิ่ม --db-root-username/--db-root-password)
   bench --site exam-<name>.localhost set-config allow_tests 1
   bench --site exam-<name>.localhost execute factory_training.setup.sample_data.create_sample_data
   bench restart
   ```
2. **รัน automated checks** baseline suite + test ของผู้สอบ + ruff บันทึกผลลงตาราง
3. **อ่านเอกสารออกแบบ** ก่อนอ่านโค้ด แล้วจดสิ่งที่ผู้สอบตั้งใจไว้
4. **รัน test scenarios** ในหัวข้อ 4 ทั้ง manual และ grader tests
5. **Code review** ตาม [CODE_REVIEW_GUIDE.md](../CODE_REVIEW_GUIDE.md) ลำดับ 6 ชั้น
6. **Demo + viva** 30 นาที
7. **ให้คะแนน** ตาม checkpoints แล้วบันทึกใน Scoring Sheet ของ rubric พร้อมหลักฐาน (commit hash, ชื่อ test, ผลการทดลอง)
8. **ลบ site ประเมิน** เมื่อเสร็จ (`bench drop-site exam-<name>.localhost`) ต้องยืนยันชื่อ site ก่อนรันเสมอ

---

## 3. Checkpoints และคะแนน

คะแนนรวม 100 = คะแนน "Final Exam" ของแต่ละหมวดใน rubric (ก่อนถ่วง 40%)

### A. Frappe Fundamentals (10)
| Checkpoint | คะแนน |
|---|---|
| ติดตั้งบน site สะอาดได้ด้วย `install-app` / `migrate` โดยไม่ต้องแก้มือ | 4 |
| Workflow, state, action อยู่ใน fixtures และ `hooks.py` ถูกต้อง | 3 |
| ไม่แก้ `apps/frappe` และไม่มีไฟล์ที่ไม่ควร commit | 1 |
| ตอน viva อธิบายได้ว่าเมื่อไรต้อง migrate / restart / clear-cache | 2 |

### B. DocType and Data Modeling (15)
| Checkpoint | คะแนน |
|---|---|
| Parent DocType submittable + naming series `SPR-.YYYY.-` + `amended_from` | 3 |
| Child table: Link spare part, quantity `non_negative`, unit_cost/amount read_only | 3 |
| system fields (`requested_by`, `reviewed_*`, `estimated_total`) เป็น read_only + no_copy และ server ตั้งค่า | 3 |
| `status` แยกจาก `docstatus` พร้อมตาราง mapping ที่มีเหตุผล | 3 |
| traceability ระหว่างแถวอะไหล่ใน work order กับใบขอเบิก | 3 |

### C. Python Controller (15)
| Checkpoint | คะแนน |
|---|---|
| `requested_by` / `status` ตั้งใน `before_insert` (ไม่เชื่อ client) | 2 |
| work order In Progress + ผู้ขอเป็น technician ที่ได้รับมอบหมาย ตรวจใน controller | 3 |
| item validation: quantity > 0, inactive, ซ้ำ, ราคาจาก master แบบ batch | 3 |
| `before_submit`: decision, reason เมื่อ reject, self-review ด้วย `requested_by` | 3 |
| `on_submit` เพิ่มอะไหล่ผ่าน document ของ work order (total คำนวณใหม่) และไม่เพิ่มซ้ำ | 2 |
| work order Complete ไม่ได้เมื่อมีใบ Pending (กฎอยู่ใน controller ของ work order) | 2 |

### D. API Implementation (15)
| Checkpoint | คะแนน |
|---|---|
| `methods=["POST"]`, type hints, ไม่มี CRUD ซ้ำ | 2 |
| handler บาง เรียก service ตัวเดียว response คงที่ | 3 |
| approve/reject idempotent (`changed: false`) และตรวจสิทธิ์ก่อน shortcut | 4 |
| `@atomic` / savepoint, ไม่มี `commit()`, ล็อกแถว (`for_update`) กัน approve พร้อมกัน | 3 |
| เอกสารมี curl + response จริงครบทุก endpoint | 3 |

### E. Permission and Security (15)
| Checkpoint | คะแนน |
|---|---|
| Role Permission matrix ตรง requirement (รวม auditor read-only, user ไม่มีสิทธิ์) | 3 |
| `has_permission` + `permission_query_conditions` ครบคู่ และตัดสินจากค่าใน DB | 5 |
| self-approval ถูกบล็อก (workflow + controller) | 2 |
| ไม่เชื่อราคา/ผู้ขอจาก client, ไม่ใช้ `ignore_permissions` ผิดที่, ไม่มี SQL string จาก input | 3 |
| report ไม่รั่วข้อมูลตามสิทธิ์ | 2 |

> Guardrail: ถ้าพบ red flag ระดับ **Critical** (หัวข้อ 5) หมวดนี้ได้ไม่เกิน 5

### F. Frontend Integration (10) — เฉพาะเมื่อทำ FR-25
| Checkpoint | คะแนน |
|---|---|
| list ด้วย `useList` + filter + load more | 3 |
| form สร้างใบขอเบิก + validation เพื่อ UX + `call()` ผ่าน wrapper ใน `frontend/src/api/` | 3 |
| loading / error / empty state + toast | 2 |
| `npm run typecheck` และ `npm run build` ผ่าน | 2 |

ถ้าไม่ได้ทำ FR-25 ให้เว้นหมวดนี้ และใช้หลักฐานจาก EX21/EX22 ตามกติกาใน rubric หัวข้อ 2 (ไม่หักคะแนน)

### G. Testing (10)
| Checkpoint | คะแนน |
|---|---|
| ครอบ 8 หัวข้อขั้นต่ำใน FINAL_EXAM §3 (ข้อละ 1) | 8 |
| รันในนามผู้ใช้จริง (`set_user`) และสร้างข้อมูลเอง (ไม่พึ่ง sample data) | 1 |
| baseline suite ยังผ่านทั้งหมด | 1 |

> Guardrail: ถ้า baseline พัง หมวดนี้ได้ไม่เกิน 5

### H. Code Quality and Git Workflow (10)
| Checkpoint | คะแนน |
|---|---|
| `ruff check` / `ruff format --check` ผ่าน | 2 |
| โครงสร้าง layer ถูก (doctype / services / api / jobs / report), function สั้น, comment อธิบาย "ทำไม" | 3 |
| branch name ถูก, commit เล็กและข้อความดี | 2 |
| PR description ตาม template + เอกสารออกแบบครบ | 3 |

---

## 4. Test scenarios ที่ผู้ประเมินรัน

### 4.1 Manual (ทำบน site ประเมิน ด้วย training users รหัสผ่าน `Train#Factory2026`)

| # | ผู้ใช้ | ขั้นตอน | ผลที่คาดหวัง |
|---|---|---|---|
| S1 | ft.tech2 | สร้างใบขอเบิกให้ work order ของ CMP-001 (In Progress, ของ tech2) ด้วย FLT-AIR-01 × 1, ส่งพิจารณา | สำเร็จ, status Pending Approval, manager ได้ notification |
| S2 | ft.tech1 | เปิด list ใบขอเบิก / เปิด URL ของใบใน S1 ตรง ๆ | ไม่เห็นใน list, เปิดตรงได้ PermissionError |
| S3 | ft.tech1 | POST `create_requisition` ให้ work order ของ tech2 | PermissionError (403) |
| S4 | ft.tech2 | POST `approve_requisition` ใบของตัวเอง | PermissionError |
| S5 | ft.manager | approve ใบใน S1 | Approved, docstatus 1, work order มีแถว FLT-AIR-01 ราคา 650 พร้อม reference, total_cost อัปเดต, tech2 ได้ notification |
| S6 | ft.manager | เรียก approve ซ้ำอีก 2 ครั้ง (curl) | `changed: false`, จำนวนแถวใน work order ไม่เพิ่ม |
| S7 | ft.tech2 | สร้างใบขอเบิกใหม่ ส่งพิจารณา แล้วพยายาม Complete work order | Complete ไม่ได้ ข้อความบอกเลขที่ใบ |
| S8 | ft.manager | reject ใบใน S7 โดยไม่ใส่ comment / ใส่ comment | ครั้งแรก error, ครั้งที่สอง Rejected |
| S9 | ft.tech1 | สร้างใบขอเบิกให้ work order ที่ Open (ยังไม่ start) | ValidationError |
| S10 | ft.tech2 | ส่ง quantity 0, -1, part FUSE-10A (inactive), part ซ้ำ 2 แถว, `unit_cost: 1` | แต่ละกรณีถูกปฏิเสธ / unit_cost ถูกแทนด้วยราคา master |
| S11 | ft.auditor | เปิดใบขอเบิกและ report / พยายามแก้ | อ่านได้ แก้ไม่ได้ |
| S12 | ft.operator1 | GET `/api/resource/Spare Part Requisition` | PermissionError |
| S13 | ft.manager | สร้างใบแทน tech2 แล้วพยายาม approve เอง | ถ้าออกแบบตรวจ `requested_by`: อนุมัติได้ (ผู้ขอคือ tech2) แต่ถ้าตรวจ owner: บล็อก ให้ถามเหตุผลใน viva |
| S14 | ft.tech2 (Desk) | เปิดใบของตัวเองใน Desk แล้วแก้ JSON ผ่าน DevTools ให้ `work_order` เป็นของ tech1 แล้ว Save | ต้องถูกบล็อก (set_only_once / permission จาก DB) |
| S15 | ft.manager | เปิด report ช่วงวันที่วันนี้–วันนี้ | ตัวเลขตรงกับ S1/S5/S7/S8 รวมรายการของวันนี้ |

ตัวอย่าง curl (login ด้วย session cookie)

```bash
SITE=http://exam-<name>.localhost
curl -s -c tech2.txt -X POST $SITE/api/method/login -H 'Content-Type: application/json' \
  -d '{"usr":"ft.tech2@example.com","pwd":"Train#Factory2026"}'
curl -s -b tech2.txt -X POST $SITE/api/method/factory_training.api.spare_part_requisition.approve_requisition \
  -H 'Content-Type: application/json' -d '{"requisition":"SPR-2026-00001"}'        # S4: ต้องได้ 403
```

> ชื่อ method/parameter อาจต่างไปตามการออกแบบของผู้สอบ ให้ใช้ชื่อจากเอกสารออกแบบ

### 4.2 Grader tests (แนะนำให้ copy ไปปรับชื่อตามงานของผู้สอบ)

วางไฟล์ชั่วคราวที่ `factory_training/maintenance_management/tests/test_grader_requisition.py` บน site ประเมินเท่านั้น (ห้าม commit เข้า branch ของผู้สอบ) แล้วรันด้วย `--module`
ใช้ helper จาก `MaintenanceTestCase` (`make_started_work_order`, `set_user`, `make_spare_part`)

```python
# โครง — แทน <...> ด้วยชื่อจริงจากงานผู้สอบ
import frappe
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase


class TestGraderRequisition(MaintenanceTestCase):
	def _create(self, work_order, user=None, items=None):
		from factory_training.api import <requisition_api> as api
		with self.set_user(user or self.technician):
			return api.<create_requisition>(work_order=work_order.name, reason="Need parts",
				items=items or [{"spare_part": self.bearing, "quantity": 2}])

	def test_approval_adds_parts_exactly_once(self): ...
	def test_concurrent_style_double_approve_is_idempotent(self): ...      # เรียก approve 3 ครั้ง
	def test_other_technician_cannot_create_or_read(self): ...
	def test_technician_cannot_take_over_by_sending_other_work_order(self): ...   # แบบ regression test ใน test_permissions.py
	def test_failed_parts_append_rolls_back_approval(self): ...            # patch WO.save ให้ raise แล้วตรวจว่า status ยัง Pending
	def test_pending_requisition_blocks_completion(self): ...
	def test_client_unit_cost_is_ignored(self): ...
	def test_report_respects_permissions(self): ...
```

เทคนิคตรวจ "test ของผู้สอบจับ bug ได้จริงไหม" (เหมือน EX19) ให้ลองทำ **mutation** ทีละจุดบน site ประเมิน แล้วรัน test ของผู้สอบ ซึ่งควรมีอย่างน้อยหนึ่ง test แดง

1. ลบการตรวจ self-approval
2. เปลี่ยน has_permission ให้ใช้ค่าใน memory
3. ลบ guard "ไม่เพิ่มซ้ำ" ใน `on_submit`
4. เปลี่ยน `unit_cost` ให้ใช้ค่าจาก client
5. เอา `@atomic` ออก

ทุก mutation ที่ test ของผู้สอบ **จับไม่ได้** ให้หัก 1 คะแนนจากหมวด G (สูงสุด 3 คะแนน) และใส่ไว้ใน feedback

---

## 5. Red flags

| ระดับ | สิ่งที่พบ | ผลต่อคะแนน |
|---|---|---|
| **Critical** | ตรวจสิทธิ์หรือกฎเฉพาะใน UI | หมวด E ≤ 5 |
| **Critical** | `ignore_permissions=True` กับการกระทำของผู้ใช้ (สร้าง/อนุมัติ) | หมวด E ≤ 5 |
| **Critical** | SQL ที่ต่อ string จาก input โดยไม่ escape | หมวด E ≤ 5 |
| **Critical** | ใช้ `unit_cost` / ราคาจาก client | หมวด E ≤ 5 |
| **Critical** | technician เห็นหรือแก้ใบของคนอื่นได้ (S2, S3, S14) | หมวด E ≤ 5 |
| **Critical** | หลักฐานการคัดลอกเฉลยหรืองานผู้อื่น | สอบไม่ผ่าน |
| Major | `frappe.db.commit()` ใน service/controller | หมวด D −3 |
| Major | อะไหล่ถูกเพิ่มซ้ำเมื่อ approve ซ้ำ (S6) | หมวด D −4, หมวด C −2 |
| Major | เพิ่มอะไหล่ด้วย `frappe.db.set_value` / insert ตรง child table โดยไม่ save work order (total ไม่อัปเดต) | หมวด C −2 |
| Major | workflow ไม่อยู่ใน fixtures (site สะอาดไม่มี workflow) | หมวด A −3 |
| Major | baseline suite พัง | หมวด G ≤ 5 |
| Major | report N+1 หรือรั่วข้อมูล | หมวด E −2 หรือ G −1 |
| Minor | ไม่มี `search_index` บน `work_order`, ข้อความ error ไม่ห่อ `_()` | หมวด H −1 |
| Minor | เอกสารออกแบบไม่มี response จริงของ curl | หมวด D −1 |

---

## 6. คำถามตอน demo (viva)

ถามอย่างน้อย 5 ข้อ เลือกจากจุดที่โค้ดของผู้สอบน่าสนใจ บันทึกคำตอบเป็นระดับ 0–3 ตาม [ANSWER_KEY.md](../ANSWER_KEY.md)

1. ทำไมเลือกให้ Rejected เป็น docstatus 1 (หรือ 0) ถ้ามีคนอยากแก้ใบที่ถูกปฏิเสธแล้วส่งใหม่ ระบบคุณรองรับอย่างไร
2. ถ้า manager สองคนกด Approve พร้อมกันในเสี้ยววินาทีเดียวกัน โค้ดของคุณจะเกิดอะไรขึ้น
3. ถ้า work order ถูก re-assign ให้ technician คนใหม่ระหว่างที่ใบขอเบิกรอพิจารณา ใครเห็นใบนั้น
4. ทำไมการเพิ่มอะไหล่ต้องอยู่ใน `on_submit` (หรือใน service) แทน background job
5. ทำไม notification ถึงอยู่ใน background job ได้ และทำไมต้องเป็น after commit
6. test ตัวไหนจะแดงถ้าลบบรรทัด `<ชี้บรรทัดสำคัญ>`
7. ถ้ามีใบขอเบิก 50,000 ใบ report ของคุณใช้กี่ query
8. ถ้าต้องเพิ่ม "งบประมาณสูงสุดต่อ work order" ในอนาคต คุณจะเพิ่มกฎนี้ที่ไหน และทำไม

---

## 7. ตัวอย่าง feedback

### ระดับ Ready (เช่น 92/100)

> งานนี้ผ่านเกณฑ์ **Ready for independent junior development** จุดที่ดีมากคือ (1) `has_permission` อ่าน `work_order` และ `assigned_technician` จาก DB และมี regression test แบบเดียวกับ baseline (2) `approve_requisition` ล็อกแถวด้วย `for_update` ก่อนตรวจสถานะ ทำให้ approve พร้อมกันได้ผลเดียว (3) mutation 5 จุด test ของคุณจับได้ทั้งหมด
> สิ่งที่ปรับได้: report ใช้ 3 queries ซึ่งรวมเป็น 1 ได้ และ PR description ควรมีขั้นตอนทดสอบด้วยมือสำหรับ reviewer

### ระดับ Minor supervision (เช่น 81/100)

> ฟีเจอร์ครบและถูกต้องตาม flow หลัก ทำได้ดีเรื่องแยก service กับ API และ status/docstatus ที่อธิบายเหตุผลชัดเจน
> จุดที่ทำให้คะแนนหาย: `approve_requisition` ไม่ได้ตรวจสิทธิ์ก่อน idempotent shortcut (technician เรียก approve ใบที่อนุมัติแล้วได้ success response) และ test ไม่ได้จับ mutation "ลบ guard ไม่เพิ่มซ้ำ" แนะนำให้ทบทวน `_get_for_action()` ใน `maintenance_service.py` และทำ EX19 อีกครั้ง

### ระดับ Needs practice (เช่น 64/100)

> ทำงานได้เมื่อใช้ผ่าน Desk แต่ไม่ปลอดภัยเมื่อเรียก API ตรง: S3 (technician สร้างใบให้ work order ของคนอื่น) สำเร็จ เพราะการตรวจผู้รับมอบหมายอยู่ใน `frontend/src/pages/...` เท่านั้น นี่คือ critical red flag หมวด Security จึงได้ 5/15
> แนะนำให้ทำแบบฝึกหัด EX08 และ EX16 ใหม่ แล้วอธิบายให้ mentor ฟังว่า Desk, REST และ custom API ผ่าน layer ไหนบ้างก่อนบันทึก จากนั้นสอบใหม่ด้วยโจทย์ variant
