# Answer Key — Lesson 12: Capstone "Safety Inspection" (Reference Design)

> สำหรับผู้สอนเท่านั้น เอกสารนี้คือ **แบบอ้างอิง** (reference design) ไม่ใช่คำตอบเดียวที่ถูก ให้คะแนนตามเหตุผลและการบังคับกฎบน server ไม่ใช่ความเหมือนกับเอกสารนี้
> แบบนี้ยังไม่ได้ถูก implement และรันจริงใน repo — เป็นการออกแบบจากรูปแบบที่ใช้และทดสอบแล้วในแอปหลัก จุดที่ต้องระวังเป็นพิเศษระบุไว้ในหัวข้อ "จุดที่ผู้เรียนมักพลาด"

---

## 1. ภาพรวมการออกแบบ

```mermaid
erDiagram
    "Machine Category" ||--o{ "Safety Checklist Template" : "applies to (optional)"
    "Safety Checklist Template" ||--|{ "Safety Checklist Template Item" : items
    "Machine" ||--o{ "Safety Inspection" : inspected
    "Safety Checklist Template" ||--o{ "Safety Inspection" : "copied from"
    "Safety Inspection" ||--|{ "Safety Inspection Item" : items
    "User" ||--o{ "Safety Inspection" : "inspector / reviewed_by"
    "Safety Inspection" }o--o| "Maintenance Request" : follow_up_request
```

## 2. DocTypes (แบบอ้างอิง)

### Safety Checklist Template (master)
| fieldname | type | หมายเหตุ |
|---|---|---|
| template_name | Data | reqd, unique, `autoname: field:template_name` |
| machine_category | Link Machine Category | ไม่บังคับ |
| is_active | Check | default 1 |
| items | Table → Safety Checklist Template Item | ต้องมีอย่างน้อย 1 แถว (controller) |
| description | Small Text | |

### Safety Checklist Template Item (istable)
`check_item` (Data, reqd), `is_critical` (Check), `guidance` (Small Text)

### Safety Inspection (is_submittable = 1)
| fieldname | type | คุณสมบัติสำคัญ | เหตุผล |
|---|---|---|---|
| naming_series | Select `SI-.YYYY.-` | reqd, hidden | Lesson 02 |
| machine | Link Machine | reqd, set_only_once, in_standard_filter | |
| machine_name | Data | fetch_from machine.machine_name, read_only | |
| template | Link Safety Checklist Template | reqd, set_only_once | เปลี่ยนแม่แบบหลังคัดลอกรายการ = ข้อมูลไม่สอดคล้อง |
| inspection_date | Date | reqd, default Today | BR-03, BR-04 |
| inspector | Link User | read_only, no_copy | ตั้งโดย server (BR-07) |
| items | Table → Safety Inspection Item | | |
| overall_result | Select `\nPass\nFail` | read_only, no_copy | คำนวณโดย server (BR-06) |
| critical_failures | Int | read_only, no_copy | BR-06 |
| status | Select Draft/Submitted/Reviewed/Cancelled | read_only, no_copy, **allow_on_submit = 1** | Submitted → Reviewed เปลี่ยน status ขณะ docstatus = 1 |
| review_comment | Small Text | **permlevel 1**, allow_on_submit | เฉพาะ Manager |
| reviewed_by / reviewed_on | Link User / Datetime | read_only, allow_on_submit, no_copy | |
| follow_up_request | Link Maintenance Request | read_only, no_copy | BR-08 |
| cancellation_reason | Small Text | permlevel 1, allow_on_submit, no_copy | BR-09 |
| amended_from | Link Safety Inspection | read_only, no_copy | submittable |

### Safety Inspection Item (istable)
`check_item` (Data, reqd, read_only — คัดลอกจากแม่แบบ), `is_critical` (Check, read_only), `result` (Select `\nPass\nFail\nN/A`), `remarks` (Small Text)

### Maintenance Settings (เพิ่ม field)
`inspection_interval_days` (Int, default 30, non_negative)

## 3. Workflow และ status ↔ docstatus

| State | doc_status | Only Allow Edit For |
|---|---|---|
| Draft | 0 | Safety Officer (+ Maintenance Manager) |
| Submitted | 1 | Maintenance Manager |
| Reviewed | 1 | Maintenance Manager |
| Cancelled | 2 | Maintenance Manager |

| From | Action | To | Allowed | Self approval |
|---|---|---|---|---|
| Draft | Submit Inspection | Submitted | Safety Officer | 1 |
| Submitted | Review | Reviewed | Maintenance Manager | **0** |
| Submitted | Cancel | Cancelled | Maintenance Manager | 1 |
| Reviewed | Cancel | Cancelled | Maintenance Manager | 1 |

ประเด็นที่ต้องเข้าใจ (ใช้ถามระหว่าง demo):
- **Submitted → Reviewed เป็น 1 → 1**: `apply_workflow` เรียก `doc.save()` บนเอกสารที่ submit แล้ว → `_action = "update_after_submit"` → Frappe เรียก `before_update_after_submit` (**ไม่เรียก `validate()`**) แล้ว `validate_update_after_submit()` ตรวจว่าเปลี่ยนเฉพาะ field ที่ `allow_on_submit` — ดังนั้น `status`, `reviewed_by`, `reviewed_on`, `review_comment` ต้องเป็น allow_on_submit และกฎ review (ผู้ review ≠ inspector, ตั้ง reviewed_by/on) ต้องอยู่ใน `before_update_after_submit` (ตรวจสอบกับ source Frappe 16.61 แล้ว: `run_before_save_methods` → `before_update_after_submit`; `_save` → `validate_update_after_submit`)
- Controller invariants:
  ```python
  ALLOWED_TRANSITIONS = {"Draft": {"Submitted"}, "Submitted": {"Reviewed", "Cancelled"},
                         "Reviewed": {"Cancelled"}, "Cancelled": set()}
  STATUS_DOCSTATUS = {"Draft": 0, "Submitted": 1, "Reviewed": 1, "Cancelled": 2}
  ```
  ตรวจใน `validate()` (save/submit) **และ** `before_update_after_submit()` (กัน Submitted → Draft หรือ Reviewed → Submitted ผ่าน update after submit), `before_cancel()` ตั้ง status = Cancelled
- `before_insert()` บังคับ status = Draft (Amend / API)

## 4. ตำแหน่งของกฎ (ตัวอย่างคำตอบที่ดี)

| กฎ | ที่ | วิธี |
|---|---|---|
| BR-01 คัดลอกรายการ | Service `start_inspection` **และ** controller `before_insert` (ถ้า items ว่าง) | เพื่อให้สร้างจาก Desk ก็ได้รายการ; ตรวจ template `is_active` ใน `validate` เมื่อเป็นเอกสารใหม่ |
| BR-02 เครื่อง Retired | Controller `validate` (ใหม่/เปลี่ยนเครื่อง) | เหมือน `MaintenanceRequest.validate_machine` |
| BR-03 วันที่อนาคต | Controller `validate` | |
| BR-04 วันละใบต่อเครื่อง | Controller `validate` (query `machine`, `inspection_date`, `docstatus < 2`, `name != self.name`) + exception เฉพาะ (409) | service ควร lock แถว Machine (`for_update`) ก่อนตรวจ/สร้าง ถ้าต้องการกัน race |
| BR-05 ผลครบ / Fail ต้องมีหมายเหตุ | Controller `before_submit` | ใช้เฉพาะตอนส่ง; Draft บันทึกครึ่งทางได้ |
| BR-06 คำนวณผลรวม | Controller `validate` (ทุกครั้ง — เขียนทับค่าที่ client ส่ง) | |
| BR-07 inspector / reviewer | `before_insert`: inspector = `frappe.session.user`; `before_update_after_submit`: reviewer ≠ inspector, ตั้ง reviewed_by/on | Workflow self-approval เทียบ `owner` เท่านั้น |
| BR-08 follow-up request | Controller `on_submit` → เรียก service `create_follow_up_request(inspection)` | idempotent: ถ้ามี `follow_up_request` แล้ว return; lock Machine; หา MR active (Open หรือ Draft ของ inspector) ของเครื่อง → ผูก; ไม่มี → สร้างใหม่ (priority Urgent, problem_description รวมรายการ Fail); `self.db_set("follow_up_request", ...)`; แจ้งผู้จัดการด้วย `enqueue_after_commit=True` |
| BR-09 เหตุผลยกเลิก | Controller `before_cancel` | ไม่ใช่ `validate` |
| BR-10 invariants | Controller (หัวข้อ 3) | |

**การตัดสินใจเรื่องสิทธิ์สร้าง Maintenance Request (BR-08)** — คำตอบที่ยอมรับได้สองแบบ:

1. **(แนะนำ)** ให้ role Safety Officer มีสิทธิ์ `create`/`read`/`write` แบบ If Owner บน Maintenance Request และเพิ่ม transition "Send for Review" สำหรับ Safety Officer ใน Maintenance Request Workflow fixture → คำขอถูกสร้าง "ในนามผู้ตรวจ" จริง ๆ (`requested_by` = inspector, ผ่าน `apply_workflow` ปกติ), ไม่มี `ignore_permissions`, สอดคล้องกับความหมายทางธุรกิจ (ผู้ตรวจคือผู้รายงานปัญหา) ต้องแก้ fixture ของแอปหลัก + export + test ว่า Safety Officer ยังอ่านได้เฉพาะคำขอของตัวเอง
2. สร้างด้วย `flags.ignore_permissions = True` เป็น "ผลข้างเคียงของระบบ" (เหมือน `Machine._save_as_system`) — ยอมรับได้ถ้า: (ก) อธิบายเหตุผลและขอบเขตได้ (ข) **ยังผ่าน controller** (insert ปกติ ไม่ใช่ SQL) (ค) จัดการ Workflow ได้ถูก (Safety Officer ไม่มี transition "Send for Review" → ต้องเลือกว่าเก็บเป็น Draft แล้วแจ้งผู้จัดการ หรือ…) ถ้าผู้เรียนพยายามเรียก `apply_workflow` ในนาม Safety Officer จะเจอ `WorkflowTransitionError` — เป็นจุดที่ดีสำหรับถามว่า "แก้อย่างไรให้ไม่ข้ามสิทธิ์"

**ไม่ยอมรับ:** สร้างคำขอใน `validate()`/`before_submit()` (ซ้ำทุก save / สร้างก่อนรู้ว่าบันทึกสำเร็จ), ใช้ SQL insert, ไม่จัดการกรณีมีคำขอ Open อยู่แล้ว (จะเจอ `DuplicateMaintenanceRequestError` ทำให้ submit การตรวจไม่ได้), commit ใน on_submit

## 5. Permission matrix (แบบอ้างอิง)

| DocType | Safety Officer | Maintenance Manager | Maintenance Auditor | System Manager |
|---|---|---|---|---|
| Safety Checklist Template | read | full (CRUD) | read, report, export | full |
| Safety Inspection (permlevel 0) | create, read, write, submit, report — **เฉพาะของตัวเอง** | read, write, submit, cancel, amend, report, delete (Draft) | read, report, export, print | full |
| Safety Inspection (permlevel 1) | read | read, write | read | read, write |
| Maintenance Request | (ถ้าเลือกแบบ 1) create/read/write If Owner | เดิม | เดิม | เดิม |

Row-level ของ Safety Officer: **If Owner** ใช้ได้ดีเพราะ inspector = owner เสมอ (server ตั้งค่า) — framework-native และครอบคลุมทั้ง list และเปิดตามชื่อ ถ้าผู้เรียนใช้ `has_permission` + `permission_query_conditions` บน `inspector` ต้องตรวจว่า: hook คืน `True` เมื่อไม่เกี่ยว (v16 `None` = deny) และตัดสินจาก **ค่าใน DB** (`doc.get_db_value("inspector")`) ไม่ใช่ค่าใน memory

## 6. API (แบบอ้างอิง)

```python
# factory_training/api/safety_inspection.py
@frappe.whitelist(methods=["POST"])
def start_inspection(machine: str, template: str) -> dict:
    doc, created = safety_inspection_service.start_inspection(machine=machine, template=template)
    return inspection_response(doc, changed=created)

@frappe.whitelist(methods=["GET"])
def get_inspection_summary(from_date: str | None = None, to_date: str | None = None) -> list[dict]:
    return safety_queries.get_inspection_summary(from_date, to_date)
```

```python
# services/safety_inspection_service.py (โครง)
@atomic
def start_inspection(*, machine: str, template: str):
    frappe.has_permission("Safety Inspection", "create", throw=True)
    frappe.db.get_value("Machine", machine, "name", for_update=True)   # serialize per machine
    existing = frappe.db.get_value("Safety Inspection", {
        "machine": machine, "inspection_date": today(), "docstatus": 0,
        "inspector": frappe.session.user}, "name")
    if existing:
        return frappe.get_doc("Safety Inspection", existing), False
    doc = frappe.new_doc("Safety Inspection")
    doc.update({"machine": machine, "template": template})
    doc.insert()                      # before_insert copies items, sets inspector/status
    return doc, True
```

Summary query: `frappe.qb.get_query("Safety Inspection", fields=["machine"], filters={"docstatus": 1, ...}, ignore_permissions=False)` + `.select(Count(...), Sum(Case().when(SI.overall_result == "Fail", 1).else_(0)), Sum(SI.critical_failures), Max(SI.inspection_date)).groupby(SI.machine)`

## 7. Report และ Scheduler

- Script Report "Safety Inspection Summary": ใช้ query เดียวกับ API (permission-aware), เติม `overdue = last_inspection < today - inspection_interval_days` ใน Python, chart แบบ bar (inspections vs failed), roles: Safety Officer, Manager, Auditor, System Manager
- Scheduler (`daily`): entry function เร็ว — (1) query เครื่อง Active ทั้งหมด (2) query `MAX(inspection_date)` ต่อเครื่องของการตรวจที่ไม่ถูกยกเลิก (GROUP BY) (3) คำนวณเครื่องที่เลยกำหนดใน Python → enqueue หนึ่ง job (`queue="long"`, `job_id` ต่อวัน, `deduplicate=True`) job สร้าง Notification Log ให้ Safety Officers ด้วย `dedupe_on=["document_type", "document_name", "subject"]` โดย subject มีวันที่ตรวจล่าสุด (แจ้งครั้งเดียวต่อสถานะ) และ savepoint + `frappe.log_error` ต่อเครื่อง

## 8. โครงไฟล์ที่คาดหวัง

```text
factory_training/
├── api/safety_inspection.py
├── fixtures/workflow.json (+ workflow_state.json, workflow_action_master.json — states/actions ใหม่)
├── hooks.py                      # fixtures filters, scheduler, (hooks สิทธิ์ ถ้าใช้)
├── setup/install.py              # ensure role "Safety Officer"
└── maintenance_management/
    ├── constants.py              # InspectionStatus, InspectionAction, Role.SAFETY_OFFICER
    ├── exceptions.py             # DuplicateInspectionError, IncompleteInspectionError
    ├── doctype/safety_checklist_template/ (+ _item/)
    ├── doctype/safety_inspection/ (+ safety_inspection_item/)
    ├── doctype/maintenance_settings/ (field ใหม่)
    ├── services/safety_inspection_service.py
    ├── queries/safety_queries.py
    ├── jobs/safety_reminders.py
    ├── report/safety_inspection_summary/
    └── tests/test_safety_inspection*.py
docs/capstone/SAFETY_INSPECTION_DESIGN.md
```

## 9. Test scenarios ขั้นต่ำ (ใช้ตรวจความครบ)

1. เริ่มการตรวจ → รายการถูกคัดลอกจากแม่แบบครบ, inspector = ผู้ใช้ปัจจุบัน, status Draft
2. แม่แบบ inactive → ปฏิเสธ
3. เครื่อง Retired → ปฏิเสธ
4. วันที่อนาคต → ปฏิเสธ
5. ใบที่สองของเครื่องเดียวกันวันเดียวกัน → ปฏิเสธ (และ `start_inspection` เรียกซ้ำคืนใบเดิม)
6. submit โดยมีข้อที่ไม่มีผล → ปฏิเสธ
7. ข้อ Fail ไม่มีหมายเหตุ → ปฏิเสธ
8. client ส่ง `overall_result = "Pass"` / `critical_failures = 0` ทั้งที่มี critical Fail → server คำนวณทับ
9. submit ที่ไม่มี critical fail → ไม่สร้าง Maintenance Request
10. submit ที่มี critical fail → สร้าง Maintenance Request หนึ่งใบ, ผูก `follow_up_request`, priority Urgent
11. เครื่องมีคำขอ Open อยู่แล้ว → ผูกกับคำขอเดิม ไม่สร้างใหม่
12. แจ้งผู้จัดการ enqueue แบบ after-commit (mock `frappe.enqueue`)
13. Manager review ได้; Safety Officer review ไม่ได้; ผู้ตรวจที่เป็น Manager review ของตัวเองไม่ได้
14. save `status = "Reviewed"` บน Draft โดยไม่ submit → ปฏิเสธ; submit Draft ด้วย status ผิด → ปฏิเสธ
15. update after submit ที่พยายามเปลี่ยนผลการตรวจ → ปฏิเสธ (Frappe `validate_update_after_submit`)
16. cancel ไม่มีเหตุผล → ปฏิเสธ; มีเหตุผล → Cancelled docstatus 2
17. Amend → Draft ใหม่ ไม่มีผล/ผู้ review
18. Safety Officer A ไม่เห็นการตรวจของ B ทั้งใน `get_list` และ `has_permission(..., name)`
19. Auditor อ่านได้ แก้ไม่ได้; Technician/Guest เรียก API ไม่ได้
20. HTTP methods ของ API ถูกต้อง (`allowed_http_methods_for_whitelisted_func`)
21. Summary API/report ในนาม Safety Officer นับเฉพาะของตัวเอง
22. scheduler entry enqueue หนึ่ง job (mock) และไม่ทำอะไรเมื่อไม่มีเครื่องเลยกำหนด
23. reminder job dedupe และ log error ต่อเครื่อง (`patch.object(..., side_effect=...)`)
24. baseline suite เดิมยังผ่านทั้งหมด

## 10. Review checkpoints ต่อ milestone

| PR | สิ่งที่ผู้สอนต้องดู |
|---|---|
| Design (Day 0) | ER diagram ถูก, status↔docstatus มีเหตุผล (โดยเฉพาะ Reviewed = 1), ตารางตำแหน่งกฎไม่ใส่กฎสำคัญไว้ใน API/JS, permission matrix ครบ |
| #1 DocTypes | JSON สร้างผ่าน Desk (dev mode) ไม่ใช่เขียนมั่ว, `allow_on_submit` ถูก field, permlevel ถูก, naming series, child tables `istable`, ไม่มี field ที่ไม่ได้ใช้ |
| #2 Rules | กฎอยู่ใน controller hook ที่ถูก (before_submit vs validate vs before_update_after_submit), ใช้ exception เฉพาะ, test ต่อกฎ, test ในนามผู้ใช้จริง |
| #3 Workflow/API/Perms | fixture export แล้ว, invariants ในโค้ด, API บาง + `@atomic` + idempotent + methods ถูก, row-level ทั้ง list และ doc, hook คืน True / ใช้ค่า DB |
| #4 Follow-up/Report/Job | BR-08 อยู่ใน on_submit, idempotent, จัดการคำขอ Open เดิม, after-commit, report permission-aware, ไม่มี N+1, job dedupe + log_error + savepoint |
| #5 Final | ruff ผ่าน, suite ผ่านบน site ใหม่, เอกสารตรงกับโค้ด, PR description ดี, commit message สื่อความหมาย |

## 11. จุดที่ผู้เรียนมักพลาด (ใช้ตั้งคำถามตอน demo)

- ใส่ review logic ใน `validate()` → ไม่ทำงานตอน Submitted → Reviewed (update after submit ไม่เรียก validate) ถามว่า "ลอง review ใน Desk แล้ว reviewed_by ถูกตั้งไหม?"
- `status` ไม่ใช่ `allow_on_submit` → กด Review แล้วได้ error ประมาณ "... Not allowed to change Status after submission from Submitted to Reviewed" (`UpdateAfterSubmitError`)
- คำนวณ overall result ใน JS เท่านั้น → ให้ลองส่งผ่าน console
- สร้าง MR ซ้ำเมื่อ submit แล้ว Amend แล้ว submit อีก — ถามว่าควรสร้างใหม่ไหม (คำตอบที่ดี: ตรวจ MR active ของเครื่องก่อน ซึ่งครอบคลุมกรณีนี้)
- ใช้ `frappe.db.commit()` ใน on_submit "เพื่อให้ MR ถูกบันทึกแน่ ๆ"
- test ทั้งหมดรันเป็น Administrator → ไม่เจอบั๊ก self-review / row-level
- hook `has_permission` คืน `None` สำหรับ role อื่น → ผู้จัดการเปิดเอกสารไม่ได้ (v16)

## 12. Grading notes (แผนที่ไปยัง EVALUATION_RUBRIC)

| หมวด (คะแนน) | หลักฐานจาก capstone |
|---|---|
| Frappe Fundamentals (10) | ใช้ bench/migrate/fixtures/dev mode ถูก, อธิบาย docstatus/lifecycle ได้ใน demo |
| DocType & Data Modeling (15) | โครง DocType/child/link/naming/permlevel/allow_on_submit ถูก, ไม่มีข้อมูลซ้ำซ้อนไร้เหตุผล |
| Python Controller (15) | กฎ BR-01–BR-10 อยู่ใน hook ที่ถูก, invariants, exception เฉพาะ, ไม่มี commit |
| API Implementation (15) | API บาง, idempotent, methods ถูก, input validation แยกจาก business rules, response คงที่, ตัวอย่าง curl |
| Permission & Security (15) | matrix ครบ, row-level ทั้งสองทาง, permlevel, ไม่พึ่ง UI, จัดการสิทธิ์สร้าง MR อย่างมีเหตุผล |
| Frontend Integration (10) | Vue page (ถ้าทำ) ใช้ frappe-ui ถูก (v2 endpoints, `call()` สำหรับ action); ถ้าไม่ทำ ประเมินจากการออกแบบ API ให้ frontend ใช้ได้และการตอบคำถาม Lesson 09 |
| Testing (10) | ครอบคลุม scenarios หัวข้อ 9 (อย่างน้อย ~18/24 สำหรับเต็ม), ผู้ใช้จริง, ข้อมูลควบคุม, mock ถูกที่ |
| Code Quality & Git (10) | PR เล็กตาม milestone, review ถูกแก้, ruff ผ่าน, ชื่อ branch/commit ดี, เอกสาร |

ข้อแนะนำ: ถ้าพบช่องโหว่ด้านสิทธิ์ที่ทำให้ข้อมูลรั่ว (เช่น Safety Officer เปิดการตรวจของคนอื่นได้) ให้หักคะแนนหมวด Permission & Security อย่างน้อยครึ่งหนึ่ง แม้ส่วนอื่นจะดี — ในงานจริงนี่คือข้อบกพร่องร้ายแรง
