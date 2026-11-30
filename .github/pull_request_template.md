## สรุป (What & Why)

<!-- ทำอะไร และทำไม (ลิงก์งาน/แบบฝึกหัด เช่น docs/exercises/practice/ex09-reassign-technician.md) -->

- งาน/แบบฝึกหัด:
- ปัญหาเดิม:
- แนวทางที่เลือก และทางเลือกที่ไม่เลือก (ถ้ามี):

## การเปลี่ยนแปลง

<!-- รายการไฟล์/ส่วนที่เปลี่ยน -->

- [ ] DocType / fields:
- [ ] Controller:
- [ ] Service / API:
- [ ] Permissions / Workflow / Fixtures:
- [ ] Background job / hooks:
- [ ] Report:
- [ ] Frontend:
- [ ] Docs:

## ผลกระทบ

- Migration ที่ต้องรัน (`bench migrate`, patch, fixtures):
- Permission ที่เปลี่ยน (role ใดเห็น/ทำอะไรได้เพิ่ม/ลด):
- ต้อง restart workers หรือ build frontend หรือไม่:

## วิธีทดสอบ (ใส่ผลจริง ห้ามเดา)

```text
$ bench --site ft-test.localhost run-tests --app factory_training
<วางบรรทัด "Ran N tests ... OK" ที่ได้จริง>

$ bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_exNN_...
<ถ้ามี>

$ ruff check factory_training
```

ขั้นตอนทดสอบด้วยมือ (ผู้ใช้ที่ใช้ทดสอบ, สิ่งที่คาดว่าจะเห็น):

1.

## Checklist (ดู docs/CODE_REVIEW_CHECKLIST.md)

- [ ] กฎธุรกิจอยู่ที่ server (controller/service) ไม่ใช่แค่ frontend
- [ ] ตรวจ permission ที่ server, ไม่มี `ignore_permissions` ที่ไม่จำเป็น
- [ ] ไม่มี `frappe.db.commit()` ใน controller/service/API
- [ ] ไม่มี query ใน loop (N+1)
- [ ] มี test สำหรับกรณีผ่านและไม่ผ่าน และรันแล้วจริง
- [ ] DocType JSON ที่แก้ export จาก Desk หรือ bump `modified`
- [ ] ไม่มี secret, site_config, build output ใน commit
- [ ] (frontend) `npm run typecheck` และ `npm run build` ผ่าน
