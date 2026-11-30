# EX22 Solution — Vue: หน้ารายละเอียดคำขอซ่อม พร้อม Review Actions

> สำหรับผู้สอนเท่านั้น · ไฟล์ reference: `files/frontend/src/pages/RequestDetail.vue`,
> `files/frontend/src/components/ReviewPanel.vue`, `files/frontend/src/router.ts`, `files/frontend/src/pages/RequestList.vue`
> **ตรวจแล้ว:** นำไฟล์ทับสำเนา baseline frontend → `vue-tsc --noEmit` ผ่าน และ `vite build` ผ่าน (frappe-ui 1.2.0)

## แนวทางที่ถูกต้องและเหตุผล

1. **แยก data (page) ออกจาก actions (component)** — `RequestDetail.vue` ถือ `useDoc`, `ReviewPanel.vue` รับ `request` ทาง props
   และ `emit('reviewed')` ให้ parent `reload()` → ReviewPanel นำไปใช้ที่อื่นได้ (เช่น dialog ในหน้ารายการ) และทดสอบง่าย
2. **`canReview` คำนวณที่ page** จาก role + ownership — เป็น UX เท่านั้น server ตรวจซ้ำสองชั้น
   (workflow `allow_self_approval: 0` และ `validate_review_decision()`)
3. **reject ต้องมีเหตุผล** — ตรวจที่ client เพื่อ feedback ทันที, กฎจริงอยู่ใน `before_submit` ของ controller
4. **สร้างใบสั่งงานผ่าน API ที่ idempotent** — กดซ้ำได้ผลเดิม (`changed: false`)
5. **ลำดับ route** — `/requests/new` ต้องมาก่อน `/requests/:name` ไม่งั้น "new" จะถูกตีความเป็นชื่อเอกสาร

## ตัวอย่างที่ผิด และทำไมผิด

```vue
<!-- ❌ ReviewPanel โหลดเอกสารเองอีกรอบ -->
<script setup>
const props = defineProps<{ name: string }>()
const doc = useDoc({ doctype: 'Maintenance Request', name: () => props.name })
</script>
```
ได้ข้อมูลสองชุดที่อาจไม่ตรงกัน และ parent ไม่รู้ว่าต้อง reload เมื่อไร — ควรรับข้อมูลทาง props แล้วแจ้งกลับทาง emit

```ts
// ❌ อนุมัติด้วยการ submit ตรงๆ
await call('frappe.client.submit', { doc: { ...request, status: 'Approved' } })
```
ข้าม service (`@atomic`, idempotency, logging) และพึ่งพฤติกรรม workflow ของ generic API —
controller ของระบบนี้จะปฏิเสธในหลายกรณี แต่หลักคือ *action ทางธุรกิจต้องผ่าน API ทางธุรกิจ*

```ts
// ❌ ซ่อนปุ่มแล้วถือว่าปลอดภัย
const canReview = computed(() => isManager.value)   // และไม่แสดง error จาก server
```
manager อนุมัติคำขอของตัวเองไม่ได้อยู่แล้ว (server) แต่ UI ที่ไม่แสดง error ทำให้ผู้ใช้กดแล้ว "ไม่เกิดอะไรขึ้น"

## Review notes / Grading (10 คะแนน)

| เกณฑ์ | คะแนน |
|---|---|
| useDoc + route props ถูกต้อง, `/requests/new` ยังทำงาน | 2 |
| ReviewPanel มี typed props/emits และไม่ fetch เอง | 3 |
| actions ผ่าน `src/api/maintenance.ts`, loading/toast/error ครบ | 3 |
| canReview + validation ฝั่ง client เหมาะสม, typecheck/build ผ่าน | 2 |
