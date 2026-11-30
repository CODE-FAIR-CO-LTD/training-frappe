# EX17 — เฉลย: Optimize Query ที่ช้า (N+1)

> สำหรับผู้สอนเท่านั้น

## ไฟล์ของเฉลย

| ไฟล์ | ประเภท |
| --- | --- |
| `factory_training/exercises/ex17_slow_query.py` | แทนที่ starter ทั้งไฟล์ (starter เป็นไฟล์ของแบบฝึกหัด ไม่ใช่ baseline ของแอป) |

```bash
cp -R instructor/solutions/ex17/files/. ./
FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex17_optimize_query
```

ก่อนแก้: test correctness 3 ข้อผ่าน, test performance 2 ข้อ fail (`1 + 4N` query: 13 และ 33 query)
หลังแก้: ทั้ง 5 ข้อผ่าน (2 query เสมอ)

## แนวคิดของคำตอบที่ถูก

1. **Query 1** — เครื่องจักรตาม filter (เหมือนเดิม)
2. **Query 2** — สถิติของ *ทุกเครื่อง* ใน query เดียว: `WHERE machine IN (...) AND docstatus < 2 GROUP BY machine`
   แล้วใช้ **conditional aggregation**:
   - `SUM(CASE WHEN docstatus = 0 AND status IN (...) THEN 1 ELSE 0 END)` → open
   - `SUM(CASE WHEN docstatus = 1 THEN 1 ELSE 0 END)` → completed
   - `SUM(CASE WHEN docstatus = 1 THEN total_cost ELSE 0 END)` → total_cost
   - `MAX(CASE WHEN docstatus = 1 THEN actual_end_date END)` → last_completed_on (CASE ไม่มี ELSE = NULL, MAX ข้าม NULL)
3. **จับคู่ใน Python ด้วย dict** — loop ใน Python ไม่ใช่ปัญหา; *round trip ไปฐานข้อมูลใน loop* คือปัญหา
4. **กรณีขอบ**: ไม่มีเครื่องเลย → return `[]` ก่อนสร้าง `IN ()`; เครื่องที่ไม่มีใบงานไม่อยู่ในผล query 2 → ใช้ค่า default 0/None
5. **ชนิดข้อมูล** — `SUM` ของ MariaDB อาจคืน `Decimal`/`None`; `cint()`/`flt()` ทำให้ผลเหมือน starter
6. `docstatus < 2` ใน WHERE ลดแถวที่ต้องอ่าน และทำให้ CASE เข้าใจง่ายขึ้น (ใบ cancelled ไม่ต้องคิดต่อ)

ทางเลือกที่ถูกเช่นกัน: `LEFT JOIN` จาก Machine ไป Work Order แล้ว GROUP BY machine ใน query เดียว (1 query)
— ให้คะแนนเต็มเช่นกัน แต่ตรวจว่า `COUNT`/`SUM` ไม่ถูกนับซ้ำและเครื่องที่ไม่มีงานยังอยู่ (LEFT ไม่ใช่ INNER)

## ตัวอย่างคำตอบที่ผิด

### ผิดแบบที่ 1 — ย้าย query ไปไว้ใน list comprehension

```python
return [{"machine": m.name, "open_work_orders": frappe.db.count(...), ...} for m in machines]
```

ยังเป็น N+1 เหมือนเดิม แค่โค้ดสั้นลง

### ผิดแบบที่ 2 — ดึงทุกใบงานมานับใน Python

```python
work_orders = frappe.get_all("Maintenance Work Order", fields=["machine", "docstatus", "status", "total_cost", "actual_end_date"])
```

ผ่าน query count (2 query) แต่ดึงประวัติทั้งโรงงานทุกครั้ง (หลายแสนแถว) มาที่ Python — แค่ย้ายปัญหาจาก "จำนวน query"
ไปเป็น "ปริมาณข้อมูล" ให้คะแนนส่วน performance ครึ่งเดียว และให้ผู้เรียนอธิบายว่าทำไมการ aggregate ใน DB ดีกว่า

### ผิดแบบที่ 3 — INNER JOIN

เครื่องที่ไม่มีใบงานหายไปจากผลลัพธ์ → test correctness (`idle`) fail

### ผิดแบบที่ 4 — ใช้ `frappe.get_all(..., fields=["count(name)"])`

Frappe v16 ไม่ยอมรับ SQL function เป็น string ใน fields (`"SQL functions are not allowed as strings"`) —
ต้องใช้ dict syntax `{"COUNT": "*"}` หรือ Query Builder

## Code review checklist

- [ ] จำนวน query คงที่, ไม่มี query ใน loop
- [ ] ผลลัพธ์เหมือนเดิมทุก key/ชนิดข้อมูล
- [ ] จัดการ list ว่าง และเครื่องที่ไม่มีงาน
- [ ] PR มีตัวเลขก่อน/หลัง และอธิบาย index บน `machine`

## เกณฑ์ให้คะแนน (10)

| ส่วน | คะแนน |
| --- | --- |
| Exercise test ผ่านทั้ง correctness + performance | 5 |
| aggregate ในฐานข้อมูล (ไม่ดึงทุกแถวมานับใน Python) | 3 |
| อธิบาย N+1 และตัวเลขก่อน/หลังใน PR | 2 |
