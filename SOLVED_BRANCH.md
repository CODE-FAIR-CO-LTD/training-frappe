# Branch `solved` — แอปที่ทำแบบฝึกหัดครบทุกข้อ (สำหรับผู้สอน)

> **ห้าม merge branch นี้เข้า `main`** — `main` คือ baseline ที่ผู้เรียนเริ่มทำแบบฝึกหัด
> branch นี้มีไว้ให้ผู้สอนเปิดดู/สาธิต "ปลายทาง" ของหลักสูตร และใช้ตรวจว่าเฉลยทุกข้อทำงานร่วมกันได้

## มีอะไรต่างจาก baseline

นำ reference solutions ทั้งหมดใน `instructor/solutions/ex02` … `ex22` มารวมกัน (3-way merge จาก baseline ทีละข้อ)
แล้วแก้ส่วนที่ชนกันด้วยมือ:

| ไฟล์ | แบบฝึกหัดที่รวมกัน | วิธีรวม |
|---|---|---|
| `doctype/machine/machine.json`, `machine.py` | EX02 (`warranty_expiry_date`) + EX13 (`total_maintenance_cost`) | เก็บทั้งสอง field, bump `modified` |
| `api/maintenance_work_order.py` | EX09 `reassign_technician` + EX15 `cancel_work_order` + EX16 `bulk_assign_technician` | เก็บทั้งสาม endpoint |
| `services/maintenance_service.py` | EX09 + EX11 + EX15 + EX16 | เก็บทุก service function |
| `api/machine.py` | EX07 → EX08 | ใช้ของ EX08 (EX07 + permission checks) |

ส่วนอื่น merge ได้เองโดยไม่ชน: hooks.py (scheduler ของ EX18 รายสัปดาห์ และ EX20 รายวัน), Work Order (EX04, EX05, EX09, EX10,
EX13, EX14), Maintenance Request (EX06, EX11), workflow fixture (EX11), DocType ใหม่ (EX03, EX05, EX20), report ใหม่ (EX12),
job ใหม่ (EX13, EX18, EX20), EX17 (query ที่ optimize แล้ว), EX19 (`tests/test_assign_technician.py`), frontend (EX21 + EX22)

## ผลการตรวจ (รันจริง 2026-11-30, Frappe 16.61.0)

```text
$ bench --site ft-test.localhost migrate
$ bench --site ft-test.localhost set-config enable_exercise_tests 1
$ bench --site ft-test.localhost run-tests --app factory_training
Ran 289 tests in 28.923s
OK
```

= 132 baseline tests + 7 tests ของ EX19 + 150 exercise tests (EX02–EX18, EX20) ผ่านพร้อมกันทั้งหมด
— ยืนยันว่าเฉลยแต่ละข้อไม่ทำให้ข้ออื่นพัง

Frontend: `npm run typecheck` และ `vite build` ผ่าน (มีหน้า `/maintenance/my-work-orders` และ `/maintenance/requests/<name>`)
Lint: `ruff check` และ `ruff format --check` ผ่าน

## วิธีใช้

```bash
git switch solved
bench --site <test-site> migrate                          # DocType/field/report/fixture ใหม่
bench --site <test-site> set-config enable_exercise_tests 1
bench --site <test-site> run-tests --app factory_training # คาดหวัง: 289 tests OK
bench restart                                              # worker ต้องเห็น job ใหม่ (EX13, EX18, EX20)
cd frontend && npm install && npm run build                # (optional) หน้า Vue ของ EX21/EX22
```

กลับไปที่ baseline: `git switch main` แล้ว `bench --site <site> migrate` (Frappe ลบ DocType ที่ไม่มีไฟล์แล้วให้เอง)

## ข้อควรระวัง

- เฉลยอยู่ใน repository เดียวกับที่ผู้เรียนใช้ — ถ้าไม่ต้องการให้ผู้เรียนเห็น ให้ย้าย branch นี้และโฟลเดอร์ `instructor/`
  ไปไว้ใน repository ส่วนตัวของผู้สอน
- ถ้า baseline (`main`) เปลี่ยน: สร้าง branch นี้ใหม่จาก `main` ด้วยการรัน builder ใน `instructor/solutions/`
  แล้ว merge เฉลยทีละข้อและรันการตรวจด้านบนซ้ำ — ห้าม merge ย้อนจาก `main` แบบอัตโนมัติโดยไม่รัน test
