# EX21 Solution — Vue: หน้า "งานของฉัน"

> สำหรับผู้สอนเท่านั้น · ไฟล์ reference: `files/frontend/src/pages/MyWorkOrders.vue`, `files/frontend/src/router.ts`,
> `files/frontend/src/components/AppLayout.vue` (คัดลอกทับ baseline ได้ทันที)
> **ตรวจแล้ว:** นำไฟล์ทับสำเนา baseline frontend → `vue-tsc --noEmit` ผ่าน และ `vite build` ผ่าน (ทดสอบบน frappe-ui 1.2.0)

## แนวทางที่ถูกต้องและเหตุผล

1. **filter `assigned_technician` อย่างชัดเจน** — `permission_query_conditions` จำกัดเฉพาะ "restricted technician"
   (role Technician โดยไม่มี Manager/Auditor/System Manager) ผู้ใช้ที่มีทั้งสอง role จะเห็นทุกงาน
   หน้า "งานของฉัน" มีความหมายทางธุรกิจว่า *ของฉัน* จึงต้องกรองเอง — นี่ไม่ใช่การทำ security ซ้ำ แต่เป็น requirement ของหน้า
2. **filters เป็น `computed` + getter** ส่งให้ `useList` → frappe-ui refetch เองเมื่อแท็บเปลี่ยน
   และ `resetOnFilterChange()` ป้องกันการต่อท้ายผลลัพธ์ผิดหน้า
3. **ปุ่ม "เริ่มงาน" เรียก `startMaintenance()`** (wrapper ของ `call()`) — การเริ่มงานเป็น business action
   (workflow + ตั้งเวลาเริ่ม + เปลี่ยนสถานะเครื่องจักร) ไม่ใช่การ setValue
4. **`.reload()` หลัง action** — ให้ server เป็นแหล่งความจริง ไม่แก้ array ในหน่วยความจำเอง
5. **เมนูตาม role** ใช้ `isTechnician` จาก `useSession()` (UX เท่านั้น)

## ขั้นตอน

1. สร้าง `pages/MyWorkOrders.vue` (ดู reference)
2. เพิ่ม route `/my-work-orders` ใน `router.ts`
3. เพิ่มรายการ `{ label: 'งานของฉัน', to: '/my-work-orders', show: isTechnician.value }` ใน `AppLayout.vue`
4. `npm run typecheck && npm run build` → `bench build --app factory_training` → ทดสอบตาม scenarios

## ตัวอย่างที่ผิด และทำไมผิด

```ts
// ❌ 1) เปลี่ยนสถานะด้วย generic update
await useDoctype('Maintenance Work Order').setValue.submit({ name: wo.name, status: 'In Progress' })
```
ข้าม service/workflow: ไม่มีการตรวจ role ของ transition, ไม่ตั้ง `actual_start_date`, เครื่องจักรไม่เปลี่ยนเป็น Under Maintenance
(ในระบบนี้ controller จะปฏิเสธด้วย `InvalidStatusTransitionError` อยู่แล้ว แต่ผู้เรียนต้องเข้าใจว่า *ทำไม* ไม่ควรลอง)

```ts
// ❌ 2) ดึงทุกงานแล้วกรองใน browser
const all = useList({ doctype: 'Maintenance Work Order', limit: 1000 })
const mine = computed(() => all.data?.filter((w) => w.assigned_technician === user.value))
```
โหลดข้อมูลเกินจำเป็น, pagination พัง (limit), และสำหรับ manager+technician ส่งข้อมูลทุกงานมาที่ browser

```ts
// ❌ 3) สร้าง list ใหม่ทุกครั้งที่เปลี่ยนแท็บ
watch(tab, () => { list = useList({...}) })
```
composable ควรสร้างครั้งเดียวใน setup — การสร้างใหม่ใน watcher ทำให้ request เก่าไม่ถูกยกเลิกและ reactivity หลุด

## Review notes / Grading (รวม 10 คะแนน, ใช้ในหมวด Frontend Integration)

| เกณฑ์ | คะแนน |
|---|---|
| filter ถูกต้อง (`assigned_technician` + status) ผ่าน useList | 3 |
| ใช้ business API สำหรับเริ่มงาน + loading/toast/error | 3 |
| loading/error/empty states และ reset pagination | 2 |
| เมนูตาม role, typecheck/build ผ่าน, ไม่แก้ backend | 2 |
