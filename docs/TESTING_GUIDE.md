# Testing Guide — การทดสอบอัตโนมัติด้วย Frappe Testing Framework

> โค้ดที่ไม่มี test คือโค้ดที่เราแค่ *หวัง* ว่าทำงาน
> test ในโปรเจกต์นี้เคยจับช่องโหว่ด้านความปลอดภัยจริงมาแล้ว (หัวข้อ 11) — ไม่ใช่แค่พิธีกรรม

สารบัญ

- [1. ทำไมต้องเขียน test และเขียนอะไร](#1-ทำไมต้องเขียน-test-และเขียนอะไร)
- [2. Frappe v16 Testing Framework](#2-frappe-v16-testing-framework)
- [3. Test site แยกต่างหาก](#3-test-site-แยกต่างหาก)
- [4. คำสั่งรัน test](#4-คำสั่งรัน-test)
- [5. อ่านผลลัพธ์และ debug เมื่อ test พัง](#5-อ่านผลลัพธ์และ-debug-เมื่อ-test-พัง)
- [6. แผนที่ test suite ของโปรเจกต์](#6-แผนที่-test-suite-ของโปรเจกต์)
- [7. Controlled test data: MaintenanceTestCase](#7-controlled-test-data-maintenancetestcase)
- [8. เทคนิคการทดสอบที่ใช้ในโปรเจกต์](#8-เทคนิคการทดสอบที่ใช้ในโปรเจกต์)
- [9. Exercise tests](#9-exercise-tests)
- [10. Template สำหรับ test ใหม่](#10-template-สำหรับ-test-ใหม่)
- [11. พิสูจน์ว่า test จับบั๊กได้จริง](#11-พิสูจน์ว่า-test-จับบั๊กได้จริง)
- [12. Gotchas](#12-gotchas)
- [13. ตัวอย่าง CI (GitHub Actions)](#13-ตัวอย่าง-ci-github-actions)

---

## 1. ทำไมต้องเขียน test และเขียนอะไร

ระบบ ERP มีกฎธุรกิจจำนวนมากที่ “ดูไม่ออก” จากหน้าจอ เช่น *ช่างห้ามแก้งานของช่างคนอื่น*, *complete แล้วต้นทุนต้องล็อก*, *กด approve 2 ครั้งต้องไม่เกิดผลซ้ำ* — ถ้าไม่มี test กฎเหล่านี้จะพังเงียบ ๆ เมื่อมีคนแก้โค้ดส่วนอื่น

สิ่งที่โปรเจกต์นี้ทดสอบ (ตามลำดับความสำคัญ):

| ประเภท | ตัวอย่าง | ทำไมสำคัญ |
|---|---|---|
| Validation ของ DocType | machine_code ซ้ำ, วันที่อนาคต, quantity = 0 | ข้อมูลผิดเข้า DB แล้วแก้ยาก |
| Business rule / ต้นทุน | labor + parts, ราคาอะไหล่จาก master | เงิน |
| Workflow / lifecycle | ข้ามขั้นไม่ได้, docstatus ตรงกับ status | ความถูกต้องของกระบวนการ |
| Permission / unauthorized access | operator approve ไม่ได้, ช่างเห็นเฉพาะงานตัวเอง | ความปลอดภัย |
| Duplicate / idempotency / concurrency | create_work_order ซ้ำได้งานเดิม | double click, network retry |
| Transaction rollback | complete ล้มแล้วไม่เหลือข้อมูลครึ่ง ๆ | ความสมบูรณ์ของข้อมูล |
| API contract | key ของ response, HTTP method, type hint | client (Vue, Postman) พึ่งพา |
| Jobs / hooks / reports | scheduler, doc_events, query report | โค้ดที่ไม่มีใครกดเรียกเอง |

---

## 2. Frappe v16 Testing Framework

Frappe ใช้ `unittest` ของ Python และเพิ่ม base class ไว้ใน `frappe/tests/classes/`:

| Class | ใช้เมื่อ | ทำอะไรให้ |
|---|---|---|
| `frappe.tests.UnitTestCase` | ทดสอบ logic ที่ไม่ต้องใช้ DB (pure function) | `set_user` เป็น Administrator, helper assertions (`assertDocumentEqual`, `assertQueryEqual`, `assertSequenceSubset`), context managers |
| `frappe.tests.IntegrationTestCase` | ทดสอบที่ต้องใช้ DB / document / permission (เกือบทุก test ของเรา) | ทุกอย่างของ UnitTestCase + เชื่อมต่อ site, สร้าง test records, **rollback ทั้ง class ตอนจบ**, `assertQueryCount`, `assertRowsRead`, `primary_connection` / `secondary_connection` |

> `FrappeTestCase` แบบเก่า (v14/v15) ถูกแทนด้วย 2 class นี้ใน v16

### 2.1 Transaction model — สำคัญมาก

ดู `IntegrationTestCase.setUpClass()` ใน `frappe/tests/classes/integration_test_case.py`:

```mermaid
sequenceDiagram
    participant R as Test runner
    participant C as TestClass
    participant DB as Database
    R->>C: setUpClass()
    C->>DB: make_test_records(doctype) แล้ว COMMIT
    Note over C,DB: (เราไม่ใช้ test_records → ไม่มีอะไรถูกสร้าง)
    C->>DB: MaintenanceTestCase.setUpClass: สร้าง users / masters (ไม่ commit)
    loop ทุก test method (เรียงตามตัวอักษร)
        R->>C: setUp() → test_xxx() → tearDown()
        Note over C,DB: ข้อมูลของ test ก่อนหน้ายังอยู่ใน transaction เดียวกัน!
    end
    R->>C: class cleanup → _rollback_db()
    C->>DB: ROLLBACK (ทุกอย่างของ class หายไป)
```

ผลที่ตามมา:

1. **Rollback ต่อ class ไม่ใช่ต่อ test** — test ใน class เดียวกันเห็นข้อมูลของกันและกัน (และรันเรียงตามชื่อ) ดังนั้นทุก test ต้องสร้างข้อมูลของตัวเองที่ไม่ชนกัน (เครื่องใหม่, ชื่อสุ่ม) และห้ามคาดหวังว่า “DB ว่าง”
   ตัวอย่างจริง: `test_technician_workload_counts_statuses` เคยนับได้ 4 แทน 2 เพราะ test อื่นใน class ใช้ช่างคนเดียวกัน — แก้โดยสร้างช่างใหม่ใน test นั้น
2. **ห้าม `frappe.db.commit()` ในโค้ดที่ test เรียก** — commit จะทำให้ข้อมูล test ค้างใน DB จริง (service/controller ของเราไม่ commit เลย)
3. `frappe.enqueue(..., enqueue_after_commit=True)` ไม่รันใน test เพราะไม่มี commit (หัวข้อ 8.6)

### 2.2 Test discovery

`bench run-tests --app factory_training` เดินทุกโฟลเดอร์ของ app (ยกเว้น `node_modules`, `public`, `__pycache__`) และ import ทุกไฟล์ที่ชื่อขึ้นต้นด้วย `test_` และลงท้าย `.py` (`frappe/testing/discovery.py`)

- test ของ DocType อยู่ในโฟลเดอร์ DocType: `doctype/machine/test_machine.py` → Frappe รู้ว่า `cls.doctype = "Machine"`
- test ข้าม DocType อยู่ใน `maintenance_management/tests/`
- ไฟล์ helper ที่ไม่ใช่ test ต้องไม่ขึ้นต้นด้วย `test_` (เช่น `tests/utils.py`)

### 2.3 Test records และ `IGNORE_TEST_RECORD_DEPENDENCIES`

สำหรับ test ในโฟลเดอร์ DocType Frappe จะสร้าง “test records” ของ DocType นั้นและทุก DocType ที่ link ถึง (อ่านจาก `test_records.json`/`.toml` หรือ `_make_test_records()`) แล้ว **commit** ลง DB

โปรเจกต์นี้ **ไม่ใช้** test records แบบ global เพราะ:
- ข้อมูลถูก commit ค้างอยู่ใน test site
- test ผูกกับข้อมูลที่อยู่ไกลจาก test (อ่านยาก)

เราสร้างข้อมูลใน `setUpClass` แทน (rollback ได้) และใส่ในไฟล์ test ของ DocType:

```python
IGNORE_TEST_RECORD_DEPENDENCIES = ["User"]   # ไม่ต้องสร้าง test users ของ Frappe
```

(ตัวแปรนี้ใช้ได้เฉพาะ test ที่อยู่ในโฟลเดอร์ DocType — ใน `maintenance_management/tests/` ใส่แล้วจะได้ `NotImplementedError`)

### 2.4 Hook `before_tests`

`hooks.py → before_tests = "factory_training.setup.install.before_tests"` รันครั้งเดียวก่อนรัน test ของ app — เราใช้สร้าง role และ Maintenance Settings ให้แน่ใจว่ามี (site ที่สร้างไว้นานอาจยังไม่มี)
ข้ามได้ด้วย `--skip-before-tests`

### 2.5 Context managers ที่ใช้บ่อย

| Helper | ใช้ทำอะไร | ตัวอย่าง |
|---|---|---|
| `self.set_user(user)` | รันโค้ดในบล็อกเป็น user นั้น แล้วคืน user เดิม | `with self.set_user(self.technician): ...` |
| `self.assertQueryCount(n)` | fail ถ้าบล็อกนี้รัน SQL เกิน `n` query | ตรวจ N+1 |
| `self.assertRowsRead(n)` | fail ถ้าอ่านแถวเกิน `n` | ตรวจ query ที่ scan เยอะ |
| `self.patch_hooks({...})` | แทน hook ชั่วคราว | `with self.patch_hooks({"doc_events": {...}}):` |
| `self.freeze_time("2026-12-01 08:00")` | หยุดเวลา (`now_datetime()`, `today()`) | test scheduler / SLA |
| `self.change_settings("Maintenance Settings", reminder_days_before=3)` | เปลี่ยนค่า Single DocType ชั่วคราวแล้วคืนค่า | |

---

## 3. Test site แยกต่างหาก

ในสภาพแวดล้อมของเรามี 2 sites ใน bench เดียวกัน:

| Site | ใช้ทำอะไร |
|---|---|
| `factory-training.localhost` | dev site: sample data, Desk, Vue frontend, curl/Postman |
| `ft-test.localhost` | **รัน test อัตโนมัติเท่านั้น** (`allow_tests` เปิด) |

ทำไมต้องแยก:

1. การรัน test **บังคับ** ให้ site เปิด `allow_tests` — ไม่ควรเปิดบน site ที่มีข้อมูลจริง
2. test records ของ Frappe และ hook `before_tests` เขียน (และ commit) ข้อมูลลง site
3. พิสูจน์ว่า test **ไม่พึ่ง sample data** — suite ทั้งหมดผ่านบน `ft-test.localhost` ที่เพิ่งสร้างใหม่และไม่มี sample data
4. ถ้า test พังกลางทาง (process ถูก kill) ข้อมูลขยะจะไม่ปนกับ dev data

สร้าง test site (ครั้งเดียว):

```bash
# Frappe Manager: เข้า shell ของ bench ก่อน
fm shell factory-training.localhost

bench new-site ft-test.localhost \
  --db-root-username root --db-root-password '<root password ของ MariaDB>' \
  --admin-password admin --install-app factory_training
bench --site ft-test.localhost set-config allow_tests true
```

(ถ้าใช้ bench ปกติที่ไม่ใช่ Frappe Manager ให้ใช้ชื่อเช่น `test_site` และ root password ของ MariaDB บนเครื่องคุณ — ดู [GETTING_STARTED.md](GETTING_STARTED.md))

หลังแก้ DocType JSON หรือ fixture ต้อง `bench --site ft-test.localhost migrate` ด้วย (test site ไม่ได้ migrate อัตโนมัติ)

---

## 4. คำสั่งรัน test

รันใน directory ของ bench (`/workspace/frappe-bench` ใน Frappe Manager)

| ต้องการ | คำสั่ง |
|---|---|
| ทั้ง app (baseline) | `bench --site ft-test.localhost run-tests --app factory_training` |
| เฉพาะ DocType | `bench --site ft-test.localhost run-tests --doctype "Maintenance Work Order"` |
| เฉพาะไฟล์ (module) | `bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_workflow` |
| เฉพาะ test method | `bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_permissions --test test_technician_cannot_take_over_a_work_order_by_sending_their_own_name` |
| เฉพาะ class | `... --module <module> --case TestWorkOrderRowLevelPermissions` |
| หยุดเมื่อพังครั้งแรก | เติม `--failfast` |
| log ละเอียด | เติม `--verbose` (log เต็มอยู่ที่ `logs/frappe.testing.log`) |
| เข้า pdb เมื่อ exception | เติม `--debug` |
| coverage | เติม `--coverage` |
| JUnit XML (CI) | เติม `--junit-xml-output test-results.xml` |
| exercise test | ดู [หัวข้อ 9](#9-exercise-tests) |

ผลลัพธ์จริงของ baseline (ณ วันที่ตรวจ baseline — จำนวน test เพิ่มขึ้นเมื่อมีฟีเจอร์ใหม่):

```text
Ran 132 tests in 10.146s

OK
```

ผลลัพธ์จริงของการรัน test เดียว:

```text
Running 1 integration tests for factory_training

factory_training.maintenance_management.tests.test_permissions.TestWorkOrderRowLevelPermissions
    ✔  test_technician_cannot_take_over_a_work_order_by_sending_their_own_name
       ▸  /workspace/frappe-bench/apps/frappe/frappe/model/qb_query.py:163: V17FrappeDeprecationWarning: ...
       ▸   The 'limit_page_length' parameter is deprecated. Use 'limit' instead.

----------------------------------------------------------------------
Ran 1 test in 1.247s

OK
```

บรรทัด `▸` คือ warning (ในตัวอย่างนี้มาจากโค้ดภายใน Frappe เอง) ไม่ใช่ความล้มเหลว — แต่ถ้า warning มาจากโค้ดของเรา ควรแก้ (ใน Python ของ v16 ให้ใช้ `limit=` แทน `limit_page_length=` กับ `frappe.get_list`)

Lint ก่อน commit: `ruff check factory_training` และ `ruff format factory_training`

---

## 5. อ่านผลลัพธ์และ debug เมื่อ test พัง

| สัญลักษณ์ | ความหมาย | สาเหตุทั่วไป |
|---|---|---|
| `OK` | ผ่านทั้งหมด | |
| `FAIL` | assertion ไม่จริง (`AssertionError`) | โค้ดทำงานผิดจากที่คาด หรือ test คาดผิด |
| `ERROR` | exception ที่ไม่ได้คาด (ก่อนถึง assertion) | บั๊ก, ข้อมูล setup ผิด, สิทธิ์ของ user ใน test ไม่พอ |
| `skipped` | ถูกข้าม | exercise test ที่ยังไม่เปิด |

ตัวอย่างจริงที่เกิดระหว่างพัฒนา:

```text
 FAIL  test_technician_cannot_take_over_a_work_order_by_sending_their_own_name (...TestWorkOrderRowLevelPermissions...)
AssertionError: PermissionError not raised
```
→ โค้ดอนุญาตสิ่งที่ไม่ควรอนุญาต (นี่คือการพิสูจน์บั๊กในหัวข้อ 11)

```text
 ERROR  test_requested_by_is_always_the_current_user (...)
frappe.exceptions.PermissionError
  ... _message_log = [{'message': 'User operator-87b9...@test.example.com does not have doctype access via role permission for document Machine' ...
```
→ bug ใน **test**: helper สร้าง Machine ขณะที่ `set_user(operator)` อยู่ (operator ไม่มีสิทธิ์ create Machine) แก้โดยสร้างข้อมูล setup เป็น Administrator ก่อนเข้า `with self.set_user(...)`

```text
 ERROR  test_draft_open_approved (...)
orjson.JSONDecodeError: unexpected character: line 1 column 1 (char 0)
```
→ ส่ง **ชื่อเอกสาร** ให้ `apply_workflow()` แทน Document (gotcha 10 ใน [WORKFLOW_GUIDE.md](WORKFLOW_GUIDE.md))

ขั้นตอน debug:

1. อ่านบรรทัดสุดท้ายของ traceback (ชนิด exception + ข้อความ) ก่อน
2. Frappe พิมพ์ **ค่าตัวแปร** ของแต่ละ frame ใน traceback — ดู `self`, `user`, `values`, `_message_log` จะเห็นเหตุผลของ PermissionError
3. รัน test นั้นตัวเดียวด้วย `--test` (+ `--debug` เพื่อเข้า pdb)
4. ตรวจว่าเป็นบั๊กของโค้ดหรือของ test — อย่าแก้ test ให้ผ่านโดยไม่เข้าใจว่าทำไมพัง

---

## 6. แผนที่ test suite ของโปรเจกต์

### 6.1 Test ระดับ DocType (`maintenance_management/doctype/*/test_*.py`)

| ไฟล์ | สิ่งที่พิสูจน์ |
|---|---|
| `machine/test_machine.py` (`TestMachine`) | machine_code ถูก normalise เป็นตัวพิมพ์ใหญ่และกลายเป็น name; code ซ้ำ → `DuplicateEntryError`; code ผิดรูปแบบ; machine_name บังคับ; status ต้องเป็นค่าที่กำหนด; installation date อนาคต; last < installation; next ≤ last; retire เครื่องที่มี work order active ไม่ได้ |
| `spare_part/test_spare_part.py` (`TestSparePart`) | part_code normalise/ซ้ำ/ผิดรูปแบบ; ราคาติดลบ → `NonNegativeError` (จาก JSON `non_negative` ไม่มีโค้ด Python); ราคา 0 ได้; part_name บังคับ; UOM ต้องเป็นค่าที่กำหนด |
| `machine_category/test_machine_category.py` | ชื่อซ้ำไม่ได้; interval ติดลบไม่ได้ |
| `factory_location/test_factory_location.py` | ชื่อเป็น document name; ชื่อบังคับ (ได้ ValidationError จากขั้นตั้งชื่อ — gotcha 7) |
| `maintenance_settings/test_maintenance_settings.py` | มีค่า default; ค่าติดลบไม่ได้ |
| `maintenance_request/test_maintenance_request.py` (`TestMaintenanceRequest`) | request_number = name จาก naming series; `requested_by` = ผู้ใช้ปัจจุบันเสมอ (manager บันทึกแทนได้); request ใหม่เป็น Draft เสมอแม้ส่ง status อื่น; machine บังคับ; คำอธิบาย ≥ 10 ตัว; วันที่อนาคต; เครื่อง Retired → `MachineNotServiceableError`; request ซ้ำ (Open ของใครก็ได้ / Draft ของคนเดิม) → `DuplicateMaintenanceRequestError`; ต่างคนมี Draft ได้; status Approved โดยไม่ submit / submit โดยไม่มีคำตัดสิน → `InvalidStatusTransitionError` |
| `maintenance_work_order/test_maintenance_work_order.py` (`TestMaintenanceWorkOrder`) | เลขที่และ machine มาจากระบบ; labor_rate จาก Settings; **คำนวณต้นทุน**; unit_cost จาก client ถูกเมิน; ราคาที่บันทึกแล้วไม่เปลี่ยนตาม master; ลบแถวแล้วคำนวณใหม่; quantity 0/ติดลบ; อะไหล่ inactive; ช่วงวันที่ planned/actual; วันที่อนาคต; Corrective ต้องมี request; Preventive ไม่ต้อง; request ต้อง Approved; machine ต้องตรง; work order ซ้ำ → `DuplicateWorkOrderError`; ช่างต้องมี role และ enabled; ข้ามสถานะไม่ได้; ใหม่เป็น Draft เสมอ |

### 6.2 Test ข้าม DocType (`maintenance_management/tests/`)

| ไฟล์ / class | สิ่งที่พิสูจน์ |
|---|---|
| `test_workflow.py` → `TestMaintenanceRequestWorkflow` | Draft → Open → Approved (reviewed_by/date); reject ต้องมี comment; operator approve ไม่ได้; manager approve ของตัวเองไม่ได้แต่คนอื่นได้; Draft approve ตรงไม่ได้; action ที่ไม่มีใน state → `WorkflowTransitionError`; approve ซ้ำไม่เขียน DB; cancel ได้เฉพาะเมื่อไม่มี work order active |
| `test_workflow.py` → `TestWorkOrderWorkflow` | lifecycle ครบ + ผลต่อ Machine (Under Maintenance → Active, last/next date); complete ข้อมูลไม่ครบ/labor 0; complete งานที่ยังไม่ start; submit ตรงข้าม In Progress; save Completed โดยไม่ submit; release ต้องมีช่าง; ช่าง release/cancel ไม่ได้; cancel ต้องมีเหตุผลและคืนวันที่ของเครื่อง; amend เริ่มเป็น Draft; ทุก action idempotent |
| `test_api.py` → `TestMaintenanceRequestAPI` | response มี key คงที่; เก็บ Draft ได้; priority ผิด; flag `changed`; auditor สร้างไม่ได้; ไม่มีสิทธิ์ได้ 403 แม้ action ทำไปแล้ว; ไม่พบเอกสาร → `DoesNotExistError` |
| `test_api.py` → `TestWorkOrderAPI` | `parts` เป็น JSON string ได้; parts ผิดรูปแบบ; create_work_order idempotent; ช่าง create/assign ไม่ได้; ช่างคนอื่น start ไม่ได้; operator แตะ work order ไม่ได้ |
| `test_api.py` → `TestAPISecurity` | ทุก action เป็น POST-only, dashboard เป็น GET-only; Guest เรียกไม่ได้; type hint ผิด → `FrappeTypeError` |
| `test_api.py` → `TestDashboardAPI` | ตัวเลข dashboard ตามสิทธิ์ (ช่างนับเฉพาะงานตัวเอง); operator ไม่มี section work order; validate `days_ahead` |
| `test_api.py` → `TestFrontendSupportAPIs` | `get_session_info` คืน role ของระบบ maintenance; `get_technicians` ใช้ได้เฉพาะ manager |
| `test_permissions.py` → `TestRolePermissions` | If Owner: operator เห็นแค่ของตัวเอง; manager เห็นทั้งหมด; auditor อ่านได้แก้ไม่ได้; user ไม่มี role → `PermissionError` |
| `test_permissions.py` → `TestWorkOrderRowLevelPermissions` | ช่าง list เห็นแค่งานตัวเอง; เปิดงานคนอื่นด้วยชื่อไม่ได้; **ยึดงานคนอื่นโดยส่งชื่อตัวเองไม่ได้ (regression)**; auditor เห็นทั้งหมด; permlevel reset เงียบ ๆ |
| `test_permissions.py` → `TestUserPermissions` | User Permission ตาม Factory Location กรอง Machine |
| `test_transactions.py` → `TestTransactionRollback` | complete ล้ม → ไม่เหลือ findings/parts/labor ค้าง (savepoint); complete ใหม่ได้หลังล้ม; assign ล้ม → insert work order ถูกยกเลิกด้วย |
| `test_transactions.py` → `TestDuplicatePrevention` | create_work_order 3 ครั้ง = 1 เอกสาร; service ใช้ `SELECT ... FOR UPDATE` |
| `test_jobs.py` → `TestMaintenanceReminders` | query เครื่องที่ถึงกำหนด; scheduler queue 1 job แบบ dedupe; ปิด setting แล้วไม่ queue; job สร้าง notification ไม่ซ้ำ; เครื่องที่ error ถูก log และไม่หยุดเครื่องอื่น |
| `test_jobs.py` → `TestEnqueueAfterCommit` | approve queue notification แบบ `enqueue_after_commit=True`; release queue แจ้งช่างพร้อม `assigned_by` |
| `test_jobs.py` → `TestUserDocEvent` | disable ช่างที่มีงานค้าง → queue แจ้ง manager (doc_events บน User); ไม่มีงาน → ไม่ queue |
| `test_reports.py` → `TestReports` | Query Report สรุป request; technician เปิด Query Report ไม่ได้; Work Order Status Report กรองตามสิทธิ์ + มี chart/summary; Cost by Machine รวมยอดถูก; Machine History แสดงอะไหล่; Technician Workload นับสถานะ |
| `test_reports.py` → `TestQueryPerformance` | `get_machine_history` ใช้ query ≤ 4 ไม่ว่ามีกี่ work order (ไม่มี N+1) |

---

## 7. Controlled test data: `MaintenanceTestCase`

ไฟล์: [`../factory_training/maintenance_management/tests/utils.py`](../factory_training/maintenance_management/tests/utils.py)

หลักการ:

- **ข้อมูลที่ควบคุมได้** — ทุก class สร้าง users และ master data ของตัวเองด้วยชื่อสุ่ม (`unique()`, `frappe.generate_hash`) ไม่พึ่ง sample data และไม่ชนกับ test อื่น
- **ไม่ commit** — rollback ตอนจบ class
- **ผู้ใช้จริง** — action รันเป็นผู้ใช้ที่ทำจริงในชีวิตจริง ไม่ใช่ Administrator

```python
class MaintenanceTestCase(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()          # ต้องเรียกเสมอ!
        cls.operator = make_user(Role.USER, "operator")
        cls.other_operator = make_user(Role.USER, "operator2")
        cls.technician = make_user(Role.TECHNICIAN, "tech")
        cls.other_technician = make_user(Role.TECHNICIAN, "tech2")
        cls.manager = make_user(Role.MANAGER, "manager")
        cls.other_manager = make_user(Role.MANAGER, "manager2")
        cls.auditor = make_user(Role.AUDITOR, "auditor")
        cls.no_role_user = make_user(None, "norole")
        # + cls.category (interval 30 วัน), cls.location, cls.bearing (100), cls.belt (250.5)
```

Helpers:

| Helper | สร้างอะไร | รันเป็น |
|---|---|---|
| `unique(prefix)` | string สุ่ม เช่น `TM-3FA9C1` | — |
| `make_user(role, label)` | user `label-<hash>@test.example.com` | Administrator |
| `make_machine(**values)` | Machine ใหม่ (code สุ่ม, installed 1 ปีก่อน) | Administrator |
| `make_spare_part(**values)` | Spare Part ใหม่ คืนค่า name | Administrator |
| `make_request(machine=None, user=None, send_for_review=True, **values)` | Maintenance Request (Open โดย default) | operator |
| `make_approved_request(machine=None)` | request ที่ Approved | operator → manager |
| `make_work_order(request=None, technician=None, assign=True)` | work order (Open ถ้า assign) | manager |
| `make_started_work_order(request=None)` | In Progress | manager → technician |
| `make_completed_work_order(request=None, **values)` | Completed + อะไหล่ bearing × 2 | technician |
| `make_preventive_work_order(machine, **values)` | Preventive work order ไม่มี request | manager |

**ทำไมต้องเป็นผู้ใช้จริง?** Administrator ข้ามเกือบทุกการตรวจ (permlevel, self approval, role ใน workflow) — test ที่รันเป็น Administrator จะผ่านแม้ permission พังทั้งระบบ

**ข้อควรระวัง:** สร้างข้อมูล setup (Machine, Spare Part) **ก่อน** เข้าบล็อก `set_user` — ไม่งั้นจะได้ PermissionError เพราะ operator สร้าง Machine ไม่ได้ (เคยเป็นบั๊กจริงใน `test_maintenance_request.py` → แก้ใน `insert_request()`)

---

## 8. เทคนิคการทดสอบที่ใช้ในโปรเจกต์

### 8.1 ทดสอบ validation: `assertRaises` ด้วย exception ที่เฉพาะเจาะจง

```python
def test_duplicate_open_request_for_the_same_machine_is_rejected(self):
    machine = self.make_machine().name
    self.make_request(machine)                      # Open
    with self.assertRaises(DuplicateMaintenanceRequestError):
        self.insert_request(user=self.other_operator, machine=machine)
```

ใช้ class ที่เจาะจงที่สุด (`DuplicateMaintenanceRequestError`, `frappe.MandatoryError`, `frappe.NonNegativeError`) — `assertRaises(frappe.ValidationError)` กว้างเกินไปจะผ่านแม้ error มาจากกฎอื่น

### 8.2 Permission และ unauthorized access

```python
def test_technician_lists_only_assigned_work_orders(self):
    mine = self.make_work_order()
    theirs = self.make_work_order(technician=self.other_technician)
    with self.set_user(self.technician):
        visible = frappe.get_list(MAINTENANCE_WORK_ORDER, pluck="name", limit=0)
    self.assertIn(mine.name, visible)
    self.assertNotIn(theirs.name, visible)
```

ทดสอบทั้ง 2 ด้านเสมอ: คนที่ **ควร** ทำได้ ทำได้ และคนที่ **ไม่ควร** ทำได้ ได้ `PermissionError` และทดสอบทั้ง list (`get_list`) และเอกสารเดียว (`has_permission` / `check_permission`)

### 8.3 Transaction rollback

```python
def test_failed_completion_does_not_keep_partial_changes(self):
    work_order = self.make_started_work_order()
    with self.set_user(self.technician):
        with self.assertRaises(IncompleteWorkOrderError):
            service.complete_maintenance(work_order.name, findings="This text must not be saved.",
                                         solution="", labor_hours=3, parts=[...])
    saved = frappe.db.get_value(MAINTENANCE_WORK_ORDER, work_order.name, ["findings", ...], as_dict=True)
    self.assertIsNone(saved.findings)    # save แรกถูก rollback ด้วย savepoint
```

test นี้ **จับ exception แล้วทำงานต่อใน transaction เดียวกัน** — สถานการณ์เดียวกับ loop / background job ที่ไม่ได้ rollback ทั้ง request ถ้าไม่มี `@atomic` ใน service ค่า findings จะค้าง

### 8.4 Duplicate / idempotency

```python
def test_repeated_create_work_order_calls_create_one_document(self):
    request = self.make_approved_request()
    with self.set_user(self.manager):
        names = {service.create_work_order(maintenance_request=request.name)[0].name for _ in range(3)}
    self.assertEqual(len(names), 1)
```

ตรวจทั้ง “ผลลัพธ์เหมือนเดิม” และ “ไม่มีการเขียนซ้ำ” (เช่น `modified` ไม่เปลี่ยน ใน `test_approve_is_idempotent`)

### 8.5 ตรวจว่ามีการ lock row (spy บน `frappe.db.sql`)

`test_create_work_order_locks_the_request_row` แทน `frappe.db.sql` ด้วยฟังก์ชันที่จด query แล้วตรวจว่ามี `FOR UPDATE` บนตาราง Maintenance Request — ทดสอบ concurrency จริง (2 connection พร้อมกัน) ทำได้ด้วย `self.secondary_connection()` แต่ซับซ้อนกว่า

### 8.6 Background jobs: mock `frappe.enqueue` หรือเรียก job ตรง ๆ (gotcha 11)

job ที่ queue ด้วย `enqueue_after_commit=True` **ไม่มีวันรันใน test** เพราะ test ไม่ commit (transaction ถูก rollback) และไม่ควรต้องมี Redis worker ระหว่าง test

```python
from unittest.mock import patch

# 1) ตรวจว่า "จะ queue อะไร" โดยไม่ queue จริง
with patch("frappe.enqueue") as enqueue, self.set_user(self.manager):
    maintenance_service.approve_maintenance_request(request.name)
calls = [c for c in enqueue.call_args_list if "notify_request_decision" in c.args[0]]
self.assertTrue(calls[0].kwargs["enqueue_after_commit"])

# 2) ทดสอบ "job ทำอะไร" โดยเรียก function ตรง ๆ (sync)
result = maintenance_reminders.create_maintenance_reminders([machine])
self.assertEqual(result["failed"], 0)
```

ทดสอบ error handling ใน job ด้วย `patch.object(..., side_effect=...)` ให้เครื่องหนึ่ง raise แล้วตรวจว่า `Error Log` เพิ่ม 1 และเครื่องอื่นยังได้ notification (`test_one_failing_machine_is_logged_and_does_not_stop_the_others`)

### 8.7 doc_events บน DocType ของคนอื่น

`TestUserDocEvent` แก้ `User.enabled = 0` จริง แล้วตรวจว่า hook ใน `events/user.py` queue job ที่ถูกต้อง (mock `frappe.enqueue`)

### 8.8 Reports ผ่าน `frappe.desk.query_report.run`

```python
from frappe.desk.query_report import run as run_report

with self.set_user(self.manager):
    result = run_report("Maintenance Cost by Machine", filters={"from_date": today(), "to_date": today()})
row = {r["machine"]: r for r in result["result"] if isinstance(r, dict)}[machine]
```

`run()` คือฟังก์ชันเดียวกับที่หน้า report ใน Desk เรียก จึงตรวจ role ของ report และสิทธิ์ `report` บน ref DocType ด้วย
Query Report คืนแถวเป็น dict ที่ key มาจาก label ที่ถูก scrub (`"Total Requests:Int:120"` → `total_requests`) — gotcha 13

### 8.9 N+1 ด้วย `assertQueryCount`

```python
def test_machine_history_does_not_run_one_query_per_work_order(self):
    machine = self.make_machine().name
    for _ in range(3):
        self.make_completed_work_order(self.make_approved_request(machine))
    with self.set_user(self.manager), self.assertQueryCount(4):
        history = get_machine_history(machine)
    self.assertEqual(len(history), 3)
```

ถ้ามีคนเปลี่ยนโค้ดให้ query อะไหล่ทีละ work order จำนวน query จะเพิ่มตามจำนวนงาน แล้ว test พัง

### 8.10 ทดสอบ API contract

`test_http_methods_are_restricted` ตรวจ `frappe.allowed_http_methods_for_whitelisted_func[fn] == ["POST"]` และ `test_guest_cannot_call_business_apis` ใช้ `frappe.is_whitelisted(fn)` ภายใต้ `set_user("Guest")`
type hint ถูกตรวจใน test ด้วย (Frappe เปิด validation เมื่ออยู่ใน request **หรือ** test) → `FrappeTypeError`

---

## 9. Exercise tests

แบบฝึกหัด (docs/exercises/practice/) หลายข้อมี test ที่บรรยายฟีเจอร์ที่ **ยังไม่มี** ใน baseline โดยตั้งใจ — test จะ fail จนกว่าผู้เรียนทำแบบฝึกหัดเสร็จ

| | Baseline tests | Exercise tests |
|---|---|---|
| ที่อยู่ | `maintenance_management/**/test_*.py` | `factory_training/exercises/tests/test_exNN_*.py` |
| ตอนรัน `--app` | ต้องผ่าน 100% เสมอ | ถูก **skip** (ไม่ทำให้ suite แดง) |
| ผ่านเมื่อ | ตอนนี้ | หลังผู้เรียน implement แบบฝึกหัด |

กลไก: decorator `@exercise("EX02")` ใน [`../factory_training/exercises/tests/base.py`](../factory_training/exercises/tests/base.py) = `unittest.skipUnless(...)` ที่ดู site config `enable_exercise_tests` หรือ env `FT_EXERCISES`

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
bench --site ft-test.localhost set-config enable_exercise_tests 0      # ปิดเมื่อเสร็จ

# หรือเปิดเฉพาะครั้งเดียว
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
```

กฎของการเขียน exercise test:

- class สืบทอด `ExerciseTestCase` (= `MaintenanceTestCase` ทุก helper ใช้ได้) และติด `@exercise("EXnn")`
- **import ของที่ยังไม่มี (module ใหม่, DocType ใหม่) ไว้ใน test method** ไม่ใช่บนสุดของไฟล์ — ไม่งั้นการ import ตอน discovery จะพังทั้ง suite แม้ test ถูก skip
- test ต้อง fail กับ baseline เมื่อเปิด gate (พิสูจน์ว่ามันทดสอบของใหม่จริง)

---

## 10. Template สำหรับ test ใหม่

```python
"""<สิ่งที่ไฟล์นี้พิสูจน์ ในหนึ่งประโยค>"""

import frappe

from factory_training.maintenance_management.constants import MAINTENANCE_WORK_ORDER
from factory_training.maintenance_management.exceptions import InvalidStatusTransitionError
from factory_training.maintenance_management.services import maintenance_service as service
from factory_training.maintenance_management.tests.utils import MaintenanceTestCase


class TestSomething(MaintenanceTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()                  # สร้าง users/masters ของ MaintenanceTestCase
        cls.machine = cls.make_machine().name # ข้อมูลที่ทุก test ใน class ใช้ร่วม (อ่านอย่างเดียว)

    def test_<พฤติกรรมที่คาด>_<เงื่อนไข>(self):
        # Arrange: สร้างข้อมูลของ test นี้เอง (ห้ามพึ่งลำดับของ test อื่น)
        work_order = self.make_work_order(self.make_approved_request(self.make_machine().name))

        # Act: ทำในนามผู้ใช้จริง
        with self.set_user(self.technician):
            with self.assertRaises(InvalidStatusTransitionError):
                service.complete_maintenance(work_order.name, findings="a", solution="b", labor_hours=1)

        # Assert: ตรวจสถานะใน DB ไม่ใช่แค่ object ใน memory
        self.assertEqual(frappe.db.get_value(MAINTENANCE_WORK_ORDER, work_order.name, "status"), "Open")
```

แนวทางตั้งชื่อ: ชื่อ test เป็นประโยคที่อ่านแล้วรู้ว่ากฎคืออะไร เช่น `test_manager_cannot_approve_own_request` — เมื่อ test พัง ชื่อคือ bug report

Checklist ก่อนส่ง PR:

- [ ] มี test สำหรับกรณีปกติ, กรณีผิด, กรณีไม่มีสิทธิ์ และกรณีเรียกซ้ำ (ถ้าเกี่ยว)
- [ ] รันเป็น user จริง ไม่ใช่ Administrator
- [ ] ไม่มี `frappe.db.commit()` ใน test และในโค้ดที่ test เรียก
- [ ] test ไม่พึ่ง sample data / ลำดับ test
- [ ] `bench --site ft-test.localhost run-tests --app factory_training` → OK
- [ ] พิสูจน์ว่า test ใหม่ fail เมื่อไม่มีโค้ดใหม่ (หัวข้อ 11)

---

## 11. พิสูจน์ว่า test จับบั๊กได้จริง

test ที่ไม่เคย fail อาจไม่ได้ทดสอบอะไรเลย (เช่น assert ผิดตัว, ข้อมูล setup ทำให้ผ่านทุกกรณี) ดังนั้นสำหรับ test ที่ปกป้องกฎสำคัญ ให้ **ทำให้มัน fail ก่อนหนึ่งครั้ง**

สิ่งที่เราทำจริงกับ regression test ของช่องโหว่ permission (รายละเอียดใน [PERMISSION_GUIDE.md](PERMISSION_GUIDE.md) หัวข้อ 8):

1. เขียน test `test_technician_cannot_take_over_a_work_order_by_sending_their_own_name` จำลองการส่ง document ทั้งก้อนจาก client
2. ใส่โค้ด hook เวอร์ชันเก่า (`return doc.assigned_technician == user`) กลับเข้าไป **ชั่วคราว** (ใน bench เท่านั้น ไม่ใช่ใน repo)
3. รัน module → ผลจริง:
   ```text
    FAIL  test_technician_cannot_take_over_a_work_order_by_sending_their_own_name (...)
   AssertionError: PermissionError not raised
   Ran 10 tests in 2.952s
   FAILED (failures=1, errors=1)
   ```
4. คืนโค้ดที่แก้แล้ว (`doc.get_db_value("assigned_technician") == user`) → รันอีกครั้ง → `OK`

วิธีเดียวกันใช้ได้กับทุกกฎ: comment บรรทัดกฎใน controller ออก → test ที่เกี่ยวข้องต้องพัง → ใส่กลับ (หรือใช้ `git stash` กับโค้ดที่เพิ่งเขียน) ถ้า test ไม่พัง แปลว่า test ยังไม่ได้ทดสอบกฎนั้น

---

## 12. Gotchas

| # | อาการ | สาเหตุ / วิธีแก้ |
|---|---|---|
| 1 | test ผ่านทั้งที่ permission พัง | รันเป็น Administrator → ใช้ `self.set_user(...)` |
| 2 | test A ผ่านเมื่อรันเดี่ยว แต่พังเมื่อรันทั้ง class | ข้อมูลของ test อื่นใน class เดียวกันยังอยู่ (rollback ต่อ class) → สร้างข้อมูลเฉพาะ test |
| 3 | job ไม่ทำงานใน test / notification ไม่เกิด | `enqueue_after_commit=True` ไม่รันใน test → mock `frappe.enqueue` หรือเรียก job ตรง ๆ |
| 4 | `copy_doc()` ได้เอกสารที่ docstatus = 2 / มี findings ติดมา | ใน test `frappe.copy_doc()` คง docstatus และ no_copy fields (`frappe.in_test`) → `copy_doc(doc, ignore_no_copy=False)` แล้วตั้ง `docstatus = 0` |
| 5 | คาด `NonNegativeError` แต่ได้ `ValidationError` | controller `validate()` รันก่อน declarative checks ของ Frappe (mandatory, non_negative, select) → กฎ “> 0” ของเราตอบก่อน |
| 6 | คาด `MandatoryError` แต่ได้ `ValidationError("X is required")` | autoname `field:x` ตั้งชื่อก่อนตรวจ mandatory |
| 7 | `orjson.JSONDecodeError` จาก workflow | `apply_workflow()` ต้องได้ Document ไม่ใช่ชื่อ |
| 8 | เปรียบเทียบ `modified` แล้วไม่เท่ากันทั้งที่ค่าเดียวกัน | อีกฝั่งเป็น string อีกฝั่งเป็น datetime → `get_datetime()` ทั้งสองฝั่ง |
| 9 | report/ฟิลด์ใหม่ไม่มีใน test site | ลืม `bench --site ft-test.localhost migrate` / ลืมเปลี่ยน `modified` ของ JSON ที่แก้มือ |
| 10 | role ที่เพิ่งเพิ่มไม่มีผล | role ถูก cache → สร้าง user ใหม่ใน test แทนการแก้ role ของ user เดิม |
| 11 | ทุก test ใน module ERROR ตอน import | exercise test import module/DocType ที่ยังไม่มีไว้บนสุดของไฟล์ |

---

## 13. ตัวอย่าง CI (GitHub Actions)

> ⚠️ **ตัวอย่างเพื่อปรับใช้** — ยังไม่ได้รันจริงใน repository นี้ ต้องปรับเวอร์ชัน, ชื่อ site, secret และขั้นตอนติดตั้งให้ตรงกับ infrastructure ของทีม (ดูแบบอย่างได้จาก workflow ที่ `bench new-app` สร้างให้เมื่อเลือก “Create GitHub Workflow action for unittests”)

```yaml
# .github/workflows/ci.yml  (example — adapt before use)
name: CI
on:
  pull_request:
  push:
    branches: [main]

jobs:
  tests:
    runs-on: ubuntu-latest
    timeout-minutes: 45
    services:
      mariadb:
        image: mariadb:11.8
        env:
          MARIADB_ROOT_PASSWORD: root
        ports: ["3306:3306"]
        options: --health-cmd="healthcheck.sh --connect --innodb_initialized" --health-interval=5s --health-timeout=2s --health-retries=10
      redis-cache:
        image: redis:alpine
        ports: ["13000:6379"]
      redis-queue:
        image: redis:alpine
        ports: ["11000:6379"]

    steps:
      - uses: actions/checkout@v4
        with:
          path: app

      - uses: actions/setup-python@v5
        with:
          python-version: "3.14"

      - uses: actions/setup-node@v4
        with:
          node-version: "24"

      - name: Lint
        run: |
          pip install ruff
          cd app && ruff check factory_training && ruff format --check factory_training

      - name: Install bench and Frappe v16
        run: |
          pip install frappe-bench
          bench init --skip-redis-config-generation --frappe-branch version-16 ~/frappe-bench
          cd ~/frappe-bench
          bench set-config -g db_host 127.0.0.1
          bench set-config -g redis_cache redis://127.0.0.1:13000
          bench set-config -g redis_queue redis://127.0.0.1:11000
          bench get-app factory_training "$GITHUB_WORKSPACE/app"

      - name: Create test site
        run: |
          cd ~/frappe-bench
          bench new-site test_site --db-root-password root --admin-password admin --install-app factory_training
          bench --site test_site set-config allow_tests true

      - name: Run tests
        run: |
          cd ~/frappe-bench
          bench --site test_site run-tests --app factory_training --junit-xml-output test-results.xml

      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: test-results
          path: ~/frappe-bench/test-results.xml
```

หลักการของ CI ที่ดี: รันทุก Pull Request, ห้าม merge ถ้าแดง, lint + test ในงานเดียวกัน, exercise tests **ไม่** ต้องเปิดใน CI (ถูก skip อยู่แล้ว)
