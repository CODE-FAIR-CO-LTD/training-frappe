# Exercise Solutions — ดัชนีเฉลยแบบฝึกหัดและวิธีตรวจงาน

> **สำหรับผู้สอนเท่านั้น** เอกสารนี้ไม่มีโค้ดเฉลยฉบับเต็ม โค้ดเฉลยอยู่ใน `instructor/solutions/exNN/`
> โจทย์ที่ผู้เรียนเห็นอยู่ใน [`docs/exercises/practice/`](../docs/exercises/practice/README.md)

เอกสารนี้มี 4 ส่วน

1. [ตารางแบบฝึกหัดทั้ง 22 ข้อ](#1-ตารางแบบฝึกหัด) พร้อมลิงก์เฉลย
2. [วิธีตรวจงานผู้เรียน](#2-วิธีตรวจงานผู้เรียน) แบบเป็นขั้นตอน
3. [วิธี apply reference solution](#3-วิธี-apply-reference-solution-เพื่อสาธิต) เพื่อสาธิตในห้องเรียน
4. [หลักของคำตอบที่ถูก และคำตอบผิดที่พบบ่อย](#4-หลักของคำตอบที่ถูก) พร้อมเหตุผล

---

## 1. ตารางแบบฝึกหัด

คอลัมน์ "ตรวจอัตโนมัติ" หมายถึงมี exercise test ใน `factory_training/exercises/tests/` ที่จะ **fail บน baseline** และ **pass เมื่อทำเสร็จ**
ข้อที่เป็น "review" ต้องตรวจด้วยคนตาม [CODE_REVIEW_GUIDE.md](CODE_REVIEW_GUIDE.md)

| ID | ระดับ | บท | โจทย์ | ตรวจอัตโนมัติ (module) | เฉลย |
|---|---|---|---|---|---|
| EX01 | Beginner | 01 | Environment setup, install app, sample data, Desk + `bench console` | review (checklist) | [ex01](solutions/ex01/SOLUTION.md) |
| EX02 | Beginner | 02 | `Machine.warranty_expiry_date` + validation | `test_ex02_machine_warranty` | [ex02](solutions/ex02/SOLUTION.md) |
| EX03 | Beginner | 02 | DocType ใหม่ "Machine Downtime Log" | `test_ex03_machine_downtime_log` | [ex03](solutions/ex03/SOLUTION.md) |
| EX04 | Beginner | 03 | `Machine Category.default_technician` เป็นค่า default ของ work order | `test_ex04_category_default_technician` | [ex04](solutions/ex04/SOLUTION.md) |
| EX05 | Beginner | 02 | Child table "Maintenance Checklist Item" บน work order | `test_ex05_work_order_checklist` | [ex05](solutions/ex05/SOLUTION.md) |
| EX06 | Intermediate | 03 | SLA `due_date` ตาม priority | `test_ex06_request_sla` | [ex06](solutions/ex06/SOLUTION.md) |
| EX07 | Intermediate | 05 | GET API `get_machine_history` + pagination | `test_ex07_machine_history_api` | [ex07](solutions/ex07/SOLUTION.md) |
| EX08 | Intermediate | 06 | Permission checks ของ EX07 + unauthorized tests | `test_ex08_api_permissions` | [ex08](solutions/ex08/SOLUTION.md) |
| EX09 | Intermediate | 07 | `reassign_technician` (service + API) | `test_ex09_reassign_technician` | [ex09](solutions/ex09/SOLUTION.md) |
| EX10 | Intermediate | 07 | Overtime labor cost | `test_ex10_overtime_cost` | [ex10](solutions/ex10/SOLUTION.md) |
| EX11 | Intermediate | 08 | Workflow transition "Request More Info" (Open → Draft) | `test_ex11_request_more_info` | [ex11](solutions/ex11/SOLUTION.md) |
| EX12 | Intermediate | 11 | Script Report "Spare Part Usage" | `test_ex12_spare_part_usage_report` | [ex12](solutions/ex12/SOLUTION.md) |
| EX13 | Intermediate | 10 | `Machine.total_maintenance_cost` ผ่าน background job | `test_ex13_machine_total_cost` | [ex13](solutions/ex13/SOLUTION.md) |
| EX14 | Advanced | 07 | ห้ามมี work order ที่ช่วงวันวางแผนทับกัน | `test_ex14_overlapping_work_orders` | [ex14](solutions/ex14/SOLUTION.md) |
| EX15 | Advanced | 05 | Idempotent `cancel_work_order` API | `test_ex15_cancel_work_order` | [ex15](solutions/ex15/SOLUTION.md) |
| EX16 | Advanced | 07 | `bulk_assign_technician` + savepoint ต่อรายการ | `test_ex16_bulk_assign` | [ex16](solutions/ex16/SOLUTION.md) |
| EX17 | Advanced | 11 | Optimize `ex17_slow_query.py` (N+1) | `test_ex17_optimize_query` | [ex17](solutions/ex17/SOLUTION.md) |
| EX18 | Advanced | 10 | Weekly overdue work order notifications | `test_ex18_overdue_notifications` | [ex18](solutions/ex18/SOLUTION.md) |
| EX19 | Advanced | 11 | เขียน integration tests จาก spec | review (ใช้ buggy variants) | [ex19](solutions/ex19/SOLUTION.md) |
| EX20 | Advanced | 12 | "Preventive Maintenance Plan" end-to-end | `test_ex20_preventive_plan` | [ex20](solutions/ex20/SOLUTION.md) |
| EX21 | Intermediate | 09 | Vue page "My Work Orders" (`useList` filters + load more) ([โจทย์](../docs/exercises/practice/ex21-vue-my-work-orders-page.md)) | review + `npm run typecheck` / `npm run build` | [ex21](solutions/ex21/SOLUTION.md) |
| EX22 | Intermediate | 09 | Vue หน้า Maintenance Request detail (`/requests/:name`) + review actions ผ่าน `call()` + component `ReviewPanel` ([โจทย์](../docs/exercises/practice/ex22-vue-request-detail-page.md)) | review + `npm run typecheck` / `npm run build` | [ex22](solutions/ex22/SOLUTION.md) |

แต่ละ `solutions/exNN/` มีโครงสร้างดังนี้

```text
instructor/solutions/exNN/
├── SOLUTION.md        # อธิบายเฉลย: ทำไมถูก, ทางเลือกอื่น, คำตอบผิดเฉพาะข้อนี้
└── files/             # ไฟล์ฉบับเต็ม (path เดียวกับใน repo) ที่ copy ทับ baseline แล้วได้คำตอบของข้อนั้น
    └── factory_training/...
```

> ไฟล์ใน `files/` ทำขึ้นจาก **baseline + ข้อนั้นข้อเดียว** ห้าม apply หลายข้อซ้อนกัน เพราะหลายข้อแก้ไฟล์เดียวกัน
> (เช่น EX09, EX10, EX14 แก้ `maintenance_work_order.py` หรือ `maintenance_service.py` ทั้งคู่)

---

## 2. วิธีตรวจงานผู้เรียน

ตรวจบน **test site** (`ft-test.localhost`) เสมอ ไม่ใช่บน dev site ที่มี sample data
ถ้าใช้ Frappe Manager ให้เข้า shell ของ bench ก่อน

```bash
fm shell factory-training.localhost     # หรือ: docker exec -it fm__factory-training_localhost__frappe bash
cd /workspace/frappe-bench
```

### ขั้นที่ 1 — ดึง branch ของผู้เรียน

```bash
cd apps/factory_training
git fetch origin
git switch feature/<branch-ของผู้เรียน>
cd ../..
```

### ขั้นที่ 2 — ทำให้ schema และ process ใช้โค้ดใหม่

```bash
bench --site ft-test.localhost migrate     # สร้าง/แก้ตารางของ DocType และ field ใหม่, import fixtures
bench restart                              # หรือใน FM: docker restart fm__factory-training_localhost__short-worker \
                                           #   fm__factory-training_localhost__long-worker fm__factory-training_localhost__schedule
```

ทำไมต้อง restart: worker ที่เปิดอยู่ก่อนเปลี่ยนโค้ดจะยังใช้โค้ดเก่า และ job จะ fail ด้วย `ModuleNotFoundError` หรือ behavior เก่า (เราเจอปัญหานี้จริงตอนสร้างแอป)

> ถ้าผู้เรียนแก้ไฟล์ JSON ด้วยมือแต่ `migrate` แล้วไม่เห็นผล ให้ตรวจว่าได้แก้ค่า `modified` ใน JSON หรือยัง
> `bench migrate` import ไฟล์ JSON ใหม่ก็ต่อเมื่อ `modified` เปลี่ยน นี่เป็นจุดที่ควร comment ใน review

### ขั้นที่ 3 — Baseline suite ต้องผ่านทั้งหมด

```bash
bench --site ft-test.localhost run-tests --app factory_training
```

- ผลที่คาดหวังคือ `OK` (baseline มี 132 tests และ exercise tests จะแสดงเป็น skipped)
- ถ้า baseline test พัง แปลว่างานของผู้เรียน **ทำให้ฟีเจอร์เดิมเสีย** (regression) ถือว่ายังไม่ผ่าน แม้ exercise test จะผ่านแล้วก็ตาม

### ขั้นที่ 4 — Exercise test ของข้อนั้นต้องผ่าน

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
bench --site ft-test.localhost set-config enable_exercise_tests 0    # ปิดกลับเสมอ
```

หรือเปิดเฉพาะครั้งเดียวด้วย environment variable

```bash
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
```

### ขั้นที่ 5 — Lint

```bash
cd apps/factory_training && ruff check factory_training && ruff format --check factory_training
```

### ขั้นที่ 6 — Code review

ใช้ลำดับใน [CODE_REVIEW_GUIDE.md](CODE_REVIEW_GUIDE.md) ได้แก่ correctness → security/permissions → data integrity/transactions → framework-first → tests → readability

**ห้ามให้ผ่านเพียงเพราะ test ผ่าน** exercise test ตรวจ behavior หลักได้ แต่ตรวจไม่ได้ทุกช่องโหว่ เช่น
ผู้เรียนอาจทำให้ test ผ่านด้วย `ignore_permissions=True` ซึ่งเปิดช่องโหว่ด้านสิทธิ์ ตัวอย่างอยู่ในหัวข้อ 4

### ขั้นที่ 7 — คืนสภาพ test site

```bash
cd apps/factory_training && git switch main && cd ../..
bench --site ft-test.localhost migrate        # ลบ DocType ที่ไม่มีไฟล์ JSON แล้ว (orphan) ออก
bench restart
```

### ตารางสรุปผลตรวจ (copy ไปใช้ใน PR comment ได้)

```markdown
| ขั้น | ผล | หมายเหตุ |
|---|---|---|
| migrate ผ่าน | ✅/❌ | |
| Baseline suite (132 tests) | ✅/❌ | |
| Exercise test EXnn | ✅/❌ | |
| ruff check / format | ✅/❌ | |
| Review: security & permissions | ✅/⚠️/❌ | |
| Review: transactions & data integrity | ✅/⚠️/❌ | |
| Review: framework-first | ✅/⚠️/❌ | |
| Review: tests ที่ผู้เรียนเขียนเพิ่ม | ✅/⚠️/❌ | |
```

---

## 3. วิธี apply reference solution เพื่อสาธิต

ใช้ตอนสอนในห้อง (เช่น เฉลยหลังทุกคนส่งงาน) หรือตอนผู้สอนต้องตรวจว่า exercise test ยังทำงานกับ Frappe เวอร์ชันใหม่

```bash
cd /workspace/frappe-bench/apps/factory_training
git status                                   # ต้องสะอาด (ไม่มีงานค้าง) ก่อนเริ่ม
git switch -c demo/ex02-solution main        # แยก branch สาธิต ห้ามทำบน main

cp -R instructor/solutions/ex02/files/. .    # copy ไฟล์เฉลยทับ baseline (path ใน files/ ตรงกับ repo)
git status                                   # ดูว่าไฟล์ไหนเปลี่ยน ใช้เปิด diff ประกอบการสอน
git diff

cd ../..
bench --site ft-test.localhost migrate && bench restart
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
bench --site ft-test.localhost set-config enable_exercise_tests 0
```

คืนสภาพหลังสาธิต

```bash
cd apps/factory_training
git restore . && git clean -fd               # ลบเฉพาะไฟล์ที่ copy เข้ามาใน branch สาธิต (ตรวจ git status ก่อนรัน!)
git switch main && git branch -D demo/ex02-solution
cd ../.. && bench --site ft-test.localhost migrate && bench restart
```

> `git clean -fd` ลบไฟล์ที่ไม่อยู่ใน git อย่างถาวร ให้รัน `git clean -nd` (dry run) ก่อนทุกครั้ง

**เคล็ดลับการสอน** ให้เปิด `git diff` ของเฉลยบนจอ แล้วถามผู้เรียนว่าบรรทัดไหนสำคัญที่สุดและทำไม
ดีกว่าการอ่านโค้ดเฉลยให้ฟังทีละบรรทัด

---

## 4. หลักของคำตอบที่ถูก

คำตอบที่ "ถูก" ในโปรเจกต์นี้ ไม่ได้หมายถึงแค่ test ผ่าน แต่ต้องผ่านหลัก 8 ข้อนี้ ซึ่งตรงกับ Engineering Rules ของโครงการ

1. **Framework first** ใช้สิ่งที่ Frappe มีให้ก่อน (`reqd`, `unique`, `non_negative`, `fetch_from`, naming series, Workflow, Role Permission, permlevel) แล้วเขียน Python เฉพาะกฎที่ประกาศเป็น metadata ไม่ได้
2. **กฎธุรกิจอยู่ฝั่ง server** และต้องอยู่ในจุดที่ทุกช่องทางผ่าน (controller) ไม่ใช่เฉพาะใน API หรือ form script
3. **API บาง (thin)** ทำแค่รับ input ตรวจรูปแบบ เรียก service หนึ่งตัว แล้วคืน response รูปแบบคงที่
4. **ตรวจสิทธิ์อย่างชัดเจน** และตรวจจาก **ค่าใน DB** ไม่ใช่ค่าที่ client ส่งมา
5. **Transaction ถูกต้อง** ไม่ `commit()` ใน service ใช้ savepoint (`@atomic`) เมื่อการกระทำเดียวเขียนหลายครั้ง
6. **Idempotent** การกระทำที่เปลี่ยนสถานะ ถ้าเรียกซ้ำต้องไม่ทำงานซ้ำ
7. **Query มีประสิทธิภาพ** ไม่มี query ใน loop (N+1) aggregate ใน DB และใช้ Query Builder หรือ ORM แทน SQL string
8. **มี test** ครอบ happy path, กรณีผิดกฎ และกรณีไม่มีสิทธิ์ โดยรันในนามผู้ใช้จริง ไม่ใช่ Administrator

### 4.1 คำตอบผิดที่พบบ่อย (catalogue)

แต่ละข้อมี "อาการ" ที่เห็นใน PR, ตัวอย่างโค้ดผิด (แบบสั้น), เหตุผลว่าทำไมผิด และข้อที่มักเจอ

#### W1 — ใส่กฎไว้เฉพาะใน frontend (Desk JS / Vue)
มักเจอใน EX05, EX06, EX21, EX22

```javascript
// ❌ maintenance_work_order.js
before_workflow_action(frm) {
  if (frm.doc.checklist.some(r => r.is_mandatory && !r.is_done)) {
    frappe.throw("Checklist not done");
  }
}
```
**ทำไมผิด:** ใครก็เรียก `/api/method/factory_training.api.maintenance_work_order.complete_maintenance` หรือ `POST /api/v2/document/...` ได้โดยไม่ผ่าน form script เลย
กฎต้องอยู่ใน controller เช่นใน `before_submit()` ส่วน JS ใช้เพื่อ UX อย่างเดียว ดูตัวอย่างดีใน `maintenance_work_order.js` ที่เขียน comment ไว้ว่า "form scripts improve the user experience; they never enforce business rules"

#### W2 — ใช้ `frappe.db.set_value()` / `doc.db_set()` เปลี่ยนข้อมูลธุรกิจ
มักเจอใน EX09, EX11, EX13, EX15

```python
# ❌ เปลี่ยน status ตรงใน DB
frappe.db.set_value("Maintenance Work Order", name, "status", "Cancelled")
```
**ทำไมผิด:** `set_value` ไม่เรียก `validate()`, ไม่ผ่าน workflow, ไม่ตรวจ permission, ไม่สร้าง Version (audit trail) และไม่เปลี่ยน `docstatus`
ผลคือ status เป็น "Cancelled" แต่ `docstatus` ยังเป็น 1 ซึ่งขัดกับ `STATUS_DOCSTATUS` ใน controller
**ข้อยกเว้นที่ยอมรับได้:** ค่า "สรุป" ที่คำนวณซ้ำได้ (denormalized) เช่น `Machine.total_maintenance_cost` ใน EX13 ที่ background job คำนวณจากข้อมูลจริงทุกครั้ง แต่ต้องมี comment อธิบายเหตุผล และค่านั้นต้องไม่ใช่สิ่งที่ผู้ใช้แก้ได้

#### W3 — `frappe.db.commit()` ใน service หรือ controller
มักเจอใน EX09, EX15, EX16

```python
# ❌
for wo in work_orders:
    assign_technician(wo, technician)
    frappe.db.commit()   # "กันพัง"
```
**ทำไมผิด:** Frappe เป็นเจ้าของ transaction โดย commit ให้เมื่อ request สำเร็จ และ rollback เมื่อมี exception ถ้า commit กลางทาง แล้วรายการถัดไปพัง ข้อมูลครึ่งหนึ่งจะถูกบันทึกถาวร test ก็ rollback ไม่ได้ ข้อมูลทดสอบจะค้างใน DB
**วิธีที่ถูก (EX16):** ใช้ savepoint ต่อรายการ (`frappe.db.savepoint()` / `frappe.db.rollback(save_point=...)`) แล้วคืนผลแยกรายการ ดูหลักการใน `atomic()` ของ `maintenance_service.py`
**ที่เดียวที่ commit ได้:** entry point ที่ Frappe ไม่ commit ให้ เช่นคำสั่ง `bench execute` (`setup/sample_data.py`)

#### W4 — `ignore_permissions=True` ทั้งก้อน เพื่อให้ "มันทำงาน"
มักเจอใน EX07, EX08, EX09, EX20

```python
# ❌ ผู้เรียนเจอ PermissionError แล้วแก้แบบนี้
doc = frappe.get_doc("Maintenance Work Order", name)
doc.assigned_technician = technician
doc.save(ignore_permissions=True)
```
**ทำไมผิด:** ทำให้ใครก็ได้ที่เรียก API นี้ได้ ทำการกระทำนี้ได้ ไม่ว่าจะมี role อะไร PermissionError ที่เห็นคือระบบกำลังบอกว่า "ผู้ใช้คนนี้ไม่ควรทำสิ่งนี้"
**ใช้ได้เมื่อ:** เป็นการกระทำ "ของระบบ" ที่เป็นผลต่อเนื่องจากการกระทำที่ผู้ใช้ได้รับอนุญาตแล้ว และต้องมี comment อธิบาย เช่น `Machine._save_as_system()` ที่อัปเดต machine หลัง technician ปิดงาน (technician ไม่ควรมีสิทธิ์แก้ Machine โดยตรง)

#### W5 — Query ใน loop (N+1)
มักเจอใน EX07, EX12, EX17, EX20

```python
# ❌ 1 query + 1 query ต่อ work order
for wo in frappe.get_all("Maintenance Work Order", filters={"machine": machine}):
    wo.parts = frappe.get_all("Maintenance Work Order Part", filters={"parent": wo.name}, fields=["*"])
```
**ทำไมผิด:** 100 work orders = 101 queries ช้าลงตามจำนวนข้อมูล และบน production ที่ DB อยู่คนละเครื่อง แต่ละ query มี network latency
**วิธีที่ถูก:** query parts ทั้งหมดครั้งเดียวด้วย `parent IN (...)` แล้ว group ใน Python (ดู `get_machine_history()`) หรือ aggregate ด้วย `GROUP BY` ใน DB (ดู `get_cost_by_machine()`)
**วิธีพิสูจน์:** ใช้ `self.assertQueryCount(n)` แบบใน `test_machine_history_does_not_run_one_query_per_work_order`

#### W6 — เชื่อค่าจาก client
มักเจอใน EX06, EX10, EX13, Final Exam

```python
# ❌ ใช้ due_date / unit_cost / overtime_multiplier ที่ client ส่งมา
def validate(self):
    if not self.due_date:
        self.due_date = add_days(self.request_date, SLA[self.priority])
```
**ทำไมผิด:** ผู้ใช้ส่ง `due_date` ที่ตัวเองต้องการมากับ POST ได้ (field ที่ `read_only` ใน DocType **ไม่ได้** ถูกป้องกันฝั่ง server) ค่าที่ระบบเป็นคนคำนวณ ต้องคำนวณทับทุกครั้ง
ตัวอย่างดีคือ `set_unit_costs_from_master()` ที่เขียนทับ `unit_cost` ของแถวใหม่จาก Spare Part เสมอ และ `set_requested_by()` ที่ไม่เชื่อ `requested_by` จาก operator

#### W7 — `has_permission` hook ตัดสินจากค่าใน memory
มักเจอใน EX08, EX20, Final Exam

```python
# ❌
def has_permission(doc, ptype=None, user=None, debug=False):
    return doc.assigned_technician == (user or frappe.session.user)
```
**ทำไมผิด:** Desk form save (`frappe.desk.form.save.savedocs`) และ `frappe.client.save` สร้าง document จาก JSON ของ browser **ก่อน** แล้วจึงตรวจสิทธิ์ technician จึงส่ง `assigned_technician = ตัวเอง` เพื่อแก้ work order ของคนอื่นได้ (Frappe จะ reset field permlevel 1 ทีหลัง แต่ field อื่นที่แก้ไปถูกบันทึกแล้ว)
**เราเจอช่องโหว่นี้จริงตอนสร้างแอป** ดูการแก้ใน `permissions.py` (`doc.get_db_value("assigned_technician")`) และ regression test `test_technician_cannot_take_over_a_work_order_by_sending_their_own_name`
อีกจุดที่พลาดบ่อย: ใน v16 hook ที่ **return `None` คือปฏิเสธ** ต้อง `return True` เมื่อกฎไม่เกี่ยว

#### W8 — ต่อ SQL ด้วย f-string
มักเจอใน EX12, EX17

```python
# ❌ SQL injection
frappe.db.sql(f"select name from `tabSpare Part` where part_name like '%{txt}%'")
```
**ทำไมผิด:** `txt = "x' or 1=1 -- "` จะอ่านได้ทุกแถว หรือแย่กว่านั้น
**วิธีที่ถูก:** Query Builder (`frappe.qb`) หรือ parameter `%(txt)s` กับ `frappe.db.sql(query, values)` ถ้าจำเป็นต้องประกอบ SQL จริง ๆ ให้ใช้ `frappe.db.escape()` แบบใน `work_order_query_conditions()`
และอย่าลืมว่า Frappe v16 ไม่รับ SQL function เป็น string ใน `fields` (เช่น `"sum(amount) as total"`) ต้องใช้ `{"SUM": "amount", "as": "total"}` หรือ `frappe.query_builder.functions.Sum`

#### W9 — ไม่ idempotent
มักเจอใน EX09, EX15, EX16, EX20, Final Exam

```python
# ❌ เรียกซ้ำแล้ว error หรือทำซ้ำ
@frappe.whitelist(methods=["POST"])
def cancel_work_order(work_order, reason):
    doc = frappe.get_doc("Maintenance Work Order", work_order)
    doc.cancellation_reason = reason
    doc.save()
    return apply_workflow(doc, "Cancel")    # ครั้งที่สอง: "Not a valid Workflow Action"
```
**ทำไมผิด:** ผู้ใช้กดปุ่มสองครั้ง หรือ network retry ทำให้ request ซ้ำเป็นเรื่องปกติ ครั้งที่สองควรคืนสถานะปัจจุบันพร้อม `"changed": false` ไม่ใช่ error (และต้องไม่สร้างข้อมูลซ้ำ เช่น EX20 ไม่สร้าง Preventive WO ซ้ำ)
**แต่ระวัง:** ตรวจ permission **ก่อน** ทาง idempotent shortcut เหมือนใน `_get_for_action()` ไม่อย่างนั้นผู้ไม่มีสิทธิ์จะได้ success response

#### W10 — เปลี่ยน status โดยไม่สนใจ docstatus / workflow
มักเจอใน EX11, EX15

```python
# ❌
doc.status = "Cancelled"
doc.save()
```
**ทำไมผิด:** `status` (สถานะงาน) กับ `docstatus` (สถานะการ submit: 0/1/2) เป็นคนละเรื่องกัน แต่ต้องสอดคล้องกัน controller ในโปรเจกต์นี้จะ throw `InvalidStatusTransitionError` ให้เอง แต่ผู้เรียนบางคนแก้โดยลบการตรวจนั้นทิ้ง ซึ่งผิดยิ่งกว่า
**วิธีที่ถูก:** ใช้ `apply_workflow()` (ซึ่งเลือก save/submit/cancel ตาม `doc_status` ของ state ถัดไป) และถ้ามีการเปลี่ยน transition ต้องแก้ **ทั้ง** workflow fixture **และ** `ALLOWED_TRANSITIONS` ใน controller
ระวังด้วยว่า `apply_workflow()` โหลดเอกสารใหม่จาก DB จึงต้อง save field อื่นก่อน และต้องส่ง Document ไม่ใช่ชื่อ string

#### W11 — แก้ Workflow ใน Desk แต่ไม่ export fixture
มักเจอใน EX11

**อาการ:** บนเครื่องผู้เรียนทำงานได้ แต่บนเครื่องผู้สอนหลัง `migrate` ไม่มี transition ใหม่ หรือทำงานได้ครั้งเดียวแล้วหายหลัง migrate
**ทำไมผิด:** Workflow ของแอปนี้ส่งมากับ `factory_training/fixtures/workflow.json` และ fixture ถูก import ใหม่ (ลบแล้ว insert) ทุกครั้งที่ migrate การแก้ใน Desk จึงถูกเขียนทับ ต้อง `bench --site <site> export-fixtures --app factory_training` แล้ว commit JSON

#### W12 — งาน background ผิดจังหวะ
มักเจอใน EX13, EX18

```python
# ❌ enqueue ก่อน commit
def on_submit(self):
    frappe.enqueue("...update_machine_total_cost", machine=self.machine)
```
**ทำไมผิด:** worker อาจรันก่อน transaction commit ทำให้เห็นข้อมูลเก่า หรือถ้า request rollback ทีหลัง job ก็ทำงานกับสิ่งที่ไม่เคยเกิดขึ้น ต้องใช้ `enqueue_after_commit=True`
**อีกแบบที่ผิด (EX18):** ทำงานหนักทั้งหมดใน scheduler function โดยตรง หรือไม่ dedupe ทำให้ผู้จัดการได้แจ้งเตือนซ้ำทุกสัปดาห์ ดูแบบที่ถูกใน `jobs/maintenance_reminders.py` (scheduler แค่หา แล้ว enqueue job เดียว พร้อม `job_id` + `deduplicate=True` และ notification มี `dedupe_on`)
**อีกแบบที่ผิด:** อ่าน `modified_by` ใน job เพื่อหาว่า "ใครทำ" ซึ่งไม่ถูก เพราะ job อ่าน DB ตอนที่รัน ไม่ใช่ตอนที่ enqueue ต้องส่งค่าเป็น argument (ดู `assigned_by` ใน `notify_technician_assignment`)

#### W13 — Test ที่รันเป็น Administrator หรือพึ่ง sample data
มักเจอใน EX19 และทุกข้อที่ผู้เรียนเขียน test เอง

```python
# ❌
def test_technician_cannot_cancel(self):
    wo = frappe.get_doc("Maintenance Work Order", "MWO-2026-00001")   # sample data!
    apply_workflow(wo, "Cancel")                                      # เป็น Administrator
```
**ทำไมผิด:** Administrator ข้ามการตรวจสิทธิ์เกือบทั้งหมด test ด้าน permission จึงผ่านเสมอแม้โค้ดมีช่องโหว่ ส่วน sample data ไม่มีบน `ft-test.localhost` และเปลี่ยนได้ตลอด
**วิธีที่ถูก:** สร้างข้อมูลเองใน test (helpers ใน `maintenance_management/tests/utils.py`) และใช้ `with self.set_user(self.technician):`

#### W14 — Test ที่ commit หรือ test งาน `enqueue_after_commit` แบบรอผล
```python
# ❌
service.approve_maintenance_request(name)
frappe.db.commit()                      # เพื่อให้ job รัน
time.sleep(3)
self.assertTrue(frappe.db.exists("Notification Log", ...))
```
**ทำไมผิด:** test ต้อง rollback ได้ (IntegrationTestCase rollback ตอนจบ class) และต้องไม่พึ่ง worker
**วิธีที่ถูก:** `unittest.mock.patch("frappe.enqueue")` เพื่อตรวจว่า enqueue ถูกเรียกด้วย argument ที่ถูก แล้วเรียก job function ตรง ๆ อีก test หนึ่ง (ดู `test_jobs.py`)

#### W15 — เปรียบเทียบวันที่ผิดชนิด หรือช่วงวันที่ผิด
มักเจอใน EX02, EX03, EX14, EX18

```python
# ❌ string เทียบกับ date / ลืมวันสุดท้ายของช่วง
if self.warranty_expiry_date < self.installation_date: ...          # str vs datetime.date ได้
filters={"actual_end_date": ["between", [from_date, to_date]]}      # ตัดข้อมูลวันสุดท้ายทิ้ง
```
**ทำไมผิด:** ค่าจาก API เป็น string ส่วนค่าจาก DB เป็น `date` / `datetime` ให้ใช้ `getdate()` / `get_datetime()` เสมอ
และ `between` บน Datetime column จะหยุดที่ `to_date 00:00:00` ให้ใช้ `datetime_range_filter()`
**EX14 โดยเฉพาะ:** เงื่อนไข overlap ที่ถูกคือ `start_a <= end_b AND start_b <= end_a` ผู้เรียนมักเช็กแค่ "วันเริ่มอยู่ในช่วง" ทำให้ช่วงที่ครอบทั้งหมดหลุด และมักลืมตัดตัวเอง (`name != self.name`) หรือลืมตัด work order ที่ Completed/Cancelled

#### W16 — Report ที่ไม่สนใจ permission
มักเจอใน EX12

**อาการ:** ทำ "Spare Part Usage" เป็น Query Report หรือ Script Report ที่ใช้ `frappe.qb.from_()` ตรง ๆ แล้วให้ role technician ใช้ได้
**ทำไมผิด:** technician จะเห็นการใช้อะไหล่ของทุกงาน ไม่ใช่แค่งานของตัวเอง Query Report และ `frappe.qb.from_()` ไม่ใส่ permission condition ให้ ต้องใช้ `frappe.qb.get_query(..., ignore_permissions=False)` หรือจำกัด role ของ report ให้เหลือเฉพาะคนที่เห็นได้ทั้งหมด

#### W17 — แก้ไฟล์ของ Frappe core หรือ "monkey patch" แทนการใช้ hook
**อาการ:** แก้ `apps/frappe/...` หรือแก้ `User` controller ตรง ๆ เพื่อให้ทำงานตามต้องการ
**ทำไมผิด:** หายเมื่อ `bench update` และกระทบทุกแอปใน bench ให้ใช้ `doc_events`, `override_whitelisted_methods`, `permission_query_conditions` ฯลฯ ใน `hooks.py` (ดู `events/user.py`)

---

## 5. เมื่อผู้เรียนใช้วิธีต่างจากเฉลย

ให้ถามคำถามเหล่านี้ ถ้าตอบได้ทุกข้อ ถือว่าเป็นคำตอบที่ถูก

1. ถ้าเปลี่ยนข้อมูลผ่าน Desk, ผ่าน REST API และผ่าน Data Import กฎนี้ยังทำงานไหม
2. ถ้าคนที่ไม่มีสิทธิ์เรียก endpoint นี้ตรง ๆ จะเกิดอะไรขึ้น
3. ถ้า request นี้ถูกส่งซ้ำสองครั้งพร้อมกัน จะเกิดอะไรขึ้น
4. ถ้าขั้นตอนที่สองล้มเหลว ข้อมูลจากขั้นตอนแรกจะค้างอยู่ไหม
5. ถ้ามีข้อมูล 10,000 แถว จะใช้กี่ query
6. test ตัวไหนพิสูจน์คำตอบของข้อ 1–4

---

## ผลการตรวจสอบ reference solutions (รันจริง 2026-11-30)

ตรวจด้วย [`tools/verify_exercise.sh`](tools/verify_exercise.sh) บน `ft-test.localhost` (Frappe 16.61.0):
แต่ละข้อ (1) mirror baseline → เปิด `enable_exercise_tests` → รัน exercise test **ต้อง FAIL**,
(2) คัดลอก `solutions/exNN/files/` ทับ → migrate (ถ้ามี JSON/hooks) → รันซ้ำ **ต้อง PASS**, (3) คืน baseline

| Ex | Test module | Baseline | Reference solution |
|---|---|---|---|
| EX02 | `test_ex02_machine_warranty` | FAILED (6 failures) | OK (6 tests) |
| EX03 | `test_ex03_machine_downtime_log` | FAILED (12) | OK (12) |
| EX04 | `test_ex04_category_default_technician` | FAILED (8) | OK (8) |
| EX05 | `test_ex05_work_order_checklist` | FAILED (6) | OK (6) |
| EX06 | `test_ex06_request_sla` | FAILED (7) | OK (7) |
| EX07 | `test_ex07_machine_history_api` | FAILED (9 errors) | OK (7) |
| EX08 | `test_ex08_api_permissions` | FAILED (6 errors) | OK (6) |
| EX09 | `test_ex09_reassign_technician` | FAILED (11) | OK (11) |
| EX10 | `test_ex10_overtime_cost` | FAILED (6) | OK (6) |
| EX11 | `test_ex11_request_more_info` | FAILED (9) | OK (9) |
| EX12 | `test_ex12_spare_part_usage_report` | FAILED (9 errors) | OK (9) |
| EX13 | `test_ex13_machine_total_cost` | FAILED (3 failures, 4 errors) | OK (8) |
| EX14 | `test_ex14_overlapping_work_orders` | FAILED (1 failure, 5 errors) | OK (11) |
| EX15 | `test_ex15_cancel_work_order` | FAILED (9 errors) | OK (9) |
| EX16 | `test_ex16_bulk_assign` | FAILED (10 errors) | OK (10) |
| EX17 | `test_ex17_optimize_query` | FAILED (2 failures — เฉพาะ query count; ผลลัพธ์ของ starter ถูกต้องโดยตั้งใจ) | OK (5) |
| EX18 | `test_ex18_overdue_notifications` | FAILED (1 failure, 5 errors) | OK (6) |
| EX19 | reference test `test_assign_technician` (mutation check) | baseline: OK (7) | bug_01–bug_05 ถูกจับได้ทั้ง 5 (FAILED ทุกตัว) |
| EX20 | `test_ex20_preventive_plan` | FAILED (1 failure, 13 errors) | OK (14) |
| EX21, EX22 | — (Vue) | — | ไฟล์ solution ทับสำเนา frontend → `vue-tsc --noEmit` และ `vite build` ผ่าน |
| EX01 | — (manual checklist) | — | — |

Baseline suite หลังการตรวจ: `Ran 282 tests ... OK (skipped=150)` = 132 baseline tests ผ่าน + 150 exercise tests ถูกข้ามตามค่า default

บทเรียนจากการตรวจ (นำไปสอนได้): รอบแรก EX12 และ EX17 ล้มแม้ใช้ reference solution เพราะ **test ใช้ข้อมูลร่วมกันระหว่าง test
ในคลาสเดียวกัน** (IntegrationTestCase rollback ทีละคลาส ไม่ใช่ทีละ test) — แก้โดยให้แต่ละ test สร้าง spare part / location ของตัวเอง
ถ้า test ของผู้เรียนผ่านหรือล้มขึ้นกับลำดับการรัน ให้ตรวจเรื่องนี้ก่อน

ถ้า baseline เปลี่ยนในอนาคต: รัน `python3 solutions/build_ex01_ex11.py` และ `python3 solutions/regenerate_solution_files.py`
เพื่อสร้างไฟล์ solution ใหม่จาก baseline ปัจจุบัน แล้วรัน `tools/verify_exercise.sh` ซ้ำทุกข้อ
