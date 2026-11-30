# Code Review Guide — คู่มือรีวิว Pull Request ของผู้เรียน

> **สำหรับผู้สอนและ senior developer ที่ทำหน้าที่ reviewer**
> ผู้เรียนมี checklist ของตัวเองที่ [docs/CODE_REVIEW_CHECKLIST.md](../docs/CODE_REVIEW_CHECKLIST.md)
> และ flow การทำงานด้วย Git ที่ [docs/GIT_WORKFLOW.md](../docs/GIT_WORKFLOW.md)
> PR template อยู่ที่ `.github/pull_request_template.md`

เป้าหมายของการรีวิวในโครงการฝึกอบรมนี้ **ไม่ใช่การหาโค้ดผิด** แต่คือการสอนให้ผู้เรียน **มองเห็นปัญหาเองได้ในครั้งต่อไป**
reviewer ที่ดีจะชี้ให้เห็นปัญหา อธิบาย "ทำไม" และชี้ไปยังตัวอย่างที่ดีในโค้ดฐาน (baseline) โดยไม่เขียนโค้ดแก้ให้

---

## 1. ขั้นตอนการรีวิว

```mermaid
flowchart LR
    A[ผู้เรียนเปิด PR<br/>ตาม template] --> B[Reviewer รัน<br/>automated checks]
    B -->|ไม่ผ่าน| C[Comment สั้น ๆ:<br/>ให้แก้ให้เขียวก่อน]
    C --> A
    B -->|ผ่าน| D[อ่าน PR description<br/>+ เข้าใจเจตนา]
    D --> E[รีวิวตามลำดับ 6 ชั้น]
    E --> F{มี Blocker?}
    F -->|มี| G[Request changes<br/>+ นัด pair ถ้า > 3 blockers]
    G --> A
    F -->|ไม่มี| H[Approve<br/>+ บันทึกคะแนน rubric]
```

### 1.1 ก่อนอ่านโค้ด (5–10 นาที)

1. **อ่าน PR description** ว่าผู้เรียนบอกไหมว่าแก้อะไร ทำไม ทดสอบอย่างไร ถ้าไม่บอก ให้ขอก่อน เพราะการเขียน PR description เป็นทักษะที่ประเมินด้วย (หมวด Code Quality and Git Workflow)
2. **ดูขนาด PR** ถ้าเกิน ~400 บรรทัด (ไม่นับไฟล์ JSON ที่ Frappe generate) ให้แนะนำแตก PR
3. **รัน automated checks** บน test site ตามขั้นตอนใน [EXERCISE_SOLUTIONS.md §2](EXERCISE_SOLUTIONS.md#2-วิธีตรวจงานผู้เรียน)

```bash
bench --site ft-test.localhost migrate && bench restart
bench --site ft-test.localhost run-tests --app factory_training            # baseline ต้อง OK
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_exNN_<slug>
cd apps/factory_training && ruff check factory_training && ruff format --check factory_training
```

ถ้าขั้นตอนนี้ไม่ผ่าน ให้ comment สั้น ๆ แล้วหยุด ไม่ต้องรีวิวลึกจนกว่าจะเขียว ประหยัดเวลาทั้งสองฝ่าย

### 1.2 อ่านโค้ดตามลำดับความสำคัญ

รีวิว **จากเรื่องที่แพงที่สุดถ้าพลาด ไปเรื่องที่ถูกที่สุด** อย่าเริ่มจากชื่อตัวแปร

| ลำดับ | ชั้น | คำถามหลัก |
|---|---|---|
| 1 | **Correctness** | ทำตาม requirement ครบไหม edge case (ค่าว่าง, วันที่, ทศนิยม, เอกสารที่ cancel แล้ว) ถูกไหม |
| 2 | **Security / Permissions** | ผู้ที่ไม่มีสิทธิ์ทำสิ่งนี้ผ่าน API ตรง ๆ ได้ไหม ค่าจาก client ถูกเชื่อไหม |
| 3 | **Data integrity / Transactions** | ล้มกลางทางแล้วข้อมูลค้างไหม เรียกซ้ำแล้วสร้างซ้ำไหม status กับ docstatus สอดคล้องกันไหม |
| 4 | **Framework-first** | สิ่งที่เขียนเอง Frappe มีให้อยู่แล้วไหม กฎอยู่ใน layer ที่ถูกไหม |
| 5 | **Tests** | test พิสูจน์ข้อ 1–3 ไหม รันเป็นผู้ใช้จริงไหม ข้อมูล test ควบคุมเองไหม |
| 6 | **Readability** | ชื่อ, ขนาด function, comment ที่อธิบาย "ทำไม", ruff ผ่าน |

### 1.3 เขียน comment และสรุป

- เขียน **summary comment** หนึ่งอันที่ด้านบนของ review เริ่มจากสิ่งที่ทำได้ดี 1–2 ข้อ ตามด้วยจำนวน Blocker / Major และข้อที่ต้องแก้ก่อน approve
- จำกัด comment **ไม่เกิน ~10 ข้อต่อรอบ** ถ้ามีมากกว่านั้น ให้เลือกเรื่องที่สำคัญที่สุด ที่เหลือรอรอบหน้า ผู้เรียนที่ได้ 40 comments จะแก้เป็นจุด ๆ โดยไม่เข้าใจภาพรวม
- ถ้ามี Blocker มากกว่า 3 ข้อ ให้นัด **pair session 30 นาที** แทนการเขียน comment ต่อ

---

## 2. ระดับความรุนแรง (Severity)

ใช้ prefix นำหน้าทุก comment ให้ผู้เรียนรู้ว่าต้องแก้หรือไม่ (ดัดแปลงจาก Conventional Comments)

| Prefix | ความหมาย | ต้องแก้ก่อน merge? | ตัวอย่าง |
|---|---|---|---|
| `blocker:` | ผิด requirement, ช่องโหว่ security, ข้อมูลเสียหาย, baseline test พัง | ต้องแก้ | ตรวจสิทธิ์จากค่าใน memory, `commit()` ใน service |
| `major:` | ทำงานได้แต่ผิดหลักสำคัญ จะเป็นปัญหาเมื่อระบบโต | ต้องแก้ (หรือเปิด issue ตามแก้ถ้าตกลงกัน) | N+1 query, กฎอยู่ใน API แทน controller |
| `minor:` | ปรับให้ดีขึ้น | ไม่บังคับ | แยก function ให้สั้นลง, ใช้ constant |
| `nit:` | เรื่องเล็ก (style ที่ ruff ไม่จับ) | ไม่บังคับ | ชื่อตัวแปร |
| `question:` | ไม่เข้าใจเจตนา หรืออยากให้ผู้เรียนอธิบาย | ตอบก่อน | "ถ้า job นี้ retry จะเกิดอะไร" |
| `praise:` | ชมสิ่งที่ทำดีแบบเจาะจง | – | "การใช้ savepoint ต่อรายการตรงนี้ถูกต้องมาก" |

---

## 3. Frappe-specific checklist สำหรับ reviewer

ใช้เป็นแนวทาง ไม่ต้องติ๊กครบทุกข้อในทุก PR ให้เลือกตามประเภทงาน

### 3.1 DocType และ Data modeling

- [ ] ใช้ property ของ DocType ก่อนเขียน Python เช่น `reqd`, `unique`, `non_negative`, `set_only_once`, `fetch_from`, `read_only`, `no_copy`, naming rule
- [ ] field ที่ระบบเป็นคนตั้งค่า (เลขที่, ผู้อนุมัติ, ราคา snapshot) มี `read_only` **และ** server เขียนทับเสมอ (`read_only` ไม่ป้องกันฝั่ง server)
- [ ] เลือก field type ถูก (Date กับ Datetime, Currency กับ Float, Link กับ Data, Select ต้องมี options ครบ)
- [ ] DocType ที่ต้องล็อกหลังตัดสินใจเป็น `is_submittable` และมี `amended_from`
- [ ] ไฟล์ JSON ถูก export โดย Frappe (Desk ใน developer mode) หรือถ้าแก้ด้วยมือ ได้ bump `modified`
- [ ] child table ไม่มี business logic แยก การคำนวณอยู่ที่ parent (ดู `maintenance_work_order_part.py`)

### 3.2 Controller

- [ ] กฎที่ "ต้องจริงเสมอ" อยู่ใน controller (`validate`, `before_submit`, `before_cancel`) ไม่ใช่ใน API หรือ JS
- [ ] ใช้ lifecycle hook ถูกจังหวะ: normalize ค่าที่ใช้เป็นชื่อเอกสารใน `before_insert` (ดู `Machine.before_insert`), กฎตอน submit ใน `before_submit`, side effect ใน `on_update` / `on_submit` / `on_cancel`
- [ ] ใช้ `has_value_changed()` / `get_doc_before_save()` แทนการ query ค่าเก่าเอง
- [ ] ถ้ามี status ใหม่ ได้อัปเดต `ALLOWED_TRANSITIONS` และ `STATUS_DOCSTATUS` แล้ว
- [ ] error ใช้ exception class ที่เจาะจง (`maintenance_management/exceptions.py`) และข้อความห่อด้วย `_()`
- [ ] เมื่อ controller ไปแก้เอกสารอื่น ใช้ method ของเอกสารนั้น (เช่น `Machine.record_completed_maintenance()`) ไม่ใช่ `frappe.db.set_value` ข้ามไปแก้

### 3.3 API และ Service

- [ ] API อยู่ใน `factory_training/api/` และบาง: แปลง input → เรียก service หนึ่งตัว → คืน dict รูปแบบคงที่ (`api/_responses.py`)
- [ ] ระบุ `methods=["POST"]` สำหรับการเปลี่ยนข้อมูล และ `["GET"]` สำหรับอ่าน
- [ ] มี type hints ทุก parameter (Frappe ใช้ตรวจชนิดข้อมูลให้)
- [ ] ไม่เขียน CRUD API ซ้ำกับ `/api/resource` หรือ `/api/v2/document`
- [ ] service ตรวจ permission **ก่อน** idempotent shortcut (ดู `_get_for_action`)
- [ ] การกระทำที่เขียนหลายครั้งใช้ `@atomic` และไม่มี `frappe.db.commit()`
- [ ] การสร้างเอกสารที่ห้ามซ้ำ มีทั้ง validation ใน controller และ lock (`for_update=True`) ใน service (ดู `create_work_order`)
- [ ] save field ก่อนเรียก `apply_workflow()` (เพราะ `apply_workflow()` โหลดเอกสารใหม่จาก DB) และส่ง Document ไม่ใช่ชื่อ

### 3.4 Permission และ Security

- [ ] Role Permission ใน DocType JSON ครบตาม matrix ใน `docs/PERMISSION_GUIDE.md`
- [ ] row-level rule มีครบทั้ง `has_permission` **และ** `permission_query_conditions`
- [ ] `has_permission` hook ตรวจจาก **ค่าใน DB** และ `return True` เมื่อกฎไม่เกี่ยว (ใน v16 ถ้า return `None` คือปฏิเสธ)
- [ ] `ignore_permissions=True` ใช้เฉพาะการกระทำของระบบ และมี comment อธิบาย
- [ ] SQL ไม่ต่อ string กับ input ใช้ Query Builder หรือ `frappe.db.escape()`
- [ ] Report ที่เปิดให้ role ที่มี row-level restriction ใช้ `frappe.qb.get_query(..., ignore_permissions=False)` ไม่ใช่ Query Report
- [ ] ไม่ส่ง field ที่ผู้ใช้ไม่ควรเห็นออกไปใน response

### 3.5 Hooks และ Background jobs

- [ ] ใช้ `doc_events` กับ DocType ของแอปอื่น ส่วน DocType ของเราเองใช้ controller
- [ ] `frappe.enqueue(..., enqueue_after_commit=True)` สำหรับงานที่เป็นผลของการบันทึก
- [ ] scheduler function ทำงานเบา และ enqueue งานหนักต่อพร้อม `job_id` + `deduplicate=True`
- [ ] job ทนต่อการรันซ้ำ (dedupe) และ log error ต่อรายการด้วย `frappe.log_error()` พร้อม savepoint ต่อรายการ
- [ ] ข้อมูลที่บอก "ใคร / เมื่อไร" ส่งเป็น argument ของ job ไม่ใช่อ่านจาก DB ตอนรัน

### 3.6 Query และ Report

- [ ] ไม่มี query ใน loop และ aggregate ทำใน DB
- [ ] ไม่ใช้ SQL function เป็น string ใน `fields` (v16 ไม่รับ)
- [ ] ช่วงวันที่บน Datetime ใช้ `datetime_range_filter()` หรือเทียบเท่า
- [ ] report มี roles ที่เหมาะสม และ filter ที่ required มี default

### 3.7 Tests

- [ ] test อยู่ถูกที่ (ระดับ DocType อยู่ใน folder ของ DocType, ระดับ flow อยู่ใน `maintenance_management/tests/`)
- [ ] ใช้ `MaintenanceTestCase` helpers และข้อมูลที่สร้างเองแบบไม่ซ้ำ (`unique()`)
- [ ] กรณีไม่มีสิทธิ์ทดสอบด้วย `with self.set_user(...)` ไม่ใช่ Administrator
- [ ] assert exception class ที่เจาะจง ไม่ใช่ `Exception`
- [ ] ไม่มี `frappe.db.commit()` และไม่มี `sleep()`
- [ ] งาน background ทดสอบด้วย `patch("frappe.enqueue")` + เรียก job function ตรง
- [ ] มี test ที่ **fail ถ้าลบโค้ดใหม่ออก** (ลองถามผู้เรียนว่า "ถ้าลบบรรทัดนี้ test ไหนแดง")

### 3.8 Frontend (Vue 3 + frappe-ui 1.2.0)

- [ ] CRUD มาตรฐานใช้ `useList` / `useDoc` / `useNewDoc` (REST v2) ส่วนการกระทำทางธุรกิจใช้ `call()` ไปที่ API ใน `factory_training/api/`
- [ ] มี loading, error และ empty state
- [ ] validation ใน form มีไว้เพื่อ UX เท่านั้น server ต้องตรวจซ้ำเสมอ
- [ ] ไม่สร้าง axios client เอง และไม่ hard-code CSRF token
- [ ] `npm run typecheck` และ `npm run build` ผ่าน
- [ ] business action ใหม่เพิ่มใน `frontend/src/api/maintenance.ts` (ที่เดียวที่มี dotted path ของ API) ไม่ใช่เรียก `call('factory_training.api...')` กระจายไปทุกหน้า

### 3.9 Git และ PR

- [ ] branch name ตามแบบ `feature/...` หรือ `fix/...`
- [ ] commit เล็ก ข้อความบอก "ทำอะไร และทำไม"
- [ ] PR description ครบตาม template (อะไร, ทำไม, ทดสอบอย่างไร, screenshot ถ้ามี UI)
- [ ] ไม่มีไฟล์ที่ไม่เกี่ยว (`node_modules`, build output, `site_config.json`, ไฟล์ debug)

---

## 4. ตัวอย่าง comment ที่ดี (ใช้โค้ดจริงจากโปรเจกต์)

หลักการเขียน comment มี 4 ข้อ: **(1) บอกปัญหา (2) บอกผลกระทบ (3) ชี้ตัวอย่างที่ดีในโปรเจกต์ (4) ถามแทนสั่ง เมื่อเป็นไปได้**

### 4.1 Permission hook ตรวจจากค่าใน memory — `blocker:`

โค้ดของผู้เรียน (EX08)

```python
def has_history_permission(doc, ptype=None, user=None, debug=False):
    return doc.assigned_technician == frappe.session.user
```

❌ comment ที่ไม่ดี
> ผิด ไปใช้ get_db_value

✅ comment ที่ดี
> **blocker:** hook นี้ตัดสินจาก `doc.assigned_technician` ซึ่งเป็นค่าใน memory เวลา Desk กด Save (`frappe.desk.form.save.savedocs`) Frappe สร้าง doc จาก JSON ที่ browser ส่งมา **ก่อน** แล้วจึงเรียก hook นี้ technician คนอื่นจึงส่งชื่อตัวเองมาเพื่อแก้งานที่ไม่ใช่ของเขาได้
> ลองดูวิธีที่ baseline แก้ปัญหาเดียวกันใน `maintenance_management/permissions.py` (`has_work_order_permission`) และ regression test `test_technician_cannot_take_over_a_work_order_by_sending_their_own_name`
> ช่วยเพิ่ม test แบบเดียวกันสำหรับ hook ของคุณด้วย test นั้นควร fail กับโค้ดปัจจุบัน

### 4.2 Commit ใน service — `blocker:`

```python
for name in work_orders:
    assign_technician(name, technician)
    frappe.db.commit()
```

> **blocker:** `frappe.db.commit()` ตรงนี้ทำให้ถ้ารายการที่ 3 พัง รายการ 1–2 ถูกบันทึกถาวรไปแล้ว ขณะที่ caller ได้ exception กลับไป จึงไม่รู้ว่าอะไรสำเร็จบ้าง และ test ก็ rollback ข้อมูลไม่ได้
> โจทย์ EX16 ต้องการผลลัพธ์ "ต่อรายการ" ลองดูว่า `jobs/maintenance_reminders.py` ใช้ `frappe.db.savepoint()` กับ `frappe.db.rollback(save_point=...)` ต่อเครื่องจักรอย่างไร แล้วคืน dict ที่บอกว่ารายการไหนสำเร็จหรือล้มเหลว
> **question:** ถ้าผู้ใช้ส่ง work order ซ้ำสองชื่อใน list เดียวกัน ควรได้ผลอย่างไร

### 4.3 กฎอยู่ใน API แทน controller — `major:`

```python
@frappe.whitelist(methods=["POST"])
def complete_maintenance(work_order, findings, solution, labor_hours, checklist_done: bool):
    if not checklist_done:
        frappe.throw("Checklist not complete")
    ...
```

> **major:** กฎ "ต้องทำ checklist ครบก่อนปิดงาน" ตอนนี้ทำงานเฉพาะเมื่อเรียก API ตัวนี้ ถ้า manager กดปุ่ม **Complete** ใน Desk (Workflow action) กฎนี้จะไม่ทำงานเลย
> ใน baseline กฎการปิดงานอยู่ที่ `MaintenanceWorkOrder.validate_completion_requirements()` ซึ่งถูกเรียกจาก `before_submit()` จึงครอบทุกช่องทาง ลองย้ายกฎไปที่นั่น แล้วตัด parameter `checklist_done` ทิ้ง เพราะ server ควรนับจากข้อมูลจริง ไม่ใช่เชื่อ flag จาก client

### 4.4 N+1 query — `major:`

```python
rows = []
for part in frappe.get_all("Spare Part", pluck="name"):
    qty = frappe.db.get_value("Maintenance Work Order Part", {"spare_part": part}, "sum(quantity)")
    rows.append({"spare_part": part, "qty": qty})
```

> **major:** ตรงนี้ query 1 ครั้งต่ออะไหล่ ถ้ามี 2,000 รายการจะเป็น 2,001 queries (และ v16 ไม่รับ `"sum(quantity)"` เป็น string ด้วย)
> ลองเขียนเป็น query เดียวที่ `GROUP BY spare_part` แบบ `get_cost_by_machine()` ใน `queries/maintenance_queries.py` แล้วพิสูจน์ด้วย `self.assertQueryCount()` แบบ `test_machine_history_does_not_run_one_query_per_work_order`

### 4.5 ไม่ save ก่อน `apply_workflow()` — `blocker:` (พฤติกรรมผิด)

```python
doc = frappe.get_doc("Maintenance Request", name)
doc.review_comment = reason
apply_workflow(doc, "Request More Info")
```

> **blocker:** `apply_workflow()` เรียก `doc.load_from_db()` ข้างใน ทำให้ `review_comment` ที่เพิ่งตั้งหายไป แล้ว controller จะ throw เพราะไม่มี comment หรือแย่กว่านั้นคือผ่านไปโดยไม่มี comment
> baseline มี helper `_save_field_if_given()` ใน `services/maintenance_service.py` สำหรับเรื่องนี้ ลองดู comment ในนั้น

### 4.6 Praise ที่ดี

> **praise:** ดีมากที่ใช้ `has_value_changed("planned_start_date")` เพื่อตรวจ overlap เฉพาะตอนวันที่เปลี่ยน ทำให้ save ปกติไม่ต้อง query เพิ่ม และ test `test_editing_unrelated_field_does_not_recheck` พิสูจน์ได้ชัดเจน

praise ต้อง **เจาะจง** เพื่อให้ผู้เรียนรู้ว่าพฤติกรรมไหนควรทำซ้ำ "LGTM ดีมาก" ไม่ได้สอนอะไร

---

## 5. Coach แทนการเขียนให้

| แทนที่จะ… | ให้… |
|---|---|
| เขียนโค้ดที่ถูกใน comment | ชี้ไปที่ไฟล์และ function ในโปรเจกต์ที่แก้ปัญหาแบบเดียวกัน |
| บอกว่า "ใช้ X" | ถามว่า "ถ้า Y เกิดขึ้น โค้ดนี้จะทำอย่างไร" ให้ผู้เรียนค้นพบเอง |
| แก้ branch ของผู้เรียนเอง | ให้ผู้เรียน push แก้เอง แล้ว review รอบใหม่ |
| รีวิวทุกบรรทัดในรอบแรก | เลือกปัญหาใหญ่ก่อน รอบถัดไปค่อยลงรายละเอียด |
| Approve เพราะใกล้ deadline | Approve พร้อมเปิด issue สำหรับ `major:` ที่ตกลงกันว่าตามแก้ แต่ห้ามทำกับ `blocker:` |

**ข้อยกเว้น:** ถ้าเป็นปัญหาที่ผู้เรียนไม่มีทางรู้เอง (เช่น quirk ของ Frappe Manager หรือ bug ของ framework) ให้บอกตรง ๆ พร้อมลิงก์ไปที่ source ของ Frappe

### เมื่อผู้เรียนเห็นต่าง

ถ้าผู้เรียนให้เหตุผลว่าทำไมวิธีของเขาดีกว่า และเหตุผลนั้นตอบคำถาม 6 ข้อใน [EXERCISE_SOLUTIONS.md §5](EXERCISE_SOLUTIONS.md#5-เมื่อผู้เรียนใช้วิธีต่างจากเฉลย) ได้ ให้ยอมรับและชมการให้เหตุผล การแย้งอย่างมีหลักฐานเป็นทักษะที่เราต้องการ

---

## 6. เกณฑ์ Approve

Approve ได้เมื่อ **ครบทุกข้อ**

1. automated checks ผ่าน (migrate, baseline suite, exercise test, ruff)
2. ไม่มี `blocker:` ค้าง
3. `major:` ทุกข้อแก้แล้ว หรือมี issue ตามแก้ที่ผู้สอนเห็นชอบ
4. ผู้เรียนตอบ `question:` ครบ
5. PR description อัปเดตตามสิ่งที่เปลี่ยนจริง

หลัง approve ให้บันทึกหลักฐานลงในช่องที่เกี่ยวข้องของ [EVALUATION_RUBRIC.md](EVALUATION_RUBRIC.md) ทันที (เช่น "EX08: hook ตรวจจากค่าใน memory ตอนแรก แก้ได้เองหลังได้ hint 1 ครั้ง")
บันทึกแบบนี้มีค่ากว่าการให้คะแนนจากความจำตอนท้ายหลักสูตร

---

## 7. เวลาที่ควรใช้

| ประเภท PR | เวลารีวิวโดยประมาณ |
|---|---|
| Beginner exercise (EX01–EX05) | 15–20 นาที |
| Intermediate (EX06–EX13, EX21–EX22) | 20–40 นาที |
| Advanced (EX14–EX20) | 40–60 นาที |
| Capstone / Final Exam | 2–3 ชั่วโมง (ดู [final_exam/GRADING_GUIDE.md](final_exam/GRADING_GUIDE.md)) |

ถ้าใช้เวลานานกว่านี้มาก มักเป็นสัญญาณว่า PR ใหญ่เกินไป หรือผู้เรียนต้องการ pair session มากกว่า review
