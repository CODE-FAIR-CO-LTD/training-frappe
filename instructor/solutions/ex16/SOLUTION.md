# EX16 — เฉลย: Bulk Assign พร้อม Savepoint ราย item

> สำหรับผู้สอนเท่านั้น

## ไฟล์ของเฉลย (แก้ baseline — สร้างด้วย `regenerate_solution_files.py`)

| ไฟล์ | การเปลี่ยนแปลง |
| --- | --- |
| `factory_training/maintenance_management/services/maintenance_service.py` | import `strip_html`, เพิ่ม `BULK_ASSIGN_LIMIT` และ `bulk_assign_technician()` (ไม่ `@atomic`) |
| `factory_training/api/maintenance_work_order.py` | เพิ่ม API `bulk_assign_technician(work_orders, technician)` |

ดู [`changes.diff`](changes.diff)

```bash
cp -R instructor/solutions/ex16/files/. ./
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex16_bulk_assign
```

## แนวคิดของคำตอบที่ถูก

1. **แยก error ระดับ request กับระดับ item**
   - ระดับ request (ตรวจก่อนทำอะไร): สิทธิ์ (planner = มีสิทธิ์ create Work Order), list ว่าง, เกิน 50 → raise ทันที
   - ระดับ item: สถานะไม่ถูก, ไม่พบใบงาน, ช่างไม่ถูก role → ใส่ใน `results` แล้วทำใบต่อไป
2. **ห้าม `@atomic` ครอบทั้งชุด** — exception เดียวจะ rollback ทุกใบ ขัดกับ requirement "partial success"
3. **savepoint ต่อใบมาจาก `assign_technician()` ซึ่ง `@atomic` อยู่แล้ว** — ใบที่บันทึกช่างแล้วแต่ release ไม่ผ่าน
   จะถูก rollback เฉพาะใบนั้น นี่คือการ reuse service เดิมแทนการเขียน logic assign ใหม่ (ไม่ duplicate กฎ)
   ผู้เรียนที่เขียน `frappe.db.savepoint()` เองรอบ `assign_technician()` ก็ถูก (ซ้ำซ้อนแต่ไม่ผิด) — ให้ถามว่า "จำเป็นไหม"
4. **ล้าง `message_log` ของ error ที่จับไว้** — `frappe.throw()` เพิ่มข้อความลง `frappe.local.message_log` ก่อน raise
   ถ้าไม่ล้าง response ที่สำเร็จจะมี `_server_messages` → Desk/Vue เด้ง popup แดงหลายอัน ทั้งที่ผลลัพธ์อยู่ใน `results` แล้ว
   ใช้ "จำความยาวก่อน แล้วตัดส่วนเกิน" ปลอดภัยกว่า `clear_last_message()` (บาง validation msgprint มากกว่า 1 ข้อความ)
5. **error ที่ไม่ใช่กฎธุรกิจ → `frappe.log_error()`** — ไม่ให้ bug ถูกกลืนเงียบ ๆ
6. **dedupe คงลำดับ** — `list(dict.fromkeys(names))`
7. **API รับ JSON string ได้** — form-encoded request ส่ง list มาเป็น string เสมอ

## ตัวอย่างคำตอบที่ผิด

### ผิดแบบที่ 1 — all-or-nothing โดยไม่ตั้งใจ

```python
@atomic
def bulk_assign_technician(names, technician):
    return [assign_technician(n, technician) for n in names]
```

ใบที่ 7 ล้ม → ใบ 1–6 ถูก rollback ด้วย และ client ได้ error เดียวโดยไม่รู้ว่าใบไหนเป็นปัญหา

### ผิดแบบที่ 2 — try/except แต่ไม่มี savepoint และเขียน logic เอง

```python
for name in names:
    try:
        doc = frappe.get_doc("Maintenance Work Order", name)
        doc.assigned_technician = technician
        doc.save()
        apply_workflow(doc, "Release")      # ถ้าล้มตรงนี้ technician ที่ save ไปแล้วยังค้างอยู่!
    except Exception as e:
        results.append(...)
```

ใบที่ล้มจะมีช่างแต่ยัง Draft (ข้อมูลครึ่ง ๆ) และข้ามการตรวจ permlevel ของ `assign_technician()`
test `test_failed_item_is_rolled_back_completely` จับได้

### ผิดแบบที่ 3 — `except frappe.ValidationError` อย่างเดียว

`PermissionError` ไม่ใช่ subclass ของ `ValidationError` → ใบที่ผู้ใช้ไม่มีสิทธิ์ทำให้ทั้ง request ล้ม (และไม่มีใบไหนถูก rollback เพราะไม่มี savepoint ระดับนอก — แต่ client ได้ 403 ทั้งที่ใบก่อนหน้าสำเร็จแล้ว → สับสน)

### ผิดแบบที่ 4 — ไม่จำกัดจำนวน

request เดียว 10,000 ใบ = request ยาวจน timeout, lock แถวนาน — งานใหญ่ขนาดนั้นควรเป็น background job (`frappe.enqueue`)

## Code review checklist

- [ ] ไม่มี `@atomic` ครอบทั้ง bulk, ใช้ `assign_technician()` เดิม
- [ ] request-level checks ก่อน loop
- [ ] message_log ถูกล้าง, error อื่น log ไว้
- [ ] ผลลัพธ์ตามลำดับ input, dedupe
- [ ] API รองรับ JSON string, `methods=["POST"]`
- [ ] PR อธิบาย partial success vs all-or-nothing

## เกณฑ์ให้คะแนน (10)

| ส่วน | คะแนน |
| --- | --- |
| Exercise test ผ่าน | 4 |
| Transaction design ถูกต้อง (savepoint ต่อใบ, ไม่ครอบทั้งชุด) | 3 |
| การจัดการ error/message_log/log_error | 2 |
| คำอธิบายใน PR | 1 |
