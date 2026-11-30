# Lesson 10: Hooks and Background Jobs

> ระยะเวลาโดยประมาณ: 1 วัน
> ก่อนเริ่มบทนี้ควรผ่าน Lesson 03 (Controllers), Lesson 06 (Permissions) และ Lesson 07 (Service layer / transactions)

---

## 1. วัตถุประสงค์ (Learning Objectives)

เมื่อจบบทนี้ ผู้เรียนจะสามารถ:

1. อ่าน `hooks.py` และอธิบายได้ว่า hook แต่ละตัวที่แอปนี้ใช้ทำงาน **เมื่อไร** และ **ทำไม** ต้องมี
2. ใช้ `doc_events` เพื่อตอบสนองต่อเหตุการณ์ของ DocType ที่ **ไม่ใช่ของเรา** (เช่น `User` ของ Frappe core) และอธิบายว่าทำไม **ห้ามแก้ไฟล์ของ Frappe core**
3. ตั้งเวลางานด้วย `scheduler_events` (daily, cron) และรันงานตามเวลาด้วยมือเพื่อทดสอบ
4. ใช้ `frappe.enqueue()` อย่างถูกต้อง: เลือก queue, ตั้ง `job_id` + `deduplicate`, และเข้าใจ **ทำไม** ต้องใช้ `enqueue_after_commit=True`
5. อธิบายสถาปัตยกรรม worker (Redis queue, short/default/long) และแก้ปัญหา "job ไม่ทำงาน" เบื้องต้น
6. บันทึกและอ่าน error ของ background job (`frappe.log_error`, Error Log) และเขียน job ที่ "พังทีละรายการ ไม่พังทั้งก้อน"

---

## 2. แนวคิด (Concepts)

### 2.1 Hooks คือ "จุดเสียบปลั๊ก" ของแอป

Frappe เป็น framework ที่หลายแอปอยู่บน bench เดียวกัน (frappe, factory_training, อาจมี erpnext ฯลฯ) ถ้าแอปของเราต้องการเปลี่ยนพฤติกรรมของ framework หรือของแอปอื่น วิธีที่ **ผิด** คือแก้ไฟล์ใน `apps/frappe/...` เพราะ:

- การแก้จะ **หายทันที** ที่รัน `bench update` (git pull ทับ)
- กระทบ **ทุกแอป** และทุก site บน bench
- ไม่มีใครรู้ว่าเคยแก้ (ไม่อยู่ใน repo ของเรา) — debug ไม่ได้, review ไม่ได้

วิธีที่ **ถูก** คือประกาศใน `hooks.py` ของแอปเรา ว่า "เมื่อเกิดเหตุการณ์ X ให้เรียกฟังก์ชัน Y ของฉัน" Frappe อ่าน hooks ของทุกแอปตอนเริ่มทำงานแล้วเรียกฟังก์ชันตาม dotted path ที่เราระบุ

```mermaid
flowchart LR
    E[เหตุการณ์ใน Frappe<br/>เช่น User ถูก save] --> H{frappe.get_hooks}
    H --> F1[hooks.py ของ frappe]
    H --> F2[hooks.py ของ factory_training]
    F2 --> FN["factory_training....events.user.on_user_update(doc, method)"]
```

### 2.2 ทัวร์ `hooks.py` ของแอปนี้

เปิด [`factory_training/hooks.py`](../../factory_training/hooks.py) คู่กับตารางนี้:

| Hook | ทำงานเมื่อ | ทำไมแอปนี้ต้องใช้ |
|---|---|---|
| `app_name`, `app_title`, `app_publisher`, ... | bench อ่าน metadata | ข้อมูลประจำแอป |
| `required_apps = []` | ตอน install | ประกาศว่าแอปนี้ต้องการแค่ Frappe (ไม่ต้องมี ERPNext) |
| `export_python_type_annotations = True` | บันทึก DocType ใน developer mode | ให้ Frappe เขียน type hints (`# begin: auto-generated types`) ลง controller → IDE auto-complete |
| `after_install` | หลัง `install-app` ครั้งแรก | สร้าง roles และค่าเริ่มต้นของ Maintenance Settings ([`setup/install.py`](../../factory_training/setup/install.py)) |
| `after_migrate` | หลัง `bench migrate` ทุกครั้ง | ตรวจว่า roles ยังอยู่ (ต้อง idempotent — รันซ้ำได้) |
| `fixtures` | `bench export-fixtures` / `bench migrate` | ส่ง Workflow, Workflow State, Workflow Action Master ไปพร้อมแอป (Lesson 08) |
| `permission_query_conditions` | ทุก list query ของ Maintenance Work Order | ช่างเห็นเฉพาะงานของตัวเองใน list (Lesson 06) |
| `has_permission` | เปิด/บันทึกเอกสารทีละใบ | ช่างเปิดงานของคนอื่นไม่ได้แม้รู้ชื่อเอกสาร (Lesson 06) |
| `doc_events` | event ของ DocType ใดก็ได้ | ตอบสนองเมื่อ `User` ถูกปิดใช้งาน (ข้อ 2.3) |
| `scheduler_events` | ตามเวลา (scheduler) | แจ้งเตือนเครื่องจักรที่ใกล้ถึงรอบบำรุงรักษา (ข้อ 2.4) |
| `website_route_rules` | ทุก request ไปที่ `/maintenance/...` | ส่งให้ `www/maintenance.py` เพื่อให้ Vue router จัดการ (Lesson 09) |
| `before_tests` | ก่อน `bench run-tests` | สร้าง roles/ค่าตั้งต้นที่ test ต้องใช้ |

> เคล็ดลับ: ทุกครั้งที่เจอ dotted path ใน hooks.py ให้ลองเปิดไฟล์นั้นจริง ๆ ถ้า path ผิด Frappe จะ error ตอนเรียก (`ModuleNotFoundError` / `AttributeError`) ไม่ใช่ตอน start

### 2.3 `doc_events` — ตอบสนองต่อเอกสารของแอปอื่น

[`events/user.py`](../../factory_training/maintenance_management/events/user.py):

```python
def on_user_update(doc, method=None):
	"""When a technician account is disabled, tell the managers which work must be re-assigned."""
	if doc.enabled or not doc.has_value_changed("enabled"):
		return

	open_work_orders = frappe.get_all(
		MAINTENANCE_WORK_ORDER,
		filters={
			"assigned_technician": doc.name,
			"docstatus": 0,
			"status": ["in", [WorkOrderStatus.OPEN, WorkOrderStatus.IN_PROGRESS]],
		},
		pluck="name",
	)
	if not open_work_orders:
		return

	frappe.enqueue(
		"factory_training.maintenance_management.jobs.notifications.notify_managers_about_disabled_technician",
		queue="short",
		enqueue_after_commit=True,
		user=doc.name,
		work_orders=open_work_orders,
	)
```

ประเด็นที่ควรสังเกต:

1. **ลายเซ็น** ของ handler คือ `(doc, method)` — `doc` คือเอกสาร User ที่กำลังถูก save, `method` คือชื่อ event (`"on_update"`)
2. **ออกเร็วที่สุด** ถ้าไม่เกี่ยว (`if doc.enabled or not doc.has_value_changed("enabled"): return`) — hook นี้ทำงานทุกครั้งที่ใครก็ตาม save User (เปลี่ยนรูปโปรไฟล์ก็ใช่) ต้องเบา
3. งานที่ช้า (สร้าง notification ให้ผู้จัดการทุกคน) ถูก **ส่งไป background** ไม่ทำใน request ของ admin ที่กดปิด user

**เมื่อไรใช้ `doc_events` และเมื่อไรใช้ controller?**

| สถานการณ์ | ใช้ |
|---|---|
| DocType เป็นของแอปเรา (Machine, Work Order) | เขียนใน controller (`machine.py`, ...) — คนอ่านโค้ดคาดหวังว่าจะเจอที่นั่น |
| DocType เป็นของแอปอื่น (User, ToDo, File, Customer ของ ERPNext) | `doc_events` |
| ต้องการให้ทำงานกับ **ทุก** DocType (เช่น audit log) | `doc_events = {"*": {...}}` (ใช้ด้วยความระวัง — ทำงานทุกการบันทึกในระบบ) |
| ต้องการเปลี่ยนพฤติกรรมของ method ในคลาสของแอปอื่นทั้งคลาส | `override_doctype_class` (ทางเลือกสุดท้าย — ผูกแน่นกับโค้ดของแอปอื่น) |

### 2.4 Scheduler events

[`jobs/maintenance_reminders.py`](../../factory_training/maintenance_management/jobs/maintenance_reminders.py) ลงทะเบียนไว้ใน hooks:

```python
scheduler_events = {
	"daily": [
		"factory_training.maintenance_management.jobs.maintenance_reminders.send_upcoming_maintenance_reminders",
	],
}
```

ตัวเลือกความถี่: `all` (ทุก ~4 นาที), `hourly`, `daily`, `weekly`, `monthly`, รุ่น `*_long` สำหรับงานยาว (รันใน queue long) และ `cron` เช่น `{"cron": {"0 7 * * 1-5": [...]}}` = 07:00 วันจันทร์–ศุกร์

สิ่งที่ต้องรู้:

- Scheduler ต้อง **เปิด** บน site: `bench --site <site> enable-scheduler` (site ทดสอบ `ft-test.localhost` ปิดไว้ — ถูกต้องแล้ว)
- Frappe สร้างเอกสาร **Scheduled Job Type** ให้ทุกรายการใน `scheduler_events` (ดูที่ `/app/scheduled-job-type`) และบันทึกการรันใน **Scheduled Job Log**
- **ฟังก์ชันที่ scheduler เรียกต้องเร็ว** เพราะ scheduler รัน event ของทุกแอปต่อกัน แอปนี้จึงแยกเป็นสองฟังก์ชัน:

```python
def send_upcoming_maintenance_reminders() -> None:
	"""Scheduler entry point. Finds due machines and queues ONE job for all of them."""
	settings = frappe.get_cached_doc(MAINTENANCE_SETTINGS)
	if not settings.enable_maintenance_reminders:
		return

	machines = get_machines_due_for_maintenance(days_ahead=settings.reminder_days_before)
	if not machines:
		return

	frappe.enqueue(
		"factory_training.maintenance_management.jobs.maintenance_reminders.create_maintenance_reminders",
		queue="long",
		job_id=f"factory_training::maintenance_reminders::{today()}",
		deduplicate=True,
		machine_names=[m.name for m in machines],
	)
```

- ค่าที่ปรับได้ (จำนวนวันล่วงหน้า, เปิด/ปิด) อยู่ใน Single DocType **Maintenance Settings** ไม่ hard-code

### 2.5 `frappe.enqueue()` และ workers

```mermaid
sequenceDiagram
    participant Web as Web request / scheduler
    participant R as Redis queue
    participant W as Worker (bench worker)
    participant DB as MariaDB
    Web->>DB: บันทึกเอกสาร (ยังไม่ commit)
    Web->>Web: frappe.enqueue(..., enqueue_after_commit=True) → เก็บไว้ในรายการ after_commit
    Web->>DB: COMMIT
    Web->>R: ส่ง job (หลัง commit เท่านั้น)
    W->>R: ดึง job
    W->>DB: โหลดข้อมูล (เห็นข้อมูลที่ commit แล้ว)
    W->>DB: ทำงาน แล้ว COMMIT (หรือ rollback + Error Log ถ้าพัง)
```

พารามิเตอร์ที่ใช้ในแอปนี้:

| พารามิเตอร์ | ความหมาย | ตัวอย่าง |
|---|---|---|
| `method` (ตัวแรก) | dotted path ของฟังก์ชัน (string ดีกว่าส่ง function object — อ่าน log ง่าย) | `"factory_training....notify_request_decision"` |
| `queue` | `short` / `default` (timeout 300 วินาที) / `long` (1500 วินาที) | แจ้งเตือนสั้น ๆ ใช้ `short`, งานทั้งโรงงานใช้ `long` |
| `enqueue_after_commit=True` | ส่ง job **หลัง** transaction commit เท่านั้น | ใน `on_submit` ของ Maintenance Request |
| `job_id` + `deduplicate=True` | ถ้า job id เดียวกันยังรอ/กำลังทำ จะไม่ส่งซ้ำ | reminder รายวัน |
| `**kwargs` | ส่งเป็น argument ของฟังก์ชัน (ต้อง serialize ได้ — ส่ง **ชื่อ** เอกสาร ไม่ส่ง Document object) | `request_name=self.name` |

**ทำไมต้อง `enqueue_after_commit=True`?** ดู `on_submit` ของ [`maintenance_request.py`](../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py):

```python
	def on_submit(self):
		# Side effects go *after* the data is valid and written. enqueue_after_commit=True
		# means: send the notification only if the whole transaction commits. If anything
		# later in this request fails and rolls back, nobody is notified about a decision
		# that never happened.
		frappe.enqueue(
			"factory_training.maintenance_management.jobs.notifications.notify_request_decision",
			queue="short",
			enqueue_after_commit=True,
			request_name=self.name,
		)
```

ถ้า **ไม่** ใช้ after-commit จะเกิดปัญหาสองแบบ:

1. **แจ้งเตือนสิ่งที่ไม่เคยเกิด** — job ถูกส่งไปแล้ว แต่ขั้นต่อมาใน request เดียวกันพัง → rollback → ผู้ขอได้ข้อความ "อนุมัติแล้ว" ทั้งที่คำขอยังไม่ถูกอนุมัติ
2. **Race condition** — worker อาจหยิบ job ไปทำ **ก่อน** web request commit → worker อ่าน DB ไม่เจอข้อมูลใหม่ (หรือเจอค่าเก่า)

**Job อ่าน DB ตอนที่มันรัน ไม่ใช่ตอนที่ถูกส่ง** สิ่งที่บอก "ช่วงเวลาที่ส่ง" (ใครเป็นคน assign) จึงต้องส่งเป็น argument:

```python
			frappe.enqueue(
				"factory_training.maintenance_management.jobs.notifications.notify_technician_assignment",
				queue="short",
				enqueue_after_commit=True,
				work_order_name=self.name,
				assigned_by=frappe.session.user,   # ถ้าอ่าน modified_by ใน job อาจได้คนที่แก้ทีหลัง
			)
```

### 2.6 Worker ไม่เห็นโค้ดใหม่ (ปัญหาจริงที่เจอตอนสร้างแอปนี้)

Worker เป็น process ที่รันค้างไว้ มัน import โค้ดตอนเริ่มทำงาน ถ้าคุณ `install-app` หรือแก้โค้ด job หลังจาก worker เริ่มแล้ว job จะพังด้วย `ModuleNotFoundError: No module named 'factory_training'` หรือยังใช้โค้ดเก่า

วิธีแก้:

- bench ปกติ: `bench restart` (production) หรือหยุดแล้วรัน `bench start` ใหม่ (development)
- Frappe Manager: `docker restart fm__factory-training_localhost__short-worker fm__factory-training_localhost__long-worker fm__factory-training_localhost__schedule`
- job ที่พังไปแล้ว ดูได้ที่ `/app/rq-job` (สถานะ failed) หรือ `bench --site <site> show-pending-jobs`

### 2.7 Error logging — พังทีละรายการ ไม่พังทั้งก้อน

```python
	for machine in machines:
		# A savepoint per machine: if one machine fails half-way, undo only that machine's
		# writes and keep the reminders that were already created for the others.
		frappe.db.savepoint("machine_reminder")
		try:
			notify_machine_due(machine, managers)
			result["notified"] += 1
		except Exception:
			frappe.db.rollback(save_point="machine_reminder")
			result["failed"] += 1
			frappe.log_error(
				title=f"Maintenance reminder failed for machine {machine.name}",
				reference_doctype="Machine",
				reference_name=machine.name,
			)
	return result
```

- `frappe.log_error(title=...)` บันทึก traceback ปัจจุบันลง DocType **Error Log** (`/app/error-log`) พร้อมอ้างอิงเอกสาร — ใช้ **ภายใน** `except` เพื่อให้ได้ traceback
- savepoint ต่อรายการ: เครื่องที่พังถูก rollback เฉพาะส่วนของมัน เครื่องอื่นยังได้ notification
- **ไม่** ใช้ `except: pass` — error ต้องถูกบันทึกเสมอ
- Job ที่ exception หลุดออกไป Frappe จะ rollback ทั้ง job และบันทึก Error Log ให้อัตโนมัติ — การจับ error เองเหมาะกับงานแบบ "หลายรายการอิสระต่อกัน" เท่านั้น

ตัวอย่างข้อความใน Error Log ที่คุณอาจเจอบน site พัฒนา: **"Failed to send notification email"** — เกิดเพราะยังไม่ได้ตั้ง outgoing Email Account Notification Log (กระดิ่งใน Desk) ยังทำงานปกติ ถ้าต้องการดูอีเมลจริงใน Frappe Manager ให้ตั้ง Email Account ไปที่ Mailpit (`http://factory-training.localhost/mailpit`)

### 2.8 ทดสอบ background job อย่างไร

ใน test ทุกอย่างอยู่ใน transaction ที่จะถูก rollback → job ที่ `enqueue_after_commit=True` **ไม่เคยถูกส่ง** จึงมีสองวิธี ([`tests/test_jobs.py`](../../factory_training/maintenance_management/tests/test_jobs.py)):

1. **เรียกฟังก์ชัน job ตรง ๆ** — มันเป็นฟังก์ชัน Python ธรรมดา: `maintenance_reminders.create_maintenance_reminders([machine])`
2. **Mock `frappe.enqueue`** เพื่อตรวจว่า "จะส่งอะไร":

```python
	def test_scheduler_entry_queues_one_deduplicated_job(self):
		self.make_machine(next_maintenance_date=add_days(today(), 2))
		with patch("frappe.enqueue") as enqueue:
			maintenance_reminders.send_upcoming_maintenance_reminders()

		enqueue.assert_called_once()
		kwargs = enqueue.call_args.kwargs
		self.assertEqual(kwargs["queue"], "long")
		self.assertTrue(kwargs["deduplicate"])
```

---

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant Source Files)

| ไฟล์ | บทบาท |
|---|---|
| [`factory_training/hooks.py`](../../factory_training/hooks.py) | ทุก hook ของแอป |
| [`factory_training/setup/install.py`](../../factory_training/setup/install.py) | `after_install`, `after_migrate`, `before_tests` (idempotent) |
| [`.../events/user.py`](../../factory_training/maintenance_management/events/user.py) | `doc_events` บน User |
| [`.../jobs/maintenance_reminders.py`](../../factory_training/maintenance_management/jobs/maintenance_reminders.py) | scheduler entry + background job + error logging |
| [`.../jobs/notifications.py`](../../factory_training/maintenance_management/jobs/notifications.py) | job สร้าง Notification Log (มี `dedupe_on`) |
| [`.../doctype/maintenance_request/maintenance_request.py`](../../factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py) | `on_submit` → enqueue after commit |
| [`.../doctype/maintenance_work_order/maintenance_work_order.py`](../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) | `on_update` → แจ้งช่าง (ส่ง `assigned_by`) |
| [`.../doctype/maintenance_settings/`](../../factory_training/maintenance_management/doctype/maintenance_settings/) | ค่าตั้งของ reminder |
| [`.../tests/test_jobs.py`](../../factory_training/maintenance_management/tests/test_jobs.py) | test ของ job, scheduler, doc_events, enqueue_after_commit |
| Frappe: `apps/frappe/frappe/utils/background_jobs.py` | `enqueue()` จริง (อ่าน `enqueue_after_commit`, `deduplicate`) |

---

## 4. ขั้นตอนปฏิบัติ (Step-by-step)

> ใช้ site `factory-training.localhost` (scheduler และ workers ทำงานอยู่ใน Frappe Manager) ถ้าใช้ bench ปกติ ต้องเปิด `bench start` ไว้ใน terminal อื่น

### Step 1 — ล่าหา hook (Hook scavenger hunt)

สำหรับทุกบรรทัดใน `hooks.py` ที่เป็น dotted path ให้:

1. เปิดไฟล์และฟังก์ชันปลายทาง
2. เขียนหนึ่งประโยค: "Frappe เรียกฟังก์ชันนี้เมื่อ ... เพื่อ ..."
3. ระบุว่าถ้า **ลบ** hook นี้ออก อะไรจะพัง (เช่น ลบ `has_permission` → ช่างเปิดงานของคนอื่นได้ถ้ารู้ชื่อ)

### Step 2 — ดู doc_events ทำงานจริง

1. Login เป็น `Administrator` เปิด `/app/maintenance-work-order?status=In Progress` จดชื่อช่างของใบที่ In Progress (ใน sample data คือ `ft.tech2@example.com`)
2. เปิด `/app/user/ft.tech2@example.com` → ติ๊ก **Enabled** ออก → Save
3. รอ 2–3 วินาที แล้ว Login เป็น `ft.manager@example.com` → กดกระดิ่ง (Notifications) ควรเห็น "Technician ft.tech2@example.com was disabled. Re-assign work order MWO-..."
4. กลับไปเปิด Enabled ให้ `ft.tech2@example.com` เหมือนเดิม

ถ้าไม่เห็น notification: ดู `/app/rq-job` ว่ามี job failed หรือไม่ (ข้อ 2.6) และดู `/app/error-log`

### Step 3 — รัน scheduled job ด้วยมือ

แบบที่ 1: เรียกฟังก์ชันโดยตรง

```bash
bench --site factory-training.localhost execute \
  factory_training.maintenance_management.jobs.maintenance_reminders.send_upcoming_maintenance_reminders
```

แบบที่ 2: ผ่าน Scheduled Job Type (บันทึก Scheduled Job Log ด้วย)

```bash
bench --site factory-training.localhost trigger-scheduler-event \
  factory_training.maintenance_management.jobs.maintenance_reminders.send_upcoming_maintenance_reminders
```

ตรวจผล:

```bash
bench --site factory-training.localhost execute frappe.get_all \
  --kwargs "{'doctype': 'Notification Log', 'filters': {'document_type': 'Machine'}, 'fields': ['for_user', 'subject']}"
```

ผลลัพธ์ที่คาดหวัง (ตัวอย่างจาก sample data):

```json
[{"for_user": "ft.manager@example.com", "subject": "Machine CNC-002 (CNC Milling Center 2) is due for maintenance on 28-11-2026"},
 {"for_user": "ft.manager@example.com", "subject": "Machine CMP-002 (Screw Air Compressor 2) is due for maintenance on 03-12-2026"}]
```

รันซ้ำอีกรอบ — จำนวน notification **ต้องไม่เพิ่ม** (dedupe ด้วย `dedupe_on=["document_type", "document_name", "subject"]` ใน `notify_machine_due`)

### Step 4 — พิสูจน์ `enqueue_after_commit` ด้วยตาตัวเอง

```bash
bench --site factory-training.localhost console
```

```python
# (ก) enqueue แบบ after commit แล้ว rollback
frappe.enqueue("frappe.log_error", title="TEST after-commit: rolled back", enqueue_after_commit=True)
frappe.db.rollback()

# (ข) enqueue แบบ after commit แล้ว commit
frappe.enqueue("frappe.log_error", title="TEST after-commit: committed", enqueue_after_commit=True)
frappe.db.commit()
```

รอสักครู่ แล้วเปิด `/app/error-log` ควรเห็น **เฉพาะ** "TEST after-commit: committed" — job ของ (ก) ไม่เคยถูกส่งเพราะ transaction ถูก rollback (ลบ Error Log ทดสอบทิ้งได้)

### Step 5 — ทำให้ worker "มองไม่เห็นโค้ด" แล้วแก้ (ทำเฉพาะบนเครื่องฝึก)

1. เพิ่มบรรทัด `print("v2")` ในฟังก์ชัน `notify_request_decision` แล้วอนุมัติคำขอหนึ่งใบใน Desk
2. ดู log ของ worker (Frappe Manager: `fm logs factory-training.localhost` หรือ `docker logs fm__factory-training_localhost__short-worker`) — ยังไม่มี "v2" เพราะ worker ใช้โค้ดเก่า
3. Restart workers (ข้อ 2.6) แล้วลองใหม่ — เห็น "v2"
4. ลบบรรทัด `print` ออก

### Step 6 — รัน test ของ jobs

```bash
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_jobs
```

คาดหวัง: `Ran 9 tests ... OK` เปิด `test_one_failing_machine_is_logged_and_does_not_stop_the_others` แล้วอธิบายว่า `patch.object(..., side_effect=flaky_notify)` จำลองความล้มเหลวอย่างไร

---

## 5. แบบฝึกหัด (Practical Exercises)

### แบบฝึกสั้นในบทเรียน

1. **cron** — เขียน `scheduler_events` (ยังไม่ต้องใส่ในไฟล์จริง) สำหรับ: (ก) ทุกวันทำการ 07:30 (ข) ทุกวันที่ 1 ของเดือน 06:00 (ค) ทุก 15 นาที ตรวจรูปแบบ cron กับเพื่อน
2. **ออกแบบ job ให้ถูก** — ให้โค้ดตัวอย่างนี้:
   ```python
   def on_submit(self):
       frappe.enqueue("myapp.jobs.send_report", doc=self)
   ```
   ระบุปัญหาอย่างน้อย 3 ข้อ (คำใบ้: ส่ง Document object, ไม่ after-commit, ไม่ระบุ queue, ข้อมูล "ใครส่ง") แล้วเขียนเวอร์ชันที่ถูกต้อง
3. **doc_events wildcard** — อธิบายว่า `doc_events = {"*": {"on_update": "..."}}` ทำงานบ่อยแค่ไหน และต้องระวังอะไร

### แบบฝึกหัดหลัก

| ID | ระดับ | หัวข้อ | ไฟล์ |
|---|---|---|---|
| EX13 | Intermediate | `Machine.total_maintenance_cost` อัปเดตด้วย job ที่ enqueue หลัง commit เมื่อ Work Order submit/cancel | [ex13-machine-total-cost-background-job.md](practice/ex13-machine-total-cost-background-job.md) |
| EX18 | Advanced | scheduler รายสัปดาห์แจ้งผู้จัดการเรื่องใบสั่งงานที่เลยกำหนด พร้อม dedupe | [ex18-overdue-work-order-notifications.md](practice/ex18-overdue-work-order-notifications.md) |

---

## 6. ผลลัพธ์ที่คาดหวัง (Expected Output)

- Step 1: ตาราง hook → ฟังก์ชัน → เหตุผล → ผลถ้าลบ ครบทุก hook
- Step 2: ผู้จัดการได้ notification เมื่อปิดใช้งานช่างที่มีงานค้าง
- Step 3: Notification Log สำหรับเครื่องที่ถึงรอบ และรันซ้ำไม่เพิ่ม
- Step 4: เห็นเฉพาะ Error Log ของกรณีที่ commit
- Step 5: เข้าใจและแก้ปัญหา worker ใช้โค้ดเก่าได้
- Step 6: `Ran 9 tests ... OK`

---

## 7. ข้อผิดพลาดที่พบบ่อย (Common Mistakes)

| ข้อผิดพลาด | ผลที่เกิด | วิธีที่ถูก |
|---|---|---|
| แก้ไฟล์ใน `apps/frappe/` เพื่อเพิ่มพฤติกรรม | หายเมื่อ `bench update`, กระทบทุกแอป | ใช้ hooks (`doc_events`, `override_whitelisted_methods`, ...) |
| ใช้ `doc_events` กับ DocType ของเราเอง | logic กระจัดกระจาย หาไม่เจอ | เขียนใน controller |
| handler ของ doc_events ทำงานหนักทุกครั้ง | ทุกการ save User ช้าลง | ออกจากฟังก์ชันให้เร็วที่สุด + ส่งงานหนักไป background |
| enqueue โดยไม่ `enqueue_after_commit=True` ใน hook ของเอกสาร | แจ้งเตือนสิ่งที่ถูก rollback, worker อ่านข้อมูลยังไม่ commit | ใช้ after commit |
| ส่ง Document object เป็น argument ของ job | serialize ใหญ่/ผิดพลาด, ข้อมูลเก่า | ส่งชื่อเอกสาร แล้วโหลดใหม่ใน job |
| อ่าน `modified_by` ใน job เพื่อหา "คนทำ" | ได้คนที่แก้ทีหลัง | ส่ง `assigned_by=frappe.session.user` ตอน enqueue |
| scheduler function ทำงานหนักเอง | ดีเลย์ scheduled event ของทุกแอป | scheduler แค่ตัดสินใจ แล้ว enqueue งานไป queue long |
| ไม่ restart worker หลัง install/แก้โค้ด | `ModuleNotFoundError` / ใช้โค้ดเก่า | `bench restart` / restart worker containers |
| `except Exception: pass` ใน job | error หายเงียบ | `frappe.log_error(...)` + savepoint ต่อรายการ |
| ทดสอบ job โดยรอให้ worker ทำงานใน test | job ไม่เคยรัน (rollback) → test หลอก | เรียกฟังก์ชันตรง ๆ หรือ mock `frappe.enqueue` |
| ลืม `job_id` + `deduplicate` กับงานตามเวลา | job ซ้อนกันเมื่อรอบก่อนยังไม่เสร็จ | ตั้ง `job_id` ตามวัน + `deduplicate=True` |

---

## 8. คำถามทบทวน (Knowledge Check)

1. ทำไมการแก้ไฟล์ `apps/frappe/frappe/core/doctype/user/user.py` เพื่อแจ้งผู้จัดการเมื่อช่างถูกปิดใช้งาน จึงเป็นวิธีที่ผิด? ให้เหตุผลอย่างน้อย 3 ข้อ
2. `doc_events` กับเมธอดใน controller ต่างกันอย่างไร? เมื่อไรควรเลือกแต่ละแบบ?
3. อธิบายปัญหาที่อาจเกิดขึ้น 2 แบบ ถ้า `on_submit` ของ Maintenance Request ใช้ `frappe.enqueue(...)` โดยไม่มี `enqueue_after_commit=True`
4. ทำไม `send_upcoming_maintenance_reminders()` ไม่สร้าง notification เอง แต่ enqueue อีก job หนึ่ง? `job_id` และ `deduplicate=True` ช่วยอะไร?
5. Queue `short`, `default`, `long` ต่างกันอย่างไร? งานแจ้งเตือนผู้จัดการ 1 ข้อความควรอยู่ queue ไหน?
6. คุณติดตั้งแอปใหม่บน bench ที่ worker ทำงานอยู่ แล้ว job ทุกตัวของแอปพังด้วย `ModuleNotFoundError` สาเหตุคืออะไรและแก้อย่างไร?
7. ทำไม `create_maintenance_reminders()` ใช้ savepoint ต่อเครื่องจักร แทนที่จะปล่อยให้ exception หลุดออกไป? ข้อดีข้อเสียคืออะไร?
8. ใน test ทำไม job ที่ enqueue แบบ after-commit จึงไม่ถูกเรียก? มีวิธีทดสอบอย่างไรบ้าง?
9. `after_migrate` hook ต้องมีคุณสมบัติอะไร? ทำไม?
10. ถ้า Notification Log ถูกสร้างแล้วแต่ไม่มีอีเมลส่งออก และ Error Log มี "Failed to send notification email" แปลว่าอะไร และระบบยังทำงานถูกต้องหรือไม่?

---

## 9. เกณฑ์การผ่าน (Completion Criteria)

- [ ] ส่งตาราง hook scavenger hunt (Step 1) ที่ครบและถูกต้อง
- [ ] ทำ Step 2–4 สำเร็จ และอธิบายผลของ Step 4 ได้ว่าทำไม job ของกรณี rollback ไม่ทำงาน
- [ ] ทำ EX13 ผ่าน exercise test และ baseline suite ยัง `OK`
- [ ] (แนะนำ) ทำ EX18
- [ ] โค้ดที่เขียน: ทุก enqueue ใน hook ของเอกสารใช้ `enqueue_after_commit=True`, ส่งชื่อเอกสารแทน object, มีการ log error
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 8 จาก 10 ข้อ
