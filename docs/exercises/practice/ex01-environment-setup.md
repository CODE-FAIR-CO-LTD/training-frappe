# EX01 — เตรียม Environment และสำรวจแอป Factory Training

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Beginner | [Lesson 01](../lesson_01.md) | 2–3 ชั่วโมง | ไม่ต้องสร้าง branch (ยังไม่แก้โค้ด) |

## โจทย์ (Problem Statement)

คุณเพิ่งเข้าร่วมทีมพัฒนาระบบซ่อมบำรุงของโรงงาน ก่อนจะเขียนโค้ดบรรทัดแรก คุณต้องมีเครื่องที่รันระบบได้จริง
และเข้าใจว่าระบบทำอะไรอยู่แล้วบ้าง หัวหน้าทีมขอให้คุณ:

1. ติดตั้ง Bench, สร้าง Site และติดตั้งแอป `factory_training`
2. โหลดข้อมูลตัวอย่าง (ข้อมูลสมมติทั้งหมด) แล้วลองใช้ระบบในบทบาทต่าง ๆ
3. ใช้ `bench console` อ่านข้อมูลด้วย Frappe ORM
4. รัน automated tests ชุด baseline ให้ผ่าน

แบบฝึกหัดนี้ไม่มี exercise test อัตโนมัติ — ใช้ **Self-check checklist** ด้านล่างแทน แล้วให้ผู้สอนตรวจ

## ข้อกำหนด (Requirements)

1. มี bench ที่ใช้ Frappe Framework **version-16** (Python 3.14, Node 24, MariaDB, Redis)
   - ใช้ Frappe Manager (`fm`) หรือ `bench init` แบบปกติก็ได้ — ดูขั้นตอนใน [GETTING_STARTED.md](../../GETTING_STARTED.md)
2. มี site สำหรับพัฒนา (ตัวอย่างในเอกสารนี้: `factory-training.localhost`) ที่เปิด `developer_mode`
3. มี site แยกสำหรับรัน test (ตัวอย่าง: `ft-test.localhost`) ที่ตั้ง `allow_tests` เป็น true
4. ติดตั้งแอป `factory_training` บนทั้งสอง site
5. โหลดข้อมูลตัวอย่างบน **dev site เท่านั้น** (ห้ามโหลดบน test site — test ต้องสร้างข้อมูลของตัวเอง)
6. ทดลองล็อกอินอย่างน้อย 3 บทบาท: Maintenance User, Maintenance Technician, Maintenance Manager

## พฤติกรรมที่คาดหวัง (Expected Behavior)

- เปิด `http://factory-training.localhost/app/machine` แล้วเห็นเครื่องจักรตัวอย่าง (เช่น `CNC-001`, `PRS-001`)
- เมื่อล็อกอินเป็น `ft.operator1@example.com` จะเห็นเฉพาะ Maintenance Request ที่ตัวเองสร้าง
- เมื่อล็อกอินเป็น `ft.tech1@example.com` จะเห็นเฉพาะ Work Order ที่ถูก assign ให้ตัวเอง
- เมื่อล็อกอินเป็น `ft.manager@example.com` จะเห็นปุ่ม Workflow (Actions) เช่น **Approve / Reject** บน Request ที่สถานะ Open
- `bench run-tests` ของแอปจบด้วย `OK` (exercise tests จะแสดงเป็น skipped)

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

| ไฟล์ | ใช้ทำอะไร |
|---|---|
| [`factory_training/hooks.py`](../../../factory_training/hooks.py) | จุดที่แอปเชื่อมกับ Framework |
| [`factory_training/setup/sample_data.py`](../../../factory_training/setup/sample_data.py) | สร้างข้อมูลตัวอย่าง + ผู้ใช้สำหรับฝึก |
| [`factory_training/maintenance_management/doctype/`](../../../factory_training/maintenance_management/doctype/) | DocType ทั้งหมดของโมดูล |
| [`docs/GETTING_STARTED.md`](../../GETTING_STARTED.md) | ขั้นตอนติดตั้งแบบละเอียด |

## ขั้นตอนโดยสรุป

```bash
# 1) (Frappe Manager) เข้า shell ของ bench
fm shell factory-training.localhost        # จะอยู่ที่ /workspace/frappe-bench

# 2) ติดตั้งแอปบน dev site และ test site
bench --site factory-training.localhost install-app factory_training
bench --site ft-test.localhost install-app factory_training
bench --site ft-test.localhost set-config allow_tests true

# 3) ข้อมูลตัวอย่าง (dev site เท่านั้น)
bench --site factory-training.localhost execute factory_training.setup.sample_data.create_sample_data

# 4) รัน baseline tests (test site)
bench --site ft-test.localhost run-tests --app factory_training
```

ผู้ใช้สำหรับฝึก (รหัสผ่าน `Train#Factory2026` — ข้อมูลสมมติ ใช้เฉพาะเครื่องพัฒนา):

| ผู้ใช้ | Role |
|---|---|
| `ft.operator1@example.com` | Maintenance User |
| `ft.operator2@example.com` | Maintenance User (ถูกจำกัดด้วย User Permission ให้เห็นเฉพาะ `Plant B - Press Shop`) |
| `ft.tech1@example.com`, `ft.tech2@example.com` | Maintenance Technician |
| `ft.manager@example.com` | Maintenance Manager |
| `ft.auditor@example.com` | Maintenance Auditor |

## งานสำรวจใน `bench console`

```bash
bench --site factory-training.localhost console
```

ลองพิมพ์คำสั่งต่อไปนี้ทีละบรรทัด แล้วจดผลลัพธ์ลงในรายงานของคุณ (อย่าเพิ่งเปิดดูเฉลย — ลองเดาก่อนว่าจะได้อะไร):

```python
frappe.get_all("Machine", fields=["name", "machine_name", "status"], order_by="name")
frappe.db.count("Maintenance Request", {"status": "Open"})
doc = frappe.get_doc("Machine", "CNC-001"); doc.as_dict()["next_maintenance_date"]
frappe.get_all("Maintenance Work Order", filters={"docstatus": 1}, fields=["name", "total_cost"])
frappe.get_roles("ft.tech1@example.com")
```

> คำถามชวนคิด: ทำไม `frappe.get_all` จึงเห็นทุก Work Order แม้ว่าในหน้าจอ technician จะเห็นแค่ของตัวเอง?
> (คำใบ้: ลองเทียบกับ `frappe.get_list` หลังจาก `frappe.set_user("ft.tech1@example.com")`)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — FM shell กับ <code>--help</code></summary>

`fm shell <bench> -c "... --help"` ของ Frappe Manager จะ error (`KeyError 'services'`) ถ้าในคำสั่งมีคำว่า `--help`
ให้เข้า `fm shell` แบบ interactive แล้วพิมพ์คำสั่งเอง หรือใช้ `docker exec -it fm__factory-training_localhost__frappe bash`
</details>

<details><summary>คำใบ้ 2 — Background job ไม่ทำงาน</summary>

ถ้า Notification ไม่เกิดหลังติดตั้งแอป ให้ดู Desk → **RQ Job** / **Error Log** ถ้าเจอ `ModuleNotFoundError: No module named 'factory_training'`
แปลว่า worker เริ่มทำงานก่อนติดตั้งแอป ต้อง restart worker (`bench restart` หรือใน FM ใช้ `docker restart` กับ container ที่ลงท้ายด้วย `short-worker`, `long-worker`, `schedule`)
</details>

<details><summary>คำใบ้ 3 — ไม่มีอีเมลส่งออก</summary>

ข้อความ "Failed to send notification email" ใน Error Log เกิดเพราะยังไม่ได้ตั้ง Email Account — ไม่กระทบการทำแบบฝึกหัด
Notification ในกระดิ่ง (Notification Log) ยังทำงานปกติ
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria) — Self-check checklist

- [ ] `bench version` แสดง `frappe 16.x.x` และ `factory_training`
- [ ] ทั้ง `factory-training.localhost` และ `ft-test.localhost` มีแอป `factory_training` (`bench --site <site> list-apps`)
- [ ] dev site มีข้อมูลตัวอย่าง: Machine 8 รายการ, Spare Part 10 รายการ
- [ ] ล็อกอินเป็น operator1 แล้วไม่เห็น Request ของ operator2 (อธิบายได้ว่าเป็นเพราะ permission "If Owner")
- [ ] ล็อกอินเป็น operator2 แล้วเห็นเฉพาะเครื่องจักรใน `Plant B - Press Shop` (อธิบายได้ว่าเป็นเพราะ User Permission)
- [ ] ล็อกอินเป็น tech1 แล้วเห็นเฉพาะ Work Order ที่ assign ให้ tech1
- [ ] ตอบคำถามชวนคิดเรื่อง `get_all` vs `get_list` ได้
- [ ] `bench --site ft-test.localhost run-tests --app factory_training` จบด้วย `OK`
- [ ] เขียนบันทึกสั้น ๆ (5–10 บรรทัด) ว่า Bench, Site, App, Module, DocType ต่างกันอย่างไร

## สถานการณ์ทดสอบ (Test Scenarios)

| # | ทำอะไร | ผลที่ควรเห็น |
|---|---|---|
| 1 | เปิด `/app/maintenance-request` ด้วย manager | เห็น Request ทุกสถานะ (Draft, Open, Approved, Rejected) |
| 2 | เปิด Request ที่สถานะ Open ด้วย manager → Actions | มี Approve และ Reject |
| 3 | เปิด Work Order สถานะ Open ด้วย tech1 → Actions | มี Start |
| 4 | รัน `bench --site factory-training.localhost execute factory_training.maintenance_management.jobs.maintenance_reminders.send_upcoming_maintenance_reminders` แล้วล็อกอินเป็น manager | เห็น notification "Machine ... is due for maintenance" ที่กระดิ่ง |
| 5 | รัน baseline tests บน test site | `OK` |
