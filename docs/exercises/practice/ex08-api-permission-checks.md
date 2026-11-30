# EX08 — ตรวจสิทธิ์ (Permission) ของ Machine History API

| ระดับ | บทเรียน | เวลาโดยประมาณ | Branch ที่แนะนำ |
|---|---|---|---|
| Intermediate | [Lesson 06](../lesson_06.md) | 1–1.5 ชั่วโมง | `feature/machine-history-api-permissions` |

> ต้องทำ [EX07](ex07-machine-history-api.md) ก่อน (แบบฝึกหัดนี้ต่อยอด `factory_training/api/machine.py`)

## โจทย์ (Problem Statement)

ทีม Security ตรวจ API ใหม่จาก EX07 แล้วพบคำถามสำคัญ: "ใครเรียก API นี้ได้บ้าง และเห็นข้อมูลอะไร?"
ข้อมูลประวัติซ่อมมีค่าแรงและต้นทุน จึงต้องปฏิบัติตามสิทธิ์เดียวกับหน้าจอ Desk ทุกประการ
— **การซ่อนปุ่มใน frontend ไม่ใช่ความปลอดภัย** ทุกการตรวจต้องเกิดที่ server

## ข้อกำหนด (Requirements)

เพิ่มการตรวจสิทธิ์ใน `get_machine_history` (และเขียน test ของตัวเองเพิ่มได้):

1. **Guest** เรียกไม่ได้ (ห้ามใช้ `allow_guest=True`)
2. ผู้ใช้ที่ไม่มีสิทธิ์อ่าน **Machine** เครื่องนั้น → `frappe.PermissionError`
   - รวมกรณี **User Permission** ที่จำกัด Factory Location (เช่นช่างที่ดูได้แค่ Plant B ขอประวัติเครื่องใน Plant A)
3. ผู้ใช้ที่ไม่มีสิทธิ์อ่าน **Maintenance Work Order** (เช่น Maintenance User) → `frappe.PermissionError`
4. **Technician** เห็นเฉพาะ Work Order ที่ assign ให้ตัวเอง (row-level)
5. **Auditor** และ **Manager** เห็นทุกใบ
6. ตรวจสิทธิ์ **ก่อน** อ่านข้อมูลใด ๆ และอย่าใช้ `ignore_permissions=True` / `frappe.get_all` เพื่อ "ให้มันทำงาน"

## พฤติกรรมที่คาดหวัง (Expected Behavior)

| ผู้เรียก | ผลลัพธ์ |
|---|---|
| Guest | HTTP 403 |
| ผู้ใช้ไม่มี role ด้านซ่อมบำรุง | `PermissionError` (403) |
| `ft.operator1` (Maintenance User) | `PermissionError` (403) |
| `ft.tech1` | เฉพาะ WO ของ tech1 |
| `ft.auditor`, `ft.manager` | ทุก WO |
| ช่างที่ถูกจำกัด Location อื่น | `PermissionError` (403) |

## ไฟล์ที่เกี่ยวข้อง (Relevant Files)

- `factory_training/api/machine.py` (จาก EX07)
- [`maintenance_management/permissions.py`](../../../factory_training/maintenance_management/permissions.py) — row-level hooks ของ Work Order
- [`hooks.py`](../../../factory_training/hooks.py) — `permission_query_conditions`, `has_permission`
- [`docs/PERMISSION_GUIDE.md`](../../PERMISSION_GUIDE.md)
- exercise test: [`test_ex08_api_permissions.py`](../../../factory_training/exercises/tests/test_ex08_api_permissions.py)

## คำใบ้ (Hints)

<details><summary>คำใบ้ 1 — สิทธิ์ระดับเอกสาร vs ระดับ DocType</summary>

`frappe.has_permission("Machine", "read")` ตอบว่า "อ่าน Machine ได้ไหม" (ระดับ DocType)
ส่วน `frappe.get_doc("Machine", name).check_permission("read")` ตอบว่า "อ่าน **เครื่องนี้** ได้ไหม" ซึ่งรวม User Permission ด้วย
</details>

<details><summary>คำใบ้ 2 — row-level ของ technician มีอยู่แล้ว</summary>

แอปมี `permission_query_conditions` สำหรับ Work Order อยู่แล้ว ใช้ได้ทันทีถ้า query ของคุณ **ไม่** ข้าม permission
</details>

<details><summary>คำใบ้ 3 — ทดสอบด้วยผู้ใช้จริง</summary>

ใน test ใช้ `with self.set_user(self.technician):` — อย่าทดสอบด้วย Administrator เพราะ Administrator ข้ามการตรวจสิทธิ์เกือบทั้งหมด
</details>

## เกณฑ์การยอมรับ (Acceptance Criteria)

- [ ] ทุกกรณีในตารางทำงานที่ server
- [ ] ไม่มี `ignore_permissions=True` หรือ `frappe.get_all` ในเส้นทางที่ส่งข้อมูลให้ผู้ใช้
- [ ] มี test สำหรับ unauthorized access อย่างน้อย 2 กรณีที่คุณเขียนเอง (เพิ่มจาก exercise test)
- [ ] exercise tests `test_ex08_api_permissions` **และ** `test_ex07_machine_history_api` ผ่าน, baseline tests ยังผ่าน

## สถานการณ์ทดสอบ (Test Scenarios)

| # | สถานการณ์ | คาดหวัง |
|---|---|---|
| 1 | Guest | `frappe.is_whitelisted()` → `PermissionError` |
| 2 | ผู้ใช้ไม่มี role | `PermissionError` |
| 3 | Maintenance User | `PermissionError` |
| 4 | Technician | เห็นเฉพาะ WO ของตัวเอง |
| 5 | Auditor / Manager | เห็นทุก WO |
| 6 | User Permission คนละ Location | `PermissionError` |

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex08_api_permissions
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex07_machine_history_api
bench --site ft-test.localhost set-config enable_exercise_tests 0
```
