# EX21 — Vue: หน้า "งานของฉัน" (My Work Orders)

| | |
|---|---|
| ระดับ | Intermediate |
| บทเรียน | [Lesson 09 — Vue 3 and Frappe UI](../lesson_09.md) |
| เวลาโดยประมาณ | 2–3 ชั่วโมง |
| Branch ที่แนะนำ | `feature/vue-my-work-orders` |
| การตรวจ | manual + `npm run typecheck` + `npm run build` (ไม่มี Python exercise test) |

## Problem statement

ช่างซ่อมบำรุงบ่นว่าหน้า "ใบสั่งงานซ่อม" มีข้อมูลเยอะเกินไปเวลาใช้บนแท็บเล็ตหน้างาน
พวกเขาอยากได้หน้าเดียวที่บอกว่า "วันนี้ต้องทำอะไร": งานที่รอเริ่ม และงานที่กำลังทำ
พร้อมปุ่ม "เริ่มงาน" ที่กดได้ทันทีจากรายการโดยไม่ต้องเปิดเอกสาร

## Requirements

1. เพิ่มหน้าใหม่ที่ route `/my-work-orders` (ไฟล์ `frontend/src/pages/MyWorkOrders.vue`)
2. แสดงเฉพาะ Maintenance Work Order ที่ `assigned_technician` = ผู้ใช้ปัจจุบัน
   — **ต้องใส่ filter นี้เอง** (อย่าพึ่ง server อย่างเดียว: ผู้ใช้ที่เป็นทั้ง Manager และ Technician เห็นงานทุกคน)
3. มีแท็บ 2 แท็บ: "รอเริ่มงาน" (`Open`) และ "กำลังทำ" (`In Progress`)
4. ใช้ `useList()` พร้อม "โหลดเพิ่ม" (`next()`) และกลับไปหน้าแรกเมื่อเปลี่ยนแท็บ
5. แถวที่เป็น `Open` มีปุ่ม "เริ่มงาน" ที่เรียก business API `start_maintenance` ผ่าน `call()`
   (ใช้ฟังก์ชันที่มีอยู่แล้วใน `src/api/maintenance.ts`) แสดง loading บนปุ่มของแถวนั้น และ toast เมื่อสำเร็จ/ล้มเหลว
6. แถวที่เป็น `In Progress` ลิงก์ไปหน้า Work Order Detail เพื่อปิดงาน
7. มี loading state, error state และ empty state ที่ต่างกันตามแท็บ
8. เพิ่มเมนู "งานของฉัน" ใน `AppLayout.vue` ที่แสดง **เฉพาะ** ผู้ที่มี role Maintenance Technician
9. ห้ามแก้ backend

## Expected behavior

- login เป็น `ft.tech1@example.com` → เมนู "งานของฉัน" ปรากฏ → เห็นเฉพาะงานของ Anan
- กด "เริ่มงาน" → toast สำเร็จ → งานย้ายไปแท็บ "กำลังทำ" (หลัง reload รายการ)
- login เป็น `ft.manager@example.com` (ไม่มี role Technician) → ไม่เห็นเมนูนี้
- ถ้า server ปฏิเสธ (เช่น งานถูก reassign ไปแล้ว) → toast แสดงข้อความจาก server

## Relevant files

- `frontend/src/pages/WorkOrderList.vue` — ตัวอย่าง useList + TabButtons + resetOnFilterChange
- `frontend/src/pages/WorkOrderDetail.vue` — ตัวอย่างเรียก `startMaintenance()`
- `frontend/src/composables/useSession.ts` — `user`, `isTechnician`
- `frontend/src/router.ts`, `frontend/src/components/AppLayout.vue`
- `factory_training/maintenance_management/permissions.py` — ทำไม server กรองให้ technician "ล้วน" เท่านั้น

## Hints

1. เริ่มจากคัดลอกโครง `WorkOrderList.vue` แล้วตัดสิ่งที่ไม่ใช้ออก
2. filters ควรเป็น `computed` ที่อ่าน `user.value` และ `tab.value` แล้วส่งให้ `useList` เป็น getter
3. ใช้ `ref<string | null>` เก็บชื่องานที่กำลังเริ่ม เพื่อให้ `:loading` แสดงเฉพาะปุ่มแถวนั้น
4. หลังเริ่มงานสำเร็จ เรียก `.reload()` ของ list — ไม่ต้องแก้ข้อมูลใน array เอง
5. เมนู: ดู `navigation` ใน `AppLayout.vue` มี field `show` อยู่แล้ว

## Acceptance criteria

- [ ] `npm run typecheck` และ `npm run build` ผ่าน
- [ ] request ของหน้า (DevTools → Network) มี `"assigned_technician":"<user>"` และ `"status":"Open"`/`"In Progress"`
- [ ] ปุ่มเริ่มงานใช้ `startMaintenance()` จาก `src/api/maintenance.ts` (ไม่เขียน fetch/axios เอง)
- [ ] เปลี่ยนแท็บหลังกด "โหลดเพิ่ม" แล้วรายการไม่ปนกัน
- [ ] เมนูแสดงตาม role ถูกต้องทั้ง 3 กรณี (tech1, manager, operator1)
- [ ] ไม่มี business rule ใหม่ใน Vue (เช่น ไม่ตรวจว่า "งานนี้เริ่มได้ไหม" เองนอกจากสถานะเพื่อแสดงปุ่ม)

## Test scenarios (manual)

| # | ผู้ใช้ | ขั้นตอน | ผลที่คาด |
|---|---|---|---|
| 1 | ft.tech1 | เปิด `/maintenance/my-work-orders` | เห็นงาน Open ของ Anan เท่านั้น |
| 2 | ft.tech1 | กดเริ่มงานแถวแรก | toast สำเร็จ, งานหายจากแท็บ Open และอยู่ในแท็บกำลังทำ |
| 3 | ft.tech2 | เปิดหน้าเดียวกัน | ไม่เห็นงานของ Anan |
| 4 | ft.manager | ดูเมนู | ไม่มี "งานของฉัน" |
| 5 | ft.tech1 | ปิด Docker/เน็ต แล้วกด reload | error state พร้อมปุ่มลองใหม่ |
