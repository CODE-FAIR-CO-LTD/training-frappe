# แบบฝึกหัดภาคปฏิบัติ (Practical Exercises)

แบบฝึกหัดชุดนี้มี **22 ข้อ** เรียงจากง่ายไปยาก ทุกข้อเป็น "งานจริง" ที่ต่อยอดจากแอป `factory_training`
(Factory Maintenance Training Lab) ซึ่งเป็น **reference application ที่ทำงานได้ครบแล้ว**
แบบฝึกหัดจึงไม่ได้ให้เขียนสิ่งที่มีอยู่แล้วซ้ำ แต่ให้ **เพิ่มความสามารถใหม่** ที่ระบบยังไม่มี
เหมือนงานที่ junior developer จะได้รับจริงในทีม

> แบบฝึกหัดแต่ละข้อผูกกับบทเรียน (Lesson) ใน [`../`](../) — ควรอ่านบทเรียนนั้นก่อนลงมือ

## ระดับความยาก

| สัญลักษณ์ | ระดับ | ความหมาย |
| --- | --- | --- |
| ★ | Beginner | ทำตามขั้นตอนในบทเรียนได้เกือบทั้งหมด ใช้ Desk + แก้ไฟล์ไม่กี่ไฟล์ |
| ★★ | Intermediate | ต้องออกแบบเองบางส่วน แก้หลายชั้น (DocType + controller + API/report) |
| ★★★ | Advanced | ต้องคิดเรื่อง transaction, concurrency, performance หรือทำ feature ครบวงจร |

## รายการแบบฝึกหัด

| ID | หัวข้อ | ระดับ | บทเรียน | ไฟล์โจทย์ | การตรวจ (exercise test) |
| --- | --- | --- | --- | --- | --- |
| EX01 | ติดตั้ง environment และสำรวจแอป | ★ | L01 | [ex01-environment-setup.md](ex01-environment-setup.md) | manual (checklist) |
| EX02 | เพิ่มฟิลด์ `warranty_expiry_date` ให้ Machine | ★ | L02 | [ex02-machine-warranty-field.md](ex02-machine-warranty-field.md) | `test_ex02_machine_warranty` |
| EX03 | สร้าง DocType `Machine Downtime Log` | ★ | L02 | [ex03-machine-downtime-log-doctype.md](ex03-machine-downtime-log-doctype.md) | `test_ex03_machine_downtime_log` |
| EX04 | Default technician ของ Machine Category | ★ | L03 | [ex04-category-default-technician.md](ex04-category-default-technician.md) | `test_ex04_category_default_technician` |
| EX05 | Child Table checklist ใน Work Order | ★ | L02 | [ex05-work-order-checklist-child-table.md](ex05-work-order-checklist-child-table.md) | `test_ex05_work_order_checklist` |
| EX06 | SLA due date ของ Maintenance Request | ★★ | L03 | [ex06-request-sla-due-date.md](ex06-request-sla-due-date.md) | `test_ex06_request_sla` |
| EX07 | API ประวัติการซ่อมของเครื่องจักร | ★★ | L05 | [ex07-machine-history-api.md](ex07-machine-history-api.md) | `test_ex07_machine_history_api` |
| EX08 | ตรวจสิทธิ์ใน API ของ EX07 | ★★ | L06 | [ex08-api-permission-checks.md](ex08-api-permission-checks.md) | `test_ex08_api_permissions` |
| EX09 | เปลี่ยนช่างระหว่างงาน (reassign) | ★★ | L07 | [ex09-reassign-technician.md](ex09-reassign-technician.md) | `test_ex09_reassign_technician` |
| EX10 | ค่าแรงล่วงเวลา (overtime) | ★★ | L07 | [ex10-overtime-labor-cost.md](ex10-overtime-labor-cost.md) | `test_ex10_overtime_cost` |
| EX11 | Workflow "Request More Info" | ★★ | L08 | [ex11-request-more-info-workflow.md](ex11-request-more-info-workflow.md) | `test_ex11_request_more_info` |
| EX12 | Script Report "Spare Part Usage" | ★★ | L11 | [ex12-spare-part-usage-report.md](ex12-spare-part-usage-report.md) | `test_ex12_spare_part_usage_report` |
| EX13 | ต้นทุนสะสมของเครื่องจักรด้วย background job | ★★ | L10 | [ex13-machine-total-cost-background-job.md](ex13-machine-total-cost-background-job.md) | `test_ex13_machine_total_cost` |
| EX14 | ป้องกัน Work Order ช่วงวันซ้อนกัน | ★★★ | L07 | [ex14-prevent-overlapping-work-orders.md](ex14-prevent-overlapping-work-orders.md) | `test_ex14_overlapping_work_orders` |
| EX15 | API ยกเลิก Work Order แบบ idempotent | ★★★ | L05 | [ex15-idempotent-cancel-work-order.md](ex15-idempotent-cancel-work-order.md) | `test_ex15_cancel_work_order` |
| EX16 | Bulk assign พร้อม savepoint ราย item | ★★★ | L07 | [ex16-bulk-assign-with-savepoints.md](ex16-bulk-assign-with-savepoints.md) | `test_ex16_bulk_assign` |
| EX17 | Optimize query ที่ช้า (N+1) | ★★★ | L11 | [ex17-optimize-slow-query.md](ex17-optimize-slow-query.md) | `test_ex17_optimize_query` |
| EX18 | แจ้งเตือน Work Order ที่เลยกำหนด (รายสัปดาห์) | ★★★ | L10 | [ex18-overdue-work-order-notifications.md](ex18-overdue-work-order-notifications.md) | `test_ex18_overdue_notifications` |
| EX19 | เขียน integration tests เอง | ★★★ | L11 | [ex19-write-integration-tests.md](ex19-write-integration-tests.md) | ตรวจโดยผู้สอน (mutation check) |
| EX20 | Preventive Maintenance Plan ครบวงจร | ★★★ | L12 | [ex20-preventive-maintenance-plan.md](ex20-preventive-maintenance-plan.md) | `test_ex20_preventive_plan` |
| EX21 | หน้า Vue "My Work Orders" | ★★ | L09 | [ex21-vue-my-work-orders-page.md](ex21-vue-my-work-orders-page.md) | manual + `npm run typecheck` / `npm run build` |
| EX22 | หน้า Vue รายละเอียด Maintenance Request พร้อมปุ่ม review | ★★ | L09 | [ex22-vue-request-detail-page.md](ex22-vue-request-detail-page.md) | manual + `npm run typecheck` / `npm run build` |

ชื่อ test module เต็มคือ `factory_training.exercises.tests.<ชื่อในตาราง>`
(ไฟล์อยู่ที่ [`factory_training/exercises/tests/`](../../../factory_training/exercises/tests/))

## Exercise test คืออะไร และทำไมถึงถูก skip

แอป reference มี **baseline test suite** (`bench run-tests --app factory_training`) ที่ต้องผ่าน 100% เสมอ
ส่วน **exercise test** คือ test ที่อธิบาย "สิ่งที่ยังไม่มีในระบบ" จึง **ตั้งใจให้ fail** จนกว่าคุณจะทำแบบฝึกหัดเสร็จ
ถ้าปล่อยให้รันปกติ baseline จะแดงตลอด จึงถูก skip ไว้ด้วย decorator `@exercise("EXnn")`
ใน [`factory_training/exercises/tests/base.py`](../../../factory_training/exercises/tests/base.py)

เปิดใช้ exercise test เฉพาะบน **test site** (ไม่ใช่ dev site ที่มี sample data):

```bash
# 1) เปิด exercise tests บน test site
bench --site ft-test.localhost set-config enable_exercise_tests 1

# 2) ถ้าแบบฝึกหัดสร้าง/แก้ DocType หรือ Report ต้อง migrate ก่อน
bench --site ft-test.localhost migrate

# 3) รันเฉพาะ test ของข้อที่ทำ
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex12_spare_part_usage_report

# 4) ปิดเมื่อเสร็จ (เพื่อให้ baseline run ปกติไม่รวม exercise tests)
bench --site ft-test.localhost set-config enable_exercise_tests 0
```

หรือเปิดเฉพาะครั้งเดียวด้วย environment variable:
`FT_EXERCISES=1 bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex12_spare_part_usage_report`

> ถ้าใช้ Frappe Manager ให้รันคำสั่งเหล่านี้ใน `fm shell factory-training.localhost`
> (ซึ่งจะอยู่ที่ `/workspace/frappe-bench` ให้อัตโนมัติ)

**ผลที่คาดหวัง**
- ก่อนเริ่มทำ: test ของข้อนั้น **FAIL/ERROR** (เป็นเรื่องปกติ — มันคือ "โจทย์")
- หลังทำเสร็จ: test ของข้อนั้น **OK** และ baseline suite ยัง **OK** ทั้งหมด
  (`bench --site ft-test.localhost run-tests --app factory_training`)

## ขั้นตอนการทำแบบฝึกหัด (เหมือนทำงานจริงในทีม)

```mermaid
flowchart LR
    A[อ่านบทเรียน + โจทย์] --> B[git switch -c feature/exNN-...]
    B --> C[รัน exercise test<br/>ดูให้ FAIL ก่อน]
    C --> D[ลงมือทำทีละ requirement]
    D --> E[รัน exercise test<br/>จน OK]
    E --> F[รัน baseline suite<br/>+ ruff]
    F --> G[commit + push<br/>เปิด Pull Request]
    G --> H[Code review<br/>แก้ตาม feedback]
```

1. อ่านบทเรียนที่เกี่ยวข้อง และอ่านโจทย์ให้จบทั้งไฟล์ก่อนเขียนโค้ด
2. สร้าง feature branch ตามชื่อที่แนะนำในโจทย์ เช่น `git switch -c feature/ex12-spare-part-usage-report`
3. เปิด exercise test แล้วรันให้เห็นว่า **fail** — นี่คือการยืนยันว่า test ทดสอบสิ่งที่ยังไม่มีจริง
4. ทำทีละ requirement รัน test บ่อย ๆ อ่าน error message ให้ละเอียด
5. เมื่อ exercise test ผ่าน ให้รัน baseline suite และ `ruff check factory_training` / `ruff format factory_training`
6. commit เป็นก้อนเล็กที่มีความหมาย แล้วเปิด Pull Request ตาม [`../../GIT_WORKFLOW.md`](../../GIT_WORKFLOW.md)
   และตรวจตัวเองด้วย [`../../CODE_REVIEW_CHECKLIST.md`](../../CODE_REVIEW_CHECKLIST.md)

## กติกาสำคัญ

- **ห้ามแก้ exercise test ให้ผ่าน** — test คือ "สัญญา" (contract) ของ feature ถ้าคิดว่า test ผิด ให้คุยกับผู้สอน
- **ห้ามแก้ไฟล์ของ Frappe Framework** (`apps/frappe/...`) ทุกอย่างต้องทำในแอป `factory_training`
- กฎธุรกิจต้องอยู่ **ฝั่ง server** (controller / service) เสมอ การซ่อนปุ่มใน UI ไม่ใช่ security
- ไม่เรียก `frappe.db.commit()` ใน controller / service / API (ยกเว้นมีเหตุผลที่อธิบายได้ เช่น CLI script)
- ถ้าแก้ไฟล์ JSON ของ DocType/Report ด้วยมือ ต้องเปลี่ยนค่า `modified` ไม่เช่นนั้น `bench migrate` จะไม่ import ใหม่
- เวลาที่ระบุในโจทย์เป็นค่าประมาณสำหรับคนที่อ่านบทเรียนแล้ว ไม่ต้องกังวลถ้าใช้นานกว่า
