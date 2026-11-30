# Answer Key — Lesson 11: Reports and Testing

> สำหรับผู้สอนเท่านั้น

## คำตอบคำถามทบทวน

**1. ทำไม Query Report ไม่เปิดให้ Technician?**
Query Report รัน SQL ดิบ (`frappe.db.sql(report.query, filters)`) — Frappe **ไม่** เติมเงื่อนไขสิทธิ์ใด ๆ ให้แถว (Role Permission ระดับแถว, If Owner, User Permissions, `permission_query_conditions`) ถ้าให้ Technician ช่างจะเห็นสรุปคำขอของทุกคน/ทุกเครื่อง การมีสิทธิ์ read บน Maintenance Request ไม่ได้แปลว่าควรเห็น **ทุกแถว** จึงจำกัด roles ของรายงานไว้ที่ Manager/Auditor/System Manager ซึ่งเห็นทุกแถวอยู่แล้ว

**2. `frappe.qb.from_` vs `frappe.qb.get_query(..., ignore_permissions=False)`**
`from_` = SQL builder ล้วน ไม่ตรวจสิทธิ์ ใช้กับงานระบบ (scheduler, job), query ภายในที่ผลลัพธ์ผ่านการกรองสิทธิ์มาแล้ว (เช่น parts ของ work orders ที่ query แรกกรองแล้ว), หรือเมื่อต้องการ SQL ที่ engine ไม่รองรับ `get_query(..., ignore_permissions=False)` = query engine ของ v16 ที่ใส่เงื่อนไขสิทธิ์ทั้งหมด แล้วคืน QueryBuilder ที่ต่อ `.join/.select/.groupby` ได้ ใช้กับทุกอย่างที่ผู้ใช้หลาย role เรียก (report, dashboard, API) หมายเหตุ: ค่า default ของ `get_query` คือ `ignore_permissions=True` — ต้องตั้ง False เอง

**3. นับ Completed และ Cancelled ต่อเครื่องในรอบเดียว**
```python
WO = frappe.qb.DocType("Maintenance Work Order")
from frappe.query_builder import Case
from frappe.query_builder.functions import Sum

(
    frappe.qb.get_query("Maintenance Work Order", fields=["machine"], ignore_permissions=False)
    .select(
        Sum(Case().when(WO.status == "Completed", 1).else_(0)).as_("completed"),
        Sum(Case().when(WO.status == "Cancelled", 1).else_(0)).as_("cancelled"),
    )
    .groupby(WO.machine)
    .run(as_dict=True)
)
```
หรือ SQL `SUM(CASE WHEN status='Completed' THEN 1 ELSE 0 END)` ยอมรับการใช้ `docstatus = 1` / `= 2` แทน status ถ้าอธิบายได้ว่าระบบรับประกันความสอดคล้อง

**4. N+1 และการป้องกัน**
N+1 = 1 query หา N แถว + N query ในลูป `get_machine_history()` ใช้ 2 query: (1) work orders ของเครื่อง (2) parts ของทุก work order ด้วย `parent IN (...)` แล้วจัดกลุ่มด้วย dict ใน Python test `test_machine_history_does_not_run_one_query_per_work_order` ใช้ `assertQueryCount(4)` กับ 3 work orders — ถ้ามีคนแก้เป็น N+1 จำนวน query จะเกิน

**5. `between` บน Datetime**
Frappe/SQL แปลง `"2026-11-30"` เป็น `2026-11-30 00:00:00` เงื่อนไขจึงไม่รวมเวลาที่เหลือของวันที่ 30 งานที่เสร็จวันที่ 30 เวลา 10:00 หายไปเงียบ ๆ แก้ด้วย `datetime_range_filter()` (ปลายช่วง `23:59:59.999999`)

**6. UnitTestCase vs IntegrationTestCase**
`UnitTestCase` = unittest + helpers ของ Frappe (assertions, `set_user`, `freeze_time`) ไม่จัดการ DB rollback — สำหรับโค้ดที่ไม่แตะ DB `IntegrationTestCase` = เชื่อม site จริง, สร้าง test records dependencies, rollback เมื่อจบ class, มี `assertQueryCount`/`primary_connection`/`secondary_connection` ส่วนใหญ่ของแอปนี้เป็น integration เพราะกฎผูกกับ DocType meta, permissions, workflow และ DB (การทดสอบโดย mock สิ่งเหล่านี้จะไม่พิสูจน์ว่าระบบจริงทำงาน)

**7. ทำไม test ต้องสร้างข้อมูลเอง**
Sample data อาจไม่มี (site ใหม่, CI), ถูกแก้/ลบโดยคนอื่น, เปลี่ยนตามวันที่ (เช่น due dates), และทำให้ test ขึ้นต่อกัน ข้อมูลควบคุม (ชื่อสุ่ม, สร้างใน `setUpClass`) ทำให้ test ผลเหมือนเดิมทุกที่และไม่ชนกัน — ยืนยันแล้วว่า suite ผ่านบน `ft-test.localhost` ที่ไม่มี sample data

**8. Regression test และขั้นตอนเมื่อพบบั๊ก**
Regression test = test ที่จำลองบั๊กที่เคยเกิด เพื่อไม่ให้กลับมาอีก ขั้นตอน: (1) เขียน test ที่จำลองการโจมตี/บั๊ก (2) รันให้เห็นว่า **fail** กับโค้ดปัจจุบัน (3) แก้โค้ด (4) test ผ่าน + suite เดิมผ่าน (5) commit test พร้อม fix ตัวอย่างจริง: ช่างส่งเอกสารที่ตั้ง `assigned_technician` เป็นชื่อตัวเองผ่าน savedocs/frappe.client.save → hook เดิมดูค่าใน memory → ผ่าน → แก้ให้ใช้ `doc.get_db_value("assigned_technician")` test `test_technician_cannot_take_over_a_work_order_by_sending_their_own_name` ถูกพิสูจน์ว่า fail กับ logic เดิม (`PermissionError not raised`) และผ่านหลังแก้

**9. เมื่อไรใช้/ไม่ใช้ mock**
ใช้: ผลข้างเคียงภายนอกที่ไม่ต้องการให้เกิดจริงใน test (Redis enqueue, อีเมล, HTTP ภายนอก), ตรวจว่า "จะถูกเรียกด้วย argument อะไร", จำลองความล้มเหลวที่ทำให้เกิดจริงยาก (`side_effect`) ไม่ใช้: กับสิ่งที่เป็นเป้าหมายของ test (controller validation, permission, query), กับ DB ของ Frappe (ใช้ integration test แทน) — mock มากเกินไปทำให้ test ผ่านทั้งที่ระบบจริงพัง

**10. Exercise tests ถูกข้ามอย่างไร/ทำไม**
`@exercise("EXnn")` ใน `factory_training/exercises/tests/base.py` = `unittest.skipUnless(enable_exercise_tests or FT_EXERCISES)` เปิดด้วย `bench --site ft-test.localhost set-config enable_exercise_tests 1` ต้องข้ามโดยค่าเริ่มต้นเพราะ test เหล่านี้อธิบายฟีเจอร์ที่ยัง **ไม่มี** ใน baseline → fail โดยตั้งใจ ถ้าไม่ข้าม baseline suite จะแดงตลอด และสัญญาณ "ระบบหลักพัง" จะหายไปในเสียงรบกวน

## เฉลยแบบฝึกสั้น

**ข้อ 1 — เลือกประเภท report**
- (ก) มุมมองใบสั่งงาน Open เรียงวันที่ → **Report Builder** (ไม่ต้องเขียนโค้ด, ใช้สิทธิ์ list)
- (ข) สรุปต้นทุนรายเดือนทั้งโรงงานสำหรับ Auditor → **Query Report** ได้ (Auditor เห็นทุกแถวอยู่แล้ว) หรือ Script Report ถ้าต้องการ chart — ยอมรับทั้งสองถ้าเหตุผลถูก
- (ค) ช่างดูชั่วโมงของตัวเอง → **Script Report** + `ignore_permissions=False` (หรือ Report Builder ก็ได้เพราะใช้สิทธิ์ list) **ห้าม** Query Report
- (ง) MTBF จากหลายตาราง → **Script Report** (ต้องมี Python logic)

**ข้อ 2 — N+1:** เวอร์ชันช้า `for wo in work_orders: frappe.get_all("Maintenance Work Order Part", filters={"parent": wo})` = N query; เวอร์ชันเร็วคือรูปแบบใน `get_machine_history()` (1 query + dict grouping)

**ข้อ 3 — อ่าน test (Arrange/Act/Assert):** ตรวจว่าผู้เรียนแยกได้ เช่น `test_cost_by_machine_aggregates_completed_work`: Arrange = เครื่องใหม่ + completed work order (2 ชั่วโมง, อะไหล่ 2 × 100), Act = รัน report ในนาม manager, Assert = แถวของเครื่องมี work_orders 1, labor 700, parts 200, total 900

## Step checkpoints
- Step 3(ค): SQL ที่พิมพ์ควรมี `WHERE (\`tabMaintenance Work Order\`.\`assigned_technician\` = 'ft.tech1@example.com')` (ตรวจสอบแล้วบน dev site)
- Step 3(ง): ข้อความ `SQL functions are not allowed as strings in SELECT: count(name) as n. Use dict syntax like {'COUNT': '*'} instead.` (ตรวจสอบแล้ว)
- Step 5: ข้อความ fail ที่คาดหวัง `AssertionError: 750.0 != 1551` ใน `test_costs_are_calculated_from_labor_and_parts` — ย้ำให้ผู้เรียน **แก้กลับ** และรัน suite ให้ผ่านก่อนไปต่อ
