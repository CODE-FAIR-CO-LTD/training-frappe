# Lesson 07: Business Logic and Service Layer

> ระยะเวลาโดยประมาณ: 1 วัน (ทฤษฎี 2 ชั่วโมง + ลงมือ 4–5 ชั่วโมง)
> ก่อนเริ่มบทนี้ควรผ่าน Lesson 03 (Controllers), Lesson 05 (Custom APIs) และ Lesson 06 (Permissions) มาแล้ว

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ ผู้เรียนจะสามารถ:

1. อธิบายหลัก **Separation of Concerns** และบอกได้ว่ากฎทางธุรกิจแต่ละข้อควรอยู่ใน layer ไหน (API, Service, Controller)
2. อ่านและเขียน **service function** ที่ทำ "หนึ่ง business action" ได้ครบวงจร: โหลดเอกสาร → ตรวจสิทธิ์ → เปลี่ยนข้อมูลผ่าน ORM → คืนผลลัพธ์
3. อธิบายว่า Frappe จัดการ **transaction** อย่างไร (หนึ่ง request = หนึ่ง transaction) และเมื่อไรที่ "ห้าม" กับ "ควร" เรียก `frappe.db.commit()`
4. ใช้ **savepoint** (decorator `@atomic`) เพื่อทำให้ action ที่เขียนข้อมูลหลายครั้ง "สำเร็จทั้งหมดหรือไม่เกิดอะไรเลย"
5. ออกแบบ action ให้เป็น **idempotent** (เรียกซ้ำได้โดยไม่ทำงานซ้ำ) และป้องกัน duplicate จาก request ที่มาพร้อมกันด้วย `for_update=True`
6. อธิบายเหตุผลของการ "snapshot ราคา" และการหลีกเลี่ยง N+1 query ใน `maintenance_cost_service.py`

---

## 2. แนวคิด (Concepts)

### 2.1 ทำไมต้องแยก layer?

ลองนึกถึงกฎ "ใบสั่งงานที่เสร็จแล้วต้องมี Findings และ Solution" ถ้าเราเขียนกฎนี้ไว้ **ใน API** อย่างเดียว:

- ผู้ใช้ที่กดปุ่ม **Complete** ใน Desk (ไม่ผ่าน API ของเรา) จะข้ามกฎนี้ไปได้
- ใครก็ตามที่เรียก REST API มาตรฐาน `/api/resource/Maintenance Work Order` ก็ข้ามได้
- Data Import ก็ข้ามได้

ข้อสรุปคือ **กฎที่ต้องเป็นจริงเสมอ ต้องอยู่ใกล้ข้อมูลที่สุด** นั่นคือใน Controller ของ DocType เพราะ Frappe เรียก Controller ทุกครั้งไม่ว่าเอกสารจะถูกบันทึกจากช่องทางไหน

ส่วน "ขั้นตอนการทำงานของผู้ใช้หนึ่งครั้ง" เช่น *"อนุมัติคำขอนี้ พร้อมบันทึกความเห็น"* เป็นเรื่องของ **use case** ซึ่งประกอบด้วยหลายขั้น (โหลด, ตรวจสิทธิ์, บันทึกความเห็น, เปลี่ยนสถานะผ่าน Workflow) ขั้นตอนเหล่านี้เราเก็บไว้ใน **Service layer**

API layer ทำหน้าที่แค่เป็น "ประตู HTTP" — รับ input, เรียก service หนึ่งตัว, จัดรูปแบบ response

```mermaid
flowchart LR
    subgraph Clients
        A[Vue frontend<br/>call / useCall]
        B[Postman / curl]
        C[Desk form<br/>ปุ่ม Workflow]
    end
    A --> API
    B --> API
    API["api/*.py<br/>(thin handler)"] --> SVC["services/*.py<br/>(use case)"]
    SVC -->|doc.save / apply_workflow| CTRL
    C -->|apply_workflow โดยตรง| CTRL
    CTRL["doctype/*/*.py<br/>(Controller: กฎที่ต้องจริงเสมอ)"] --> DB[(MariaDB)]
```

สังเกตว่าปุ่ม Workflow ใน Desk **ไม่ผ่าน** service ของเรา — มันวิ่งตรงไปที่ Controller นี่คือเหตุผลที่กฎสำคัญต้องอยู่ใน Controller ไม่ใช่ใน service

### 2.2 กฎข้อนี้ควรอยู่ที่ไหน? (Decision table)

| คำถามที่ถามตัวเอง | ถ้าใช่ → วางไว้ที่ | ตัวอย่างในโปรเจกต์ |
|---|---|---|
| กฎนี้ต้องเป็นจริง **ไม่ว่าเอกสารจะถูกบันทึกจากที่ไหน** หรือไม่? | Controller (`validate`, `before_submit`, ...) | "Labor Hours ต้องมากกว่าศูนย์ก่อน Complete" → `MaintenanceWorkOrder.validate_completion_requirements()` |
| ประกาศเป็นคุณสมบัติของ field ได้ไหม (reqd, unique, non_negative)? | DocType JSON (Framework First) | `standard_cost` ใช้ `non_negative: 1` — ไม่มีโค้ด Python เลย |
| เป็น "ขั้นตอนการทำงาน" หลายขั้นที่ผู้ใช้สั่งครั้งเดียวหรือไม่? | Service | `create_work_order()` = insert + assign + release |
| ตรวจ **รูปแบบ** ของ input จาก HTTP (เป็น list ไหม, เป็นตัวเลขไหม)? | API | `_parse_parts()` ใน `api/maintenance_work_order.py` |
| เป็นการคำนวณที่ใช้ซ้ำหลายที่? | Service แยก (pure function) | `calculate_maintenance_cost()` |
| เป็นกฎของเอกสาร **อื่น** ที่เราไม่ได้เป็นเจ้าของ (เช่น User)? | `doc_events` ใน hooks.py | `events/user.py` (ดู Lesson 10) |

> **กฎทอง:** Service **ไม่เคย** ข้าม Controller — มันเปลี่ยนข้อมูลผ่าน `doc.save()`, `doc.insert()`, `apply_workflow()` เสมอ เพื่อให้ validation ทุกข้อยังทำงาน ห้ามใช้ `frappe.db.set_value()` หรือ SQL `UPDATE` เพื่อ "ข้ามกฎ"

### 2.3 Transaction ใน Frappe

**Transaction** คือกลุ่มของการเขียนฐานข้อมูลที่ "สำเร็จทั้งหมด (commit) หรือยกเลิกทั้งหมด (rollback)"

Frappe จัดการให้อัตโนมัติ:

| สถานการณ์ | Frappe ทำอะไรให้ |
|---|---|
| HTTP request สำเร็จ (POST/PUT/DELETE) | `commit` ตอนจบ request |
| มี exception หลุดออกจาก request | `rollback` ทั้งหมด |
| Background job สำเร็จ | `commit` ตอนจบ job |
| Background job error | `rollback` + บันทึก Error Log |
| GET request | rollback (ยกเว้นตั้ง `frappe.local.flags.commit = True`) |
| `bench execute` / `bench console` / script | **ไม่มีใคร commit ให้** — ต้อง `frappe.db.commit()` เอง |

ดังนั้น:

- **ห้าม** เรียก `frappe.db.commit()` ใน service, controller หรือ API handler — ผู้เรียก (caller) เป็นเจ้าของ transaction ถ้า service commit กลางทาง แล้วขั้นต่อไปพัง ข้อมูลครึ่งเดียวจะถูกบันทึกถาวร
- **ควร** commit เฉพาะ "จุดเริ่มต้นจาก command line" เช่น `create_sample_data()` ใน [`setup/sample_data.py`](../../factory_training/setup/sample_data.py):

```python
def create_sample_data(password: str | None = None):
	_guard()
	create_master_data()
	create_training_users(password=password, _commit=False)
	create_transactions()
	# `bench execute` is a command-line entry point, not an HTTP request: nobody commits for
	# us. This is one of the few places where an explicit commit is correct.
	frappe.db.commit()
```

### 2.4 Savepoint และ `@atomic`

ถ้า HTTP request rollback ทั้งหมดให้อยู่แล้ว ทำไมยังต้องมี savepoint?

เพราะ **ไม่ใช่ทุก caller จะปล่อย exception หลุดออกไป** เช่น:

- ลูปที่ประมวลผล 100 ใบสั่งงาน แล้ว `try/except` เพื่อทำใบถัดไปต่อ
- Background job ที่จับ error ไว้แล้ว log
- Test ที่ใช้ `assertRaises` แล้วตรวจฐานข้อมูลต่อใน transaction เดิม

ในกรณีเหล่านี้ การเขียนครั้งแรกที่สำเร็จไปแล้วจะ **ค้างอยู่** ใน transaction และถูก commit ไปพร้อมงานอื่นในภายหลัง

**Savepoint** คือ "จุดบันทึกย่อย" ภายใน transaction ที่เรา rollback กลับไปได้โดยไม่กระทบงานก่อนหน้า ดูโค้ดจริงใน [`services/maintenance_service.py`](../../factory_training/maintenance_management/services/maintenance_service.py):

```python
def atomic(fn):
	@wraps(fn)
	def wrapper(*args, **kwargs):
		savepoint = f"{fn.__name__}_{frappe.generate_hash(length=6)}"
		frappe.db.savepoint(savepoint)
		try:
			result = fn(*args, **kwargs)
		except Exception:
			frappe.db.rollback(save_point=savepoint)
			raise
		frappe.db.release_savepoint(savepoint)
		return result

	return wrapper
```

จุดสำคัญ:

1. ชื่อ savepoint มี hash สุ่ม เพราะ service เรียกกันเองได้ (`create_work_order` เรียก `assign_technician` ซึ่งก็ `@atomic`) — savepoint ซ้อนกันได้ แต่ชื่อต้องไม่ชน
2. หลัง rollback ต้อง `raise` ต่อเสมอ — เราไม่ "กลืน" error ทิ้ง (ต่างจาก context manager `frappe.database.database.savepoint(catch=...)` ของ Frappe ที่กลืน exception)
3. ไม่มี `commit` ในนี้เลย

ตัวอย่างที่ `@atomic` ช่วยจริง: `complete_maintenance()` เขียนสองครั้ง

```python
	work_order.findings = findings
	work_order.solution = solution
	work_order.labor_hours = labor_hours
	...
	work_order.save()                                   # เขียนครั้งที่ 1

	# before_submit() checks the completion rules; on_submit() updates the Machine.
	# If it fails, @atomic also undoes the save() above.
	work_order = apply_workflow(work_order, WorkOrderAction.COMPLETE)   # เขียนครั้งที่ 2 (submit)
```

ถ้า `solution` ว่าง `before_submit()` จะ throw `IncompleteWorkOrderError` → `@atomic` rollback การ `save()` ครั้งแรกด้วย → findings ที่พิมพ์ไว้ไม่ค้างอยู่ใน DB ซึ่งพิสูจน์ด้วย test `test_failed_completion_does_not_keep_partial_changes` ใน [`tests/test_transactions.py`](../../factory_training/maintenance_management/tests/test_transactions.py)

### 2.5 ทำไมต้อง save ก่อน `apply_workflow`?

`apply_workflow(doc, action)` ของ Frappe **โหลดเอกสารใหม่จากฐานข้อมูล** ก่อนเปลี่ยนสถานะ (`doc.load_from_db()`) — ค่าที่เราแก้ไว้ใน memory แต่ยังไม่ save จะหายไป นี่คือเหตุผลของ helper:

```python
def _save_field_if_given(doc: Document, fieldname: str, value) -> None:
	# apply_workflow() reloads the document from the database, so in-memory changes made
	# before it would be lost. Save them first.
	if value is not None and doc.get(fieldname) != value:
		doc.set(fieldname, value)
		doc.save()
```

และ `apply_workflow` ต้องการ **Document** (หรือ dict) ไม่ใช่ชื่อเอกสารเปล่า ๆ — ส่ง `"MR-2026-00001"` ไปตรง ๆ จะได้ `JSONDecodeError`

### 2.6 Idempotency — กดซ้ำได้โดยไม่เกิดผลซ้ำ

ผู้ใช้กดปุ่มสองครั้ง, เครือข่ายช้าแล้ว browser ส่งซ้ำ, Postman ถูกรันซ้ำ — ระบบที่ดีต้องรับมือได้ **Idempotent** หมายความว่า เรียก action เดิมกี่ครั้งก็ได้ผลเท่ากับเรียกครั้งเดียว

```python
@atomic
def approve_maintenance_request(request_name: str, review_comment: str | None = None) -> Document:
	doc = _get_for_action(MAINTENANCE_REQUEST, request_name, "submit")   # 1) ตรวจสิทธิ์ก่อน
	if doc.status == RequestStatus.APPROVED:
		return doc  # idempotent                                          # 2) ทำไปแล้ว → คืนค่าเดิม
	_ensure_status(doc, RequestStatus.OPEN, _("approve"))                 # 3) สถานะผิด → error ชัดเจน
	...
```

สังเกต **ลำดับ**: ตรวจสิทธิ์ (`_get_for_action`) **ก่อน** ทางลัด idempotent เสมอ ไม่อย่างนั้น Maintenance User จะเรียก `approve_request` กับคำขอที่อนุมัติแล้วได้ "สำเร็จ" ทั้งที่ไม่มีสิทธิ์อนุมัติ (มี test: `test_operator_cannot_approve_even_an_already_approved_request`)

API บอก client ได้ว่า "รอบนี้มีอะไรเปลี่ยนไหม" ผ่าน field `changed`:

```python
@frappe.whitelist(methods=["POST"])
def approve_request(request: str, review_comment: str | None = None) -> dict:
	previous_status = frappe.db.get_value(MAINTENANCE_REQUEST, request, "status")
	doc = maintenance_service.approve_maintenance_request(request, review_comment=review_comment)
	return request_response(doc, changed=doc.status != previous_status)
```

### 2.7 Request ที่มาพร้อมกัน (Concurrency) และ `for_update=True`

กรณีอันตราย: ผู้จัดการสองคนกด "Create Work Order" ให้คำขอเดียวกันในเวลาเดียวกัน

```mermaid
sequenceDiagram
    participant A as Request A
    participant DB as MariaDB
    participant B as Request B
    A->>DB: SELECT ... FOR UPDATE (lock แถวของ Maintenance Request)
    B->>DB: SELECT ... FOR UPDATE (รอ... เพราะ A ถือ lock อยู่)
    A->>DB: ยังไม่มี Work Order → INSERT MWO-0001
    A->>DB: COMMIT (ปล่อย lock)
    DB-->>B: ได้ lock แล้ว
    B->>DB: ค้นหา Work Order ของคำขอนี้ → เจอ MWO-0001
    B-->>B: คืน (MWO-0001, created=False)
```

โค้ดจริง:

```python
	locked = frappe.db.get_value(MAINTENANCE_REQUEST, maintenance_request, "name", for_update=True)
	...
	existing = frappe.db.get_value(
		MAINTENANCE_WORK_ORDER,
		{"maintenance_request": maintenance_request, "docstatus": ["<", 2]},
		"name",
	)
	if existing:
		return frappe.get_doc(MAINTENANCE_WORK_ORDER, existing), False  # idempotent
```

ถ้าไม่มี lock ทั้งสอง request อาจตรวจ "ยังไม่มี Work Order" พร้อมกัน แล้วสร้างคนละใบ — นี่เรียกว่า **race condition** การตรวจซ้ำใน Controller (`validate_duplicate_work_order`) ช่วยกันได้เกือบทุกกรณี แต่ยังมีช่องว่างเสี้ยววินาที lock ปิดช่องนั้น

> หมายเหตุ: lock ถูกปล่อยเมื่อ transaction จบ (commit/rollback) การ rollback ไปที่ savepoint ไม่ได้ปล่อย lock

### 2.8 Cost service: snapshot ราคา และหลีกเลี่ยง N+1

เปิด [`services/maintenance_cost_service.py`](../../factory_training/maintenance_management/services/maintenance_cost_service.py) มีสองแนวคิดสำคัญ

**(ก) Snapshot ราคา** — `unit_cost` ในตารางอะไหล่ถูกคัดลอกจาก `Spare Part.standard_cost` เฉพาะแถว **ใหม่** หรือแถวที่ **เปลี่ยนอะไหล่**:

```python
		previous_row = getattr(row, "_doc_before_save", None)
		is_new_or_changed = previous_row is None or previous_row.spare_part != row.spare_part

		if is_new_or_changed:
			...
			row.unit_cost = part.standard_cost
```

เหตุผลทางธุรกิจ: ถ้าราคาอะไหล่ขึ้นเดือนหน้า ต้นทุนงานซ่อมที่บันทึกไว้แล้วต้องไม่เปลี่ยนตาม (เหมือนใบเสร็จที่ออกไปแล้ว) เหตุผลด้านความปลอดภัย: ค่ามาจาก server เสมอ client ส่ง `unit_cost: 0` มาเพื่อซ่อนต้นทุนไม่ได้ (test: `test_unit_cost_sent_by_the_client_is_ignored`)

**(ข) ไม่มี N+1 query** — ถ้ามีอะไหล่ 10 แถว วิธีที่ "ช้า" คือ `frappe.db.get_value("Spare Part", row.spare_part, ...)` ในลูป = 10 query ระบบนี้ดึงทุกอะไหล่ด้วย query เดียว:

```python
	parts = {
		p.name: p
		for p in frappe.get_all(
			SPARE_PART,
			filters={"name": ["in", part_names]},
			fields=["name", "standard_cost", "is_active"],
		)
	}
```

**(ค) ฟังก์ชันคำนวณเป็น "pure"** — `calculate_maintenance_cost(doc)` แค่คำนวณค่าใน memory ไม่ `save()` ไม่ `commit()` ไม่ตรวจสิทธิ์ ผู้เรียก (Controller `validate()`) เป็นคนบันทึก ทำให้ทดสอบง่ายและใช้ซ้ำได้

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

| ไฟล์ | บทบาท |
|---|---|
| [`factory_training/api/maintenance_request.py`](../../factory_training/api/maintenance_request.py) | API layer: `create_request`, `approve_request`, `reject_request` |
| [`factory_training/api/maintenance_work_order.py`](../../factory_training/api/maintenance_work_order.py) | API layer: `create_work_order`, `assign_technician`, `start_maintenance`, `complete_maintenance`, `_parse_parts` |
| [`factory_training/api/_responses.py`](../../factory_training/api/_responses.py) | รูปแบบ response ที่คงที่ (`request_response`, `work_order_response`) |
| [`factory_training/maintenance_management/services/maintenance_service.py`](../../factory_training/maintenance_management/services/maintenance_service.py) | Service layer: use cases, `@atomic`, idempotency, `for_update` |
| [`factory_training/maintenance_management/services/maintenance_cost_service.py`](../../factory_training/maintenance_management/services/maintenance_cost_service.py) | การคำนวณต้นทุน, snapshot ราคา |
| [`factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py`](../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) | Controller: กฎที่ต้องจริงเสมอ, เรียก cost service ใน `validate()` |
| [`factory_training/maintenance_management/exceptions.py`](../../factory_training/maintenance_management/exceptions.py) | Exception ทางธุรกิจที่มีชื่อชัดเจน + HTTP status |
| [`factory_training/setup/sample_data.py`](../../factory_training/setup/sample_data.py) | ตัวอย่างการเรียก service ในนามผู้ใช้จริง (`_as()`) และจุดที่ `commit` ถูกต้อง |
| [`factory_training/maintenance_management/tests/test_transactions.py`](../../factory_training/maintenance_management/tests/test_transactions.py) | ทดสอบ rollback, savepoint, การป้องกัน duplicate |
| [`factory_training/maintenance_management/tests/test_workflow.py`](../../factory_training/maintenance_management/tests/test_workflow.py) | `test_actions_are_idempotent` |

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

> ใช้ site สำหรับพัฒนา `factory-training.localhost` ที่มี sample data
> ถ้าใช้ Frappe Manager ให้เข้า shell ก่อน: `fm shell factory-training.localhost`
> ชื่อเอกสาร (เช่น `MR-2026-00007`) ในเครื่องของคุณอาจต่างจากตัวอย่าง ให้ดูชื่อจริงจาก list view

### Step 1 — ตามรอยหนึ่ง action ตั้งแต่ API ถึง Controller

เปิดสามไฟล์คู่กัน แล้วไล่ตาม "อนุมัติคำขอ":

1. `api/maintenance_request.py` → `approve_request()` — มีกี่บรรทัด? ทำอะไรบ้าง? (คำตอบที่ควรได้: อ่านสถานะเดิม, เรียก service หนึ่งตัว, จัด response — ไม่มีกฎธุรกิจเลย)
2. `services/maintenance_service.py` → `approve_maintenance_request()` — ตรวจสิทธิ์ `submit`, ทางลัด idempotent, ตรวจสถานะ, บันทึกความเห็น, `apply_workflow`
3. `doctype/maintenance_request/maintenance_request.py` → `before_submit()` และ `validate_review_decision()` — กฎ "ห้ามอนุมัติคำขอของตัวเอง" และ "ปฏิเสธต้องมีเหตุผล" อยู่ตรงนี้

เขียนลงสมุด: กฎแต่ละข้ออยู่ที่ layer ไหน และ **ทำไม**

### Step 2 — เรียก service ใน `bench console` ในนามผู้ใช้จริง

```bash
bench --site factory-training.localhost console
```

```python
from factory_training.maintenance_management.services import maintenance_service as service

# หา Maintenance Request ที่ยังรอ review (Open)
frappe.get_all("Maintenance Request", filters={"status": "Open"}, fields=["name", "machine", "requested_by"])

frappe.set_user("ft.manager@example.com")
doc = service.approve_maintenance_request("MR-2026-00007", review_comment="ตรวจสอบปุ่ม E-stop")
doc.status, doc.docstatus, doc.reviewed_by
```

ผลลัพธ์ที่คาดหวัง (ตัวอย่าง):

```
('Approved', 1, 'ft.manager@example.com')
```

เรียกซ้ำอีกครั้ง:

```python
again = service.approve_maintenance_request("MR-2026-00007")
again.modified == doc.modified
```

ควรได้ `True` — ไม่มีการเขียนใหม่ (idempotent)

ทดลองในนามผู้ใช้ที่ไม่มีสิทธิ์:

```python
frappe.set_user("ft.operator1@example.com")
service.approve_maintenance_request("MR-2026-00007")
```

ควรได้ `frappe.exceptions.PermissionError` แม้คำขอจะอนุมัติไปแล้ว — เพราะตรวจสิทธิ์ก่อนทางลัด

ปิดท้ายด้วยการ **ยกเลิกการเปลี่ยนแปลงทั้งหมด** (console ไม่ commit ให้เอง แต่เพื่อความชัวร์):

```python
frappe.db.rollback()
```

### Step 3 — พิสูจน์ว่า `@atomic` ทำงาน

ยังอยู่ใน console:

```python
frappe.set_user("Administrator")
wo = frappe.get_all("Maintenance Work Order", filters={"status": "In Progress"},
                    fields=["name", "assigned_technician", "findings"])
wo
```

เลือกใบที่ `In Progress` (เช่น `MWO-2026-00003` ของ `ft.tech2@example.com`) แล้วลอง complete โดยเว้น solution ว่าง:

```python
frappe.set_user("ft.tech2@example.com")
try:
    service.complete_maintenance("MWO-2026-00003", findings="ข้อความนี้ต้องไม่ถูกบันทึก",
                                 solution="", labor_hours=2)
except Exception as e:
    print(type(e).__name__, e)

frappe.db.get_value("Maintenance Work Order", "MWO-2026-00003", ["findings", "status", "docstatus"])
```

ผลลัพธ์ที่คาดหวัง:

```
IncompleteWorkOrderError The work order cannot be completed. Missing: Solution
(None, 'In Progress', 0)
```

`findings` ยังเป็น `None` ทั้งที่ `save()` ครั้งแรกสำเร็จไปแล้ว — savepoint ย้อนให้ ปิดท้ายด้วย `frappe.db.rollback()`

**ลองเอง (สำคัญ):** คัดลอก `complete_maintenance` ไปไว้ใน console เป็นฟังก์ชันใหม่ที่ **ไม่มี** `@atomic` แล้วทำซ้ำ จะเห็นว่า `findings` ถูกเขียนค้างอยู่ใน transaction นี่คือ bug ที่ savepoint ป้องกัน

### Step 4 — เห็น lock ด้วยตาตัวเอง (สอง terminal)

เปิด `bench console` **สองหน้าต่าง** บน site เดียวกัน

หน้าต่าง A:

```python
# เลือกคำขอที่ Approved และยังไม่มี Work Order (ดูจาก list view)
frappe.db.get_value("Maintenance Request", "MR-2026-00005", "name", for_update=True)
# ยังไม่ commit / rollback — ถือ lock ค้างไว้
```

หน้าต่าง B:

```python
from factory_training.maintenance_management.services import maintenance_service as service
frappe.set_user("ft.manager@example.com")
service.create_work_order(maintenance_request="MR-2026-00005")
```

หน้าต่าง B จะ **ค้างรอ** กลับไปหน้าต่าง A พิมพ์ `frappe.db.rollback()` แล้ว B จะทำงานต่อทันที (ถ้ารอเกิน `innodb_lock_wait_timeout` ราว 50 วินาที จะได้ lock wait timeout error ซึ่งก็เป็นบทเรียนที่ดีเช่นกัน) จากนั้นใน B: `frappe.db.rollback()`

### Step 5 — อ่าน test ที่พิสูจน์พฤติกรรมเหล่านี้

```bash
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_transactions
```

ผลลัพธ์ที่คาดหวัง:

```
Ran 5 tests in ...s
OK
```

เปิดไฟล์ test แล้วจับคู่: test แต่ละตัวพิสูจน์แนวคิดข้อไหนในหัวข้อ 2 (เช่น `test_create_work_order_locks_the_request_row` ดักจับ SQL แล้วตรวจว่ามี `FOR UPDATE`)

### Step 6 — ลองเขียน service ขนาดเล็กด้วยตัวเอง (warm-up)

สร้างฟังก์ชันใน console (ยังไม่ต้องเพิ่มลงไฟล์):

```python
from factory_training.maintenance_management.services.maintenance_service import atomic

@atomic
def set_priority(request_name, priority):
    doc = frappe.get_doc("Maintenance Request", request_name)
    doc.check_permission("write")
    if doc.priority == priority:
        return doc
    doc.priority = priority
    doc.save()
    return doc
```

ทดสอบกับคำขอที่ยังเป็น Draft ในนาม `ft.operator2@example.com` แล้วกับคำขอของคนอื่น — สังเกตว่า `if_owner` permission (Lesson 06) ทำงานผ่าน `check_permission` โดยไม่ต้องเขียนกฎเพิ่ม

---

## 5. แบบฝึกหัด (Practical Exercises)

### แบบฝึกสั้นในบทเรียน

1. **จัดหมวดกฎ** — ให้รายการกฎ 8 ข้อด้านล่าง แล้วระบุว่าควรอยู่ใน DocType JSON / Controller / Service / API พร้อมเหตุผลหนึ่งประโยค
   - (ก) `part_code` ห้ามซ้ำ (ข) ห้ามปิดเครื่องจักรที่ยังมีงานค้าง (ค) `parts` ต้องเป็น JSON array
   - (ง) "อนุมัติแล้วสร้าง Work Order ทันที" (จ) ราคาอะไหล่ต้องมาจาก master
   - (ฉ) ผู้ใช้ทั่วไปเห็นเฉพาะคำขอของตัวเอง (ช) Labor Rate เริ่มต้นจาก Maintenance Settings (ซ) ส่ง notification หลังอนุมัติ
2. **หา commit ที่ผิดที่** — ใช้ `grep -rn "frappe.db.commit" factory_training/` แล้วอธิบายว่าทำไมทุกจุดที่เจออยู่ในไฟล์ `setup/` เท่านั้น
3. **อ่าน log** — หลังทำ Step 2 ให้เปิด `logs/factory_training.log` ใน bench แล้วหาบรรทัด `approved by ft.manager@example.com` (มาจาก `logger.info` ใน service)

### แบบฝึกหัดหลัก (ไฟล์ใน `docs/exercises/practice/`)

| ID | ระดับ | หัวข้อ | ไฟล์ |
|---|---|---|---|
| EX09 | Intermediate | Service + API `reassign_technician` สำหรับใบที่ Open/In Progress พร้อม Comment และแจ้งเตือน | [ex09-reassign-technician.md](practice/ex09-reassign-technician.md) |
| EX10 | Intermediate | เพิ่ม `overtime_hours` และสูตรค่าแรง 1.5 เท่า | [ex10-overtime-labor-cost.md](practice/ex10-overtime-labor-cost.md) |
| EX14 | Advanced | ป้องกันใบสั่งงานซ้อนช่วงเวลาบนเครื่องเดียวกัน | [ex14-prevent-overlapping-work-orders.md](practice/ex14-prevent-overlapping-work-orders.md) |
| EX16 | Advanced | `bulk_assign_technician` ด้วย savepoint ต่อรายการ | [ex16-bulk-assign-with-savepoints.md](practice/ex16-bulk-assign-with-savepoints.md) |

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- Step 2: อนุมัติสำเร็จ (`Approved`, docstatus `1`), เรียกซ้ำแล้ว `modified` ไม่เปลี่ยน, ผู้ใช้ไม่มีสิทธิ์ได้ `PermissionError`
- Step 3: `IncompleteWorkOrderError` และ `findings` ยังเป็น `None`
- Step 4: หน้าต่าง B รอจนหน้าต่าง A ปล่อย lock
- Step 5: `Ran 5 tests ... OK`
- แบบฝึกสั้นข้อ 1: ตารางจัดหมวดพร้อมเหตุผล ส่งให้ผู้สอนตรวจ
- Baseline suite ยังผ่านทั้งหมด: `bench --site ft-test.localhost run-tests --app factory_training` → `OK`

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ผลที่เกิด | วิธีที่ถูก |
|---|---|---|
| ใส่กฎสำคัญไว้ใน API หรือ service อย่างเดียว | ปุ่ม Workflow ใน Desk / REST มาตรฐาน ข้ามกฎได้ | ย้ายกฎไป Controller |
| เรียก `frappe.db.commit()` ใน service | ข้อมูลครึ่งเดียวถูกบันทึกถาวรเมื่อขั้นต่อไปพัง, test rollback ไม่ได้ | ไม่ commit; ให้ request/job/CLI เป็นคน commit |
| ใช้ `frappe.db.set_value()` เพื่อ "อัปเดตเร็ว ๆ" | `validate()` ไม่ทำงาน, ไม่มี version history, ข้ามสิทธิ์ | ใช้ `doc.save()` |
| แก้ field แล้วเรียก `apply_workflow` ทันที | ค่าที่แก้หาย (apply_workflow reload จาก DB) | save ก่อน (`_save_field_if_given`) |
| ส่งชื่อเอกสารให้ `apply_workflow("MR-...", "Approve")` | `JSONDecodeError` | ส่ง Document: `apply_workflow(frappe.get_doc(...), ...)` |
| ทางลัด idempotent อยู่ **ก่อน** ตรวจสิทธิ์ | ผู้ไม่มีสิทธิ์ได้ response "สำเร็จ" | ตรวจสิทธิ์ก่อนเสมอ |
| `except Exception: pass` ใน service | error หายเงียบ ข้อมูลค้างครึ่งเดียว | rollback savepoint แล้ว `raise` ต่อ |
| เช็ค "มีอยู่แล้วหรือยัง" โดยไม่ lock | race condition สร้างเอกสารซ้ำ | `for_update=True` บนแถวแม่ + ตรวจซ้ำใน Controller |
| Query ใน loop (`get_value` ต่อแถว) | N+1 query ช้ามากเมื่อข้อมูลเยอะ | ดึงครั้งเดียวด้วย `["in", names]` |
| คืน `doc.as_dict()` ทั้งก้อนจาก API | contract ไม่นิ่ง, อาจส่ง field ที่ผู้ใช้ไม่ควรเห็น | คืน dict ที่กำหนด key ชัดเจน (`_responses.py`) |

---

## 8. คำถามทบทวน (Knowledge Check)

1. ถ้ากฎ "ปฏิเสธคำขอต้องมีเหตุผล" ถูกย้ายจาก `before_submit()` ไปไว้ใน `reject_maintenance_request()` (service) จะเกิดช่องโหว่อะไร? ยกตัวอย่างช่องทางที่ข้ามกฎได้
2. ทำไม HTTP request ที่ล้มเหลวจึงไม่ทิ้งข้อมูลครึ่งเดียวไว้ แม้ไม่มี `@atomic`? แล้วทำไมเรายังต้องมี `@atomic`?
3. `create_sample_data()` เรียก `frappe.db.commit()` แต่ `create_work_order()` ห้ามเรียก อธิบายความแตกต่างของสองฟังก์ชันนี้ในแง่ "ใครเป็นเจ้าของ transaction"
4. อธิบายด้วยคำพูดของตัวเองว่า idempotent คืออะไร และยกตัวอย่างสถานการณ์จริงในโรงงานที่ทำให้ action ถูกเรียกซ้ำ
5. ใน `approve_maintenance_request()` ถ้าสลับลำดับให้ตรวจ `doc.status == APPROVED` ก่อน `_get_for_action(...)` จะเกิดปัญหาอะไร?
6. `for_update=True` lock อะไร และ lock ถูกปล่อยเมื่อไร? การ rollback ไปที่ savepoint ปล่อย lock หรือไม่?
7. ทำไม `unit_cost` ถูกเขียนทับเฉพาะแถวที่ใหม่หรือเปลี่ยนอะไหล่ ไม่เขียนทับทุกแถวทุกครั้งที่ save?
8. ถ้ามีอะไหล่ 50 แถวใน Work Order ฟังก์ชัน `set_unit_costs_from_master()` ใช้กี่ query? ถ้าเขียนแบบ `get_value` ในลูปจะใช้กี่ query?
9. `apply_workflow()` ทำอะไรกับค่าที่เราแก้ไว้ใน memory แต่ยังไม่ save? ระบบนี้แก้ปัญหานี้อย่างไร?
10. เหตุใด service จึงต้อง "เปลี่ยนข้อมูลผ่าน ORM เท่านั้น" ยกตัวอย่างสิ่งที่หายไปถ้าใช้ SQL `UPDATE` ตรง ๆ อย่างน้อย 3 อย่าง

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

ผู้เรียนผ่านบทนี้เมื่อ:

- [ ] ทำ Step 1–5 ครบ และอธิบายผลลัพธ์ของ Step 3 และ Step 4 ให้ผู้สอนฟังได้
- [ ] ส่งตารางจัดหมวดกฎ (แบบฝึกสั้นข้อ 1) ที่ถูกอย่างน้อย 7 จาก 8 ข้อ พร้อมเหตุผล
- [ ] ทำ EX09 และ EX10 ผ่าน exercise test (`enable_exercise_tests 1`) และ baseline suite ยัง `OK`
- [ ] (แนะนำ) ทำ EX14 หรือ EX16 อย่างน้อยหนึ่งข้อ
- [ ] โค้ดที่เขียน: ไม่มี `frappe.db.commit()` ใน service/controller/API, service ทุกตัวที่เขียนหลายครั้งใช้ `@atomic`, ตรวจสิทธิ์ก่อนทางลัด idempotent
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 8 จาก 10 ข้อ
