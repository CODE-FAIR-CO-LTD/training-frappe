# EX01 — แนวทางตรวจ (สำหรับผู้สอนเท่านั้น)

แบบฝึกหัดนี้ไม่มีโค้ดเฉลย เป้าหมายคือให้ผู้เรียน **มี environment ที่ใช้งานได้จริง** และ **อธิบายได้ว่าระบบทำงานอย่างไร**
ไม่ใช่แค่พิมพ์คำสั่งตามเอกสาร

## สิ่งที่ต้องเห็นเมื่อตรวจ (ทำร่วมกับผู้เรียนบนเครื่องของเขา ~15 นาที)

| ตรวจ | คำสั่ง / วิธี | ผลที่ถูกต้อง |
|---|---|---|
| เวอร์ชัน | `bench version` | `frappe 16.x.x`, `factory_training 0.0.1` |
| แอปบนทั้งสอง site | `bench --site factory-training.localhost list-apps` และ `--site ft-test.localhost` | มี `frappe`, `factory_training` |
| test site ไม่มีข้อมูลตัวอย่าง | `bench --site ft-test.localhost execute frappe.db.count --args "['Machine']"` | `0` (หรือเท่าที่ test สร้างค้างไว้ซึ่งควรเป็น 0) |
| ข้อมูลตัวอย่าง | `frappe.db.count("Machine")`, `frappe.db.count("Spare Part")` บน dev site | 8 และ 10 (ถ้าเพิ่งโหลดบน site ใหม่) |
| baseline tests | `bench --site ft-test.localhost run-tests --app factory_training` | บรรทัดท้าย `OK` (มี `skipped=...` จาก exercise tests ได้) |

ข้อมูลตัวอย่างหลังรัน `create_sample_data` บน site ใหม่ (ใช้เทียบคำตอบใน console):
- Maintenance Request 8 ใบ: Approved 5, Rejected 1, Open 1 (`CNC-001`), Draft 1 (`CMP-001` ของ operator2)
- Maintenance Work Order 6 ใบ: Completed 2 (`CNC-001`, `PRS-001`), In Progress 1 (`CMP-001`), Open 2 (`CNV-001`, `CMP-002`), Draft 1 (`CNC-002`)
- `frappe.db.count("Maintenance Request", {"status": "Open"})` → `1`
- `frappe.get_roles("ft.tech1@example.com")` → มี `"Maintenance Technician"` รวมกับ `"All"`, `"Guest"`

## คำตอบคำถามชวนคิด (get_all vs get_list)

- `frappe.get_all()` = **ไม่ตรวจ permission** (ใช้ในโค้ดระบบ เช่น scheduler) ดังนั้นใน console (Administrator) เห็นทุกใบเสมอ
- `frappe.get_list()` = ตรวจ permission ของ **ผู้ใช้ปัจจุบัน** รวม `permission_query_conditions` ใน `hooks.py`
  หลัง `frappe.set_user("ft.tech1@example.com")` แล้ว `frappe.get_list("Maintenance Work Order")` จะเห็นเฉพาะงานของ tech1
- ประเด็นที่ต้องได้ยินจากผู้เรียน: "ถ้าใช้ `get_all` ใน API ที่ผู้ใช้เรียก จะทำให้ข้อมูลรั่ว"

## คำอธิบายที่ควรได้ (Bench / Site / App / Module / DocType)

- **Bench** = โฟลเดอร์ทำงานที่มี Python env, apps, sites, config ของ process (web, worker, scheduler)
- **Site** = ฐานข้อมูล + config หนึ่งชุด (หนึ่งลูกค้า/หนึ่ง environment) — apps เดียวกันติดตั้งได้หลาย site
- **App** = Python package ที่มี hooks.py (`factory_training`) ติดตั้งลง site ได้
- **Module** = กลุ่ม DocType ในแอป (`Maintenance Management`)
- **DocType** = นิยามข้อมูล + พฤติกรรม (JSON schema + controller) ซึ่ง Frappe สร้างตาราง `tab<DocType>` ให้

## ปัญหาที่พบบ่อยและวิธีช่วย

| อาการ | สาเหตุ | แก้ |
|---|---|---|
| `fm shell ... -c "... --help"` → `KeyError 'services'` | bug ของ Frappe Manager เมื่อมี `--help` ในคำสั่ง | ใช้ interactive shell หรือ `docker exec` |
| Notification ไม่เกิด, RQ Job error `ModuleNotFoundError` | worker เริ่มก่อน install-app | restart workers แล้ว requeue failed jobs |
| `install-app` error `No module named factory_training.factory_training` | module map cache จาก `bench new-app` เดิม | `bench --site <site> clear-cache` แล้วติดตั้งใหม่ |
| test ขึ้น `Testing is disabled for the site` | ยังไม่ตั้ง `allow_tests` | `bench --site ft-test.localhost set-config allow_tests true` |
| "Failed to send notification email" | ไม่มี Email Account | ไม่ต้องแก้สำหรับการฝึก (หรือตั้ง SMTP ไปที่ Mailpit ของ FM) |

## ตัวอย่างการทำที่ "ผิด" ที่ควรทักท้วง

1. **โหลดข้อมูลตัวอย่างลง test site** — test จะผ่าน/ไม่ผ่านขึ้นกับข้อมูลที่มีอยู่ (flaky) และ reset ยาก
   test ที่ดีต้องสร้างข้อมูลที่ควบคุมได้เอง (ดู `maintenance_management/tests/utils.py`)
2. **ทำงานทุกอย่างด้วย Administrator** — มองไม่เห็นปัญหาเรื่อง permission เลย ให้ผู้เรียนล็อกอินด้วยผู้ใช้ฝึกทุกบทบาท
3. **แก้ไฟล์ใน `apps/frappe`** เพื่อแก้ปัญหา — ห้ามเด็ดขาด (จะหายเมื่อ `bench update` และกระทบทุกแอป)

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| bench + 2 sites + แอปติดตั้งถูกต้อง | 3 |
| baseline tests ผ่านบน test site | 2 |
| ทดลองหลายบทบาทและอธิบายสิ่งที่เห็นได้ (If Owner, User Permission, row-level) | 3 |
| อธิบาย Bench/Site/App/Module/DocType และ get_all vs get_list ได้ถูกต้อง | 2 |
