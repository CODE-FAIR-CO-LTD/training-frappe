# EX19 — เขียน Integration Tests เอง

| | |
| --- | --- |
| ระดับ | ★★★ Advanced |
| บทเรียน | [Lesson 11 — Reports and Testing](../lesson_11.md) |
| เวลาโดยประมาณ | 3–4 ชั่วโมง |
| Branch ที่แนะนำ | `test/ex19-assign-technician-tests` |
| การตรวจ | ผู้สอนรัน test ของคุณกับโค้ดที่ถูก และกับโค้ด **ที่ตั้งใจใส่ bug ไว้** หลายแบบ (mutation check) |

## โจทย์ (Problem statement)

ข้อนี้กลับด้านจากข้ออื่น: **ไม่ต้องเขียน feature** แต่ต้องเขียน **test** ให้ฟังก์ชันที่มีอยู่แล้ว
`assign_technician()` ใน [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py)

Test ที่ดีไม่ใช่ test ที่ "ผ่าน" — test ที่ผ่านเสมอไม่มีประโยชน์
Test ที่ดีคือ test ที่ **fail เมื่อโค้ดผิด** ผู้สอนมีโค้ด `assign_technician()` ฉบับที่มี bug ซ่อนอยู่หลายฉบับ
และจะนำ test ของคุณไปรันกับแต่ละฉบับ — test ของคุณต้อง "จับ" bug ได้ให้มากที่สุด

## Specification ของ `assign_technician(work_order_name, technician)`

ให้เขียน test ครอบคลุมกฎทั้ง 7 ข้อนี้ (นี่คือสเปกที่ทีมตกลงกัน):

| # | กฎ |
| --- | --- |
| R1 | Manager assign ช่างให้ใบ **Draft** → ใบกลายเป็น **Open** และมีช่างคนนั้น (docstatus ยังเป็น 0) |
| R2 | Manager เปลี่ยนช่างของใบ **Open** เป็นอีกคน → ช่างเปลี่ยน, ใบยัง Open |
| R3 | assign ช่างคนเดิมซ้ำ → **ไม่มีการเขียนข้อมูล** (`modified` ไม่เปลี่ยน) |
| R4 | ใบ **In Progress** → `InvalidStatusTransitionError` และช่างเดิมยังอยู่ |
| R5 | ผู้ใช้ role Maintenance Technician เรียก (ทั้งกับใบ Draft และใบ Open ที่ตัวเองเป็นช่าง) → `frappe.PermissionError` |
| R6 | ส่ง user ที่ไม่ใช่ช่าง → `InvalidTechnicianError` และใบ **ไม่เปลี่ยนเลย** (ยัง Draft, ไม่มีช่าง) |
| R7 | เมื่อใบถูก release → enqueue job `factory_training.maintenance_management.jobs.notifications.notify_technician_assignment` **1 ครั้ง** ด้วย `enqueue_after_commit=True` และ `work_order_name` ถูกต้อง |

## Requirements

1. สร้างไฟล์ `factory_training/maintenance_management/tests/test_assign_technician.py`
   (เป็น test ปกติ ไม่ใช่ exercise test — เพราะทดสอบโค้ดที่มีอยู่แล้ว จึง **ต้องผ่าน** บนโค้ดปัจจุบัน)
2. class สืบทอด `MaintenanceTestCase` จาก
   [`tests/utils.py`](../../../factory_training/maintenance_management/tests/utils.py) และใช้ helper ที่มีอยู่
   (`make_work_order`, `make_started_work_order`, `self.set_user`, ผู้ใช้ `self.manager`, `self.technician` ...)
3. อย่างน้อย 1 test ต่อ 1 กฎ ชื่อ test บอกพฤติกรรม (เช่น `test_assigning_a_draft_releases_it`)
4. ทุก action รันในนาม user จริง (`with self.set_user(...)`) — ห้ามทดสอบเป็น Administrator ยกเว้นตอนเตรียมข้อมูล
5. ตรวจผลจาก **ฐานข้อมูล** (`frappe.db.get_value`) ไม่ใช่แค่จาก object ที่ฟังก์ชันคืนมา
6. ไม่ commit, ไม่พึ่ง sample data, ไม่พึ่งลำดับการรัน test
7. ห้ามแก้ `maintenance_service.py` ในข้อนี้

## พฤติกรรมที่คาดหวัง (Expected behavior)

```bash
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_assign_technician
# ... OK  (บนโค้ดที่ถูกต้อง)
```

ผู้สอนจะสลับ `maintenance_service.py` เป็นฉบับที่มี bug ทีละฉบับ แล้วรันคำสั่งเดียวกัน:
ทุกฉบับควรทำให้ test ของคุณ **FAIL อย่างน้อย 1 ข้อ**

## ไฟล์ที่เกี่ยวข้อง (Relevant files)

- โค้ดที่ทดสอบ: `assign_technician()`, `create_work_order()` ใน
  [`services/maintenance_service.py`](../../../factory_training/maintenance_management/services/maintenance_service.py)
- controller ที่ทำงานร่วม: [`maintenance_work_order.py`](../../../factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py) (`validate_assigned_technician`, `on_update`)
- ตัวอย่าง test ที่ดี: [`tests/test_workflow.py`](../../../factory_training/maintenance_management/tests/test_workflow.py),
  [`tests/test_jobs.py`](../../../factory_training/maintenance_management/tests/test_jobs.py) (mock `frappe.enqueue`)
- [`docs/TESTING_GUIDE.md`](../../TESTING_GUIDE.md)

## Hints

<details><summary>Hint 1 — คิดแบบ "ถ้าโค้ดผิดแบบนี้ test ไหนจะจับได้?"</summary>

ไล่ทีละบรรทัดของ `assign_technician()` แล้วถามว่า "ถ้าลบบรรทัดนี้ / กลับเงื่อนไขนี้ / ลืม if นี้ test ไหนของฉันจะ fail?"
ถ้าตอบไม่ได้ แสดงว่ายังขาด test
</details>

<details><summary>Hint 2 — R3 วัดอย่างไรว่า "ไม่มีการเขียน"</summary>

`doc.save()` ทุกครั้งจะอัปเดต `modified` แม้ข้อมูลไม่เปลี่ยน อ่าน `modified` จากฐานข้อมูลก่อนและหลังแล้วเปรียบเทียบ
(ระวังชนิดข้อมูล: string vs datetime — ใช้ `frappe.utils.get_datetime()`)
</details>

<details><summary>Hint 3 — R5 ทำไมต้องทดสอบทั้ง Draft และ Open</summary>

ช่างมีสิทธิ์ `write` บนใบงานที่ตัวเองเป็นช่าง แต่ไม่มีสิทธิ์แก้ฟิลด์ permlevel 1 (`assigned_technician`)
ถ้าโค้ดลืมตรวจ permlevel, Frappe จะ "รีเซ็ตค่าเงียบ ๆ" แทนการ error — กรณีใบ Open จะไม่มี error เลย!
ใบ Draft อาจ error ด้วยเหตุผลอื่น ดังนั้นทดสอบแค่ Draft อาจทำให้คุณพลาด bug นี้
</details>

<details><summary>Hint 4 — R7 กับ enqueue_after_commit</summary>

ใน test, job ที่ `enqueue_after_commit=True` จะไม่รันจริง ใช้ `unittest.mock.patch("frappe.enqueue")`
แล้วกรอง `call_args_list` เฉพาะ call ที่ `args[0]` เป็น path ของ notify job
</details>

## เกณฑ์ผ่าน (Acceptance criteria)

- [ ] test ทั้งหมดผ่านบนโค้ดปัจจุบัน
- [ ] ครอบคลุม R1–R7 (ระบุหมายเลขกฎใน docstring หรือคอมเมนต์ของแต่ละ test)
- [ ] จับ bug ของผู้สอนได้ทุกฉบับ (ผู้สอนแจ้งผลใน code review)
- [ ] test อ่านง่าย: Arrange / Act / Assert ชัดเจน ไม่มีโค้ดซ้ำมากเกินไป
- [ ] `ruff check` ผ่าน

## Test scenarios

ให้คุณเป็นคนออกแบบเองตามตาราง R1–R7 — นั่นคือแบบฝึกหัดข้อนี้
คำสั่งรัน:

```bash
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_assign_technician
```
