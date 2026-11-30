# EX22 — Vue: หน้ารายละเอียดคำขอซ่อม พร้อม Review Actions

| | |
|---|---|
| ระดับ | Intermediate |
| บทเรียน | [Lesson 09 — Vue 3 and Frappe UI](../lesson_09.md) |
| เวลาโดยประมาณ | 3–4 ชั่วโมง |
| Branch ที่แนะนำ | `feature/vue-request-detail` |
| การตรวจ | manual + `npm run typecheck` + `npm run build` (ไม่มี Python exercise test) |

## Problem statement

ผู้จัดการซ่อมบำรุงอนุมัติคำขอจากหน้ารายการได้ แต่ไม่เห็นรายละเอียดเต็ม และไม่เห็นว่าใครพิจารณา/ด้วยเหตุผลอะไร
ผู้แจ้ง (operator) ก็อยากเห็นผลการพิจารณาของคำขอตัวเองในที่เดียว
ต้องการหน้ารายละเอียดคำขอที่ทุก role ใช้ได้ และมีแผง "การพิจารณา" ที่เป็น component แยก

## Requirements

1. route ใหม่ `/requests/:name` → `frontend/src/pages/RequestDetail.vue` (ใช้ `props: true`)
   — ระวังลำดับ route: `/requests/new` ต้องยังทำงาน
2. โหลดเอกสารด้วย `useDoc()` แสดง: เลขที่, เครื่องจักร, สถานะ, ความเร่งด่วน, วันที่แจ้ง, ผู้แจ้ง, คำอธิบายปัญหา
3. สร้าง component `frontend/src/components/ReviewPanel.vue`
   - **props:** `request` (เอกสาร), `canReview` (boolean)
   - **emits:** `reviewed` (หลัง action สำเร็จ — parent เป็นคน reload)
   - ถ้า `status = Open` และ `canReview` → ช่องความเห็น + ปุ่ม "อนุมัติ" / "ไม่อนุมัติ"
   - ถ้ามี `reviewed_by` → แสดงผู้พิจารณาและ `review_comment`
   - ถ้า `status = Approved` และ `canReview` → ปุ่ม "สร้าง / เปิดใบสั่งงาน" (idempotent API) แล้วไปหน้า Work Order
4. `canReview` = เป็น Manager **และ** ไม่ใช่ผู้แจ้งเอง (คำนวณใน page)
5. Action ทั้งหมดผ่านฟังก์ชันใน `src/api/maintenance.ts` (`approveRequest`, `rejectRequest`, `createWorkOrder`)
6. แสดง error จาก server ใน component (เช่น self-approval, reject ไม่มีเหตุผล)
7. ในหน้า `RequestList.vue` เลขที่คำขอเป็นลิงก์ไปหน้ารายละเอียด
8. ห้ามแก้ backend

## Expected behavior

- operator1 เปิดคำขอของตัวเอง → เห็นรายละเอียดและผลพิจารณา แต่ไม่มีปุ่มอนุมัติ
- operator1 เปิด URL คำขอของ operator2 → error state "คุณไม่มีสิทธิ์..." (server: If Owner)
- manager อนุมัติ → toast → หน้า reload แสดงสถานะ Approved และผู้พิจารณา
- manager กด "ไม่อนุมัติ" โดยไม่ใส่เหตุผล → แจ้งเตือนทันที (client) และถ้าข้ามได้ server ก็ปฏิเสธ
- manager กด "สร้าง / เปิดใบสั่งงาน" สองครั้ง → ได้ใบสั่งงานเดิม

## Relevant files

- `frontend/src/pages/WorkOrderDetail.vue` — useDoc + actions + component ลูก
- `frontend/src/components/CompleteWorkOrderDialog.vue` — ตัวอย่าง props/emits
- `frontend/src/pages/RequestList.vue` — approve/reject ด้วย `dialog.*`
- `factory_training/maintenance_management/doctype/maintenance_request/maintenance_request.py` — กฎ review

## Hints

1. `useDoc({ doctype: 'Maintenance Request', name: () => props.name })`
2. ให้ ReviewPanel ไม่รู้จัก useDoc เลย — รับข้อมูลผ่าน props และบอก parent ผ่าน emit
3. ตัวแปร `busy` แบบ `ref<'approve' | 'reject' | null>` ช่วยให้ปุ่มแสดง loading ถูกตัว
4. route `/requests/:name` ต้องประกาศ **หลัง** `/requests/new`
5. คิดว่าถ้า manager สร้างคำขอเอง ปุ่มอนุมัติควรแสดงไหม แล้วตรวจกับ `fixtures/workflow.json` (`allow_self_approval`)

## Acceptance criteria

- [ ] `npm run typecheck` และ `npm run build` ผ่าน
- [ ] ReviewPanel มี `defineProps` + `defineEmits` แบบมี type และไม่เรียก useDoc/useList เอง
- [ ] `/requests/new` ยังทำงาน และ `/requests/MR-...` เปิดหน้ารายละเอียด
- [ ] ทุก action แสดง loading, toast และ error จาก server
- [ ] ผลทดสอบตาม scenarios ด้านล่างครบ

## Test scenarios (manual)

| # | ผู้ใช้ | ขั้นตอน | ผลที่คาด |
|---|---|---|---|
| 1 | ft.manager | เปิดคำขอสถานะ Open ของ operator1 → อนุมัติ | สถานะ Approved, reviewed_by = manager |
| 2 | ft.manager | คำขอ Open อีกใบ → ไม่อนุมัติโดยไม่ใส่เหตุผล | ข้อความ "กรุณาระบุเหตุผล..." ไม่มี request ไป server |
| 3 | ft.manager | ใส่เหตุผลแล้วไม่อนุมัติ | สถานะ Rejected, แสดงเหตุผล |
| 4 | ft.manager | คำขอ Approved → สร้างใบสั่งงาน 2 ครั้ง | ไปหน้าใบสั่งงานเดียวกันทั้งสองครั้ง |
| 5 | ft.operator1 | เปิดคำขอของตัวเอง | ไม่มีปุ่ม action, เห็นผลพิจารณา |
| 6 | ft.operator1 | เปิดคำขอของ operator2 ด้วย URL | error state ไม่มีสิทธิ์ |
