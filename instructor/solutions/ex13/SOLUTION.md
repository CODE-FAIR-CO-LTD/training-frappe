# EX13 — เฉลย: ต้นทุนซ่อมสะสมของเครื่องจักรด้วย Background Job

> สำหรับผู้สอนเท่านั้น

## ไฟล์ของเฉลย

| ไฟล์ | ประเภท |
| --- | --- |
| `factory_training/maintenance_management/jobs/machine_costs.py` | ใหม่ |
| `factory_training/maintenance_management/doctype/machine/machine.json` | แก้ baseline (เพิ่มฟิลด์, เปลี่ยน `modified`) |
| `factory_training/maintenance_management/doctype/machine/machine.py` | แก้ baseline (type hint ใน auto-generated block) |
| `factory_training/maintenance_management/doctype/maintenance_work_order/maintenance_work_order.py` | แก้ baseline (`on_submit`, `on_cancel`, `queue_machine_cost_update`) |

ไฟล์ที่แก้ baseline ถูกสร้างโดย [`../regenerate_solution_files.py`](../regenerate_solution_files.py) จาก baseline ปัจจุบัน
ดูส่วนที่เปลี่ยนจริงใน [`changes.diff`](changes.diff)

```bash
python3 instructor/solutions/regenerate_solution_files.py     # ถ้า baseline เปลี่ยนหลังจากสร้างเฉลย
cp -R instructor/solutions/ex13/files/. ./
bench --site ft-test.localhost migrate
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex13_machine_total_cost
```

## แนวคิดของคำตอบที่ถูก

1. **enqueue เฉพาะ `on_submit` และ `on_cancel`** — ต้นทุนนับเฉพาะใบที่ `docstatus = 1`
   การ save draft ไม่ทำให้ยอดเปลี่ยน การ enqueue ทุกครั้งที่ save คือการเปลือง worker
2. **`enqueue_after_commit=True`** — ถ้า enqueue ทันที worker อาจหยิบ job ไปรัน *ก่อน* ที่ transaction ของช่างจะ commit
   job จะอ่านข้อมูลเก่า (ใบงานยังไม่ submit) และคำนวณยอดผิด หรือถ้า request ล้มเหลวและ rollback ก็จะมี job ที่ไม่ควรเกิด
3. **คำนวณใหม่ทั้งก้อน (`SUM`) ไม่ใช่ `+= total_cost`** — ทำให้ job idempotent: รันซ้ำ/รันสลับลำดับ/retry ได้ผลเดียวกัน
   แบบ `+=` จะนับซ้ำเมื่อ RQ retry และไม่รองรับการ cancel
4. **`frappe.db.set_value(..., update_modified=False)`** — ค่าเป็นสถิติที่ระบบคำนวณ ไม่ใช่การแก้ไขของผู้ใช้
   ถ้าเปลี่ยน `modified` ผู้จัดการที่เปิดฟอร์ม Machine ค้างไว้จะ save ไม่ได้ ("Document has been modified after you have opened it")
   และไม่ต้องการ `validate()`/Version สำหรับตัวเลขที่ derive ได้
5. **ตรวจว่าเครื่องยังอยู่** — job รันทีหลัง request; record อาจถูกลบไปแล้ว
6. ไม่มี `frappe.db.commit()` — RQ worker ของ Frappe commit ให้เมื่อ job จบโดยไม่มี exception

## ขั้นตอน

1. เพิ่มฟิลด์ผ่าน `/app/doctype/Machine` (developer mode) → Save (Frappe เขียน JSON + type hints ให้)
2. เขียน `jobs/machine_costs.py` และทดสอบด้วย `bench console`: `update_machine_total_cost("CNC-001")`
3. เพิ่ม enqueue ใน controller
4. `bench migrate`, รัน exercise test
5. ทดลองจริงบน dev site: ปิดงาน 1 ใบ → รอ worker → ดูฟอร์ม Machine (ถ้า job ไม่รัน: restart worker)

## ตัวอย่างคำตอบที่ผิด

### ผิดแบบที่ 1 — คำนวณใน `on_update` แบบ synchronous

```python
def on_update(self):
    total = frappe.db.sql("select sum(total_cost) from ...")[0][0]
    machine = frappe.get_doc("Machine", self.machine)
    machine.total_maintenance_cost = total
    machine.save()
```

ปัญหา: (1) ไม่ใช่ background job (2) รันทุกครั้งที่ save draft (3) `machine.save()` โดยช่าง → PermissionError
(ช่างไม่มีสิทธิ์เขียน Machine) หรือถ้าใส่ `ignore_permissions` ก็ยังเปลี่ยน `modified` และสร้าง Version ทุกครั้ง
(4) ตอน `on_update` ของการ submit, `docstatus` ใหม่ยังอยู่ใน transaction เดียวกัน — ถูก แต่ถ้าย้ายไป job ที่ไม่ after_commit จะอ่านค่าเก่า

### ผิดแบบที่ 2 — enqueue โดยไม่มี `enqueue_after_commit`

```python
frappe.enqueue("...update_machine_total_cost", machine=self.machine)
```

race condition: worker อาจเร็วกว่า commit — test ตรวจ kwarg นี้

### ผิดแบบที่ 3 — บวกเพิ่ม

```python
frappe.db.set_value("Machine", machine, "total_maintenance_cost", current + work_order.total_cost)
```

ไม่ idempotent, cancel ไม่ถูกหัก, retry แล้วนับซ้ำ

## Code review checklist

- [ ] enqueue ด้วย path string, `enqueue_after_commit=True`, ส่ง `machine` เป็น kwarg
- [ ] job: `exists` check, SUM ใหม่ทั้งก้อน, `update_modified=False`, ไม่ commit
- [ ] ฟิลด์ read only และไม่ถูก copy (`no_copy`)
- [ ] JSON ถูก export จาก Desk หรือ `modified` ถูกเปลี่ยน

## เกณฑ์ให้คะแนน (10)

| ส่วน | คะแนน |
| --- | --- |
| Exercise test ผ่าน | 4 |
| ใช้ enqueue_after_commit + จุด enqueue ถูก (submit/cancel) | 2 |
| job idempotent + ไม่แตะ modified | 2 |
| อธิบายใน PR ได้ว่าทำไมต้องเป็น job และทำไม after commit | 2 |
