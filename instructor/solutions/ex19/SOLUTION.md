# EX19 — เฉลยและวิธีตรวจ: เขียน Integration Tests เอง

> สำหรับผู้สอนเท่านั้น — **อย่าเปิดเผยไฟล์ใน `buggy/`** ให้ผู้เรียน ไม่งั้นผู้เรียนจะเขียน test เฉพาะ bug ที่รู้

## ไฟล์

| ไฟล์ | ใช้ทำอะไร |
| --- | --- |
| `files/factory_training/maintenance_management/tests/test_assign_technician.py` | **reference tests** (R1–R7) — ผ่านบน baseline และจับ bug ได้ทุกตัว |
| `buggy/bug_01_no_permlevel_check.py` | ลบการตรวจ permlevel ของ `assigned_technician` |
| `buggy/bug_02_allows_in_progress.py` | ยอมให้ reassign ใบที่ In Progress |
| `buggy/bug_03_no_release.py` | ลืม release ใบ Draft (Draft → Open) |
| `buggy/bug_04_always_saves.py` | save ทุกครั้งแม้ช่างคนเดิม (ไม่ idempotent) |
| `buggy/bug_05_only_fills_empty.py` | assign เฉพาะเมื่อยังไม่มีช่าง (reassign ถูกเพิกเฉยเงียบ ๆ) |
| `buggy/*.diff` | diff ของแต่ละ bug เทียบ baseline (ใช้อธิบายตอน review) |

แต่ละไฟล์ `buggy/bug_*.py` คือ `factory_training/maintenance_management/services/maintenance_service.py`
ทั้งไฟล์ที่ใส่ bug 1 จุด — สร้างจาก baseline ปัจจุบันโดย [`../regenerate_solution_files.py`](../regenerate_solution_files.py)

| Bug | กฎที่ถูกละเมิด | test ใน reference ที่จับได้ |
| --- | --- | --- |
| bug_01 | R5 | `test_technician_cannot_assign` (กรณีใบ Open ที่ช่างเป็นเจ้าของ — ไม่มี error เลย) |
| bug_02 | R4 | `test_in_progress_work_order_cannot_be_reassigned` |
| bug_03 | R1 (+R2, R7) | `test_assigning_a_draft_releases_it` |
| bug_04 | R3 | `test_same_technician_twice_changes_nothing` (`modified` เปลี่ยน) |
| bug_05 | R2 | `test_reassigning_an_open_work_order` |

## ขั้นตอนตรวจงานผู้เรียน (mutation check)

ทำบน branch ของผู้เรียน (หรือ bench copy) **ไม่ใช่บน main**:

```bash
TEST=factory_training.maintenance_management.tests.test_assign_technician
SERVICE=factory_training/maintenance_management/services/maintenance_service.py

# 0) test ของผู้เรียนต้องผ่านบนโค้ดที่ถูก
bench --site ft-test.localhost run-tests --module $TEST

# 1) สลับเป็นแต่ละ bug แล้วรัน — ต้อง FAIL อย่างน้อย 1 test ทุกตัว ("mutant killed")
cp $SERVICE /tmp/maintenance_service.py.orig
for bug in instructor/solutions/ex19/buggy/bug_*.py; do
  cp "$bug" $SERVICE
  if bench --site ft-test.localhost run-tests --module $TEST >/tmp/ex19.log 2>&1; then
    echo "SURVIVED  $(basename $bug)"      # test ของผู้เรียนไม่จับ bug นี้
  else
    echo "killed    $(basename $bug)"
  fi
done

# 2) คืนไฟล์เดิมเสมอ
cp /tmp/maintenance_service.py.orig $SERVICE
```

> ถ้า baseline ของ `maintenance_service.py` เปลี่ยน ให้รัน `python3 instructor/solutions/regenerate_solution_files.py`
> ก่อน เพื่อสร้าง bug variants จาก baseline ใหม่

## ทำไม reference tests จึงเขียนแบบนี้

- **ตรวจผลจากฐานข้อมูล** (`frappe.db.get_value`) ไม่ใช่จาก object ที่คืนมา — bug บางแบบคืน object ที่ "ดูถูก" แต่ไม่ได้บันทึก
- **R5 ทดสอบทั้ง Draft และ Open** — นี่คือจุดที่ผู้เรียนพลาดบ่อยที่สุด:
  ใบ Draft ที่ไม่มีช่าง ช่างไม่มีสิทธิ์ `write` อยู่แล้ว (has_permission hook) จึงได้ PermissionError แม้โค้ดจะลืมตรวจ permlevel
  bug_01 จึงรอดถ้าผู้เรียนทดสอบแค่ Draft; ใบ Open ที่ช่างเป็นเจ้าของ ช่างมี `write` แต่ไม่มี permlevel 1 →
  ถ้าไม่ตรวจ permlevel, Frappe รีเซ็ตค่าเงียบ ๆ และฟังก์ชันคืนค่าปกติ (ไม่มี error)
- **R3 วัดด้วย `modified`** — วิธีเดียวที่เห็นว่า "มีการเขียน" โดยไม่ต้อง mock
- **R6 ตรวจว่าไม่มีอะไรเปลี่ยน** หลัง exception — ป้องกันข้อมูลครึ่ง ๆ
- **R7 mock `frappe.enqueue`** — job `enqueue_after_commit=True` ไม่รันใน test

## สิ่งที่ผู้เรียนมักทำผิด

1. ทดสอบเป็น Administrator ตลอด → permission ทุกอย่างผ่าน, R5 ไม่มีความหมาย
2. `assertTrue(result)` หรือเช็คแค่ "ไม่ error" — ไม่ได้ assert ค่าที่สำคัญ
3. ใช้ sample data (`CNC-001`, `ft.tech1@example.com`) → test พังบน test site ที่ไม่มี sample data
4. test พึ่งลำดับ (test B ใช้ใบงานที่ test A สร้าง)
5. เรียก `frappe.db.commit()` ใน test → ข้อมูลค้างใน test site และ test อื่นเพี้ยน
6. ใช้ `assertRaises(Exception)` — ผ่านได้แม้ error ผิดชนิด (เช่น `AttributeError` จาก bug ในตัว test)

## เกณฑ์ให้คะแนน (10)

| ส่วน | คะแนน |
| --- | --- |
| test ผ่านบน baseline | 2 |
| mutant killed (5 ตัว × 1) | 5 |
| คุณภาพ test: user จริง, ตรวจจาก DB, exception เฉพาะ, ไม่พึ่ง sample data/ลำดับ | 2 |
| อ่านง่าย (ชื่อ test บอกพฤติกรรม, อ้างอิง R1–R7) | 1 |

แจ้งผลใน code review เป็นรายการ "killed / survived" โดย **ไม่บอกว่า bug คืออะไร** สำหรับตัวที่รอด
ให้ hint เป็นกฎ (เช่น "ลองคิดเรื่อง R5 กับใบ Open") แล้วให้ผู้เรียนแก้ test ส่งใหม่
