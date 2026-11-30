# Lesson 09: Vue 3 and Frappe UI

> ระยะเวลาโดยประมาณ: 1–1.5 วัน · ต้องผ่าน Lesson 05 (Custom APIs) และ Lesson 06 (Permission) มาก่อน
> เอกสารอ้างอิงหลัก: [FRONTEND_GUIDE.md](../FRONTEND_GUIDE.md)

## 1. วัตถุประสงค์ (Learning objectives)

เมื่อจบบทนี้ ผู้เรียนจะ:

1. อธิบายได้ว่า Vue frontend คุยกับ Frappe ผ่านช่องทางใดบ้าง (session cookie, CSRF token, REST v1/v2)
2. เลือกใช้ `call()`, `useCall()`, `useList()`, `useDoc()`, `useNewDoc()`, `useDoctype()` ได้ถูกงาน และบอกเหตุผลได้
3. เขียน component ด้วย Composition API ที่มี props, emits, slots และ `v-model` ได้
4. สร้าง composable สำหรับ state ที่ใช้ร่วมกัน (เช่น session)
5. จัดการ loading / error / empty state และ notification ได้ครบ
6. เข้าใจว่าทำไม validation ฝั่ง client "ช่วยผู้ใช้" แต่ "ไม่ใช่ความปลอดภัย"
7. ตรวจ API ของ frappe-ui จากแพ็กเกจที่ติดตั้งจริง แทนการเดาจากเอกสารเวอร์ชันอื่น

## 2. แนวคิด (Concepts)

### 2.1 Frontend เป็นแค่ "ผู้ใช้อีกคน" ของ backend

ทุกอย่างที่หน้า Vue ทำ ผู้ใช้คนหนึ่งสามารถทำผ่าน `curl` ได้เหมือนกัน (ดู [API_DOCUMENTATION.md](../API_DOCUMENTATION.md))
ดังนั้น:

- **กฎธุรกิจและสิทธิ์อยู่ที่ server เสมอ** — Vue แค่ช่วยให้ผู้ใช้ทำงานถูกตั้งแต่แรก
- ถ้าซ่อนปุ่ม "อนุมัติ" จาก Maintenance User แต่ server ไม่ตรวจสิทธิ์ ผู้ใช้ก็ยิง API เองได้
  โปรเจกต์นี้จึงตรวจสิทธิ์ใน service/controller/permission hook ทุกครั้ง (Lesson 06–07)

### 2.2 Composition API ใน 5 นาที

```vue
<script setup lang="ts">
import { computed, ref } from 'vue'

const props = defineProps<{ status: string }>()      // ข้อมูลเข้าจาก parent
const emit = defineEmits<{ retry: [] }>()             // event ออกไปหา parent
const count = ref(0)                                  // state ที่เปลี่ยนได้
const double = computed(() => count.value * 2)        // ค่าที่คำนวณจาก state อื่น
</script>
```

- `ref` / `reactive` = state, `computed` = ค่าที่ derive, `watch` = ทำอะไรบางอย่างเมื่อค่าเปลี่ยน
- **Composable** = function ที่ใช้ API พวกนี้แล้วคืน state ออกมา เช่น `useSession()` ใน
  [`src/composables/useSession.ts`](../../frontend/src/composables/useSession.ts)

### 2.3 เลือก data API ให้ถูกงาน

| ต้องการ... | ใช้ | เหตุผล |
|---|---|---|
| รายการเอกสารพร้อม filter/pagination | `useList()` | ใช้ REST API มาตรฐาน — permission ทำงานอัตโนมัติ |
| เอกสารเดียว (รวม child table) | `useDoc()` | `GET /api/v2/document/<DocType>/<name>` |
| สร้าง master data ธรรมดา | `useNewDoc()` | insert ตรงๆ ไม่มี business action อื่น |
| insert/setValue/delete หลายเอกสารใน DocType เดียว | `useDoctype()` | action ระดับ DocType |
| อ่าน custom API แบบ reactive (มี loading/error) | `useCall()` | **URL ต้องเป็น `/api/v2/method/...`** |
| กดปุ่มแล้วทำ business action หนึ่งครั้ง | `call()` | POST ไป `/api/method/...` แล้วรอผล |

> **ทำไมไม่สร้าง Axios client เอง?** frappe-ui จัดการ CSRF header, รูปแบบ response/error ของ Frappe,
> และ cache ให้แล้ว การเขียน client เองคือการทำซ้ำของที่ framework มีให้ (ขัดกับหลัก Framework First)

### 2.4 CSRF และ boot data

POST/PUT/DELETE ที่ใช้ session cookie ต้องส่ง `X-Frappe-CSRF-Token` — frappe-ui อ่านจาก `window.csrf_token`
ค่านี้มาจาก [`factory_training/www/maintenance.py`](../../factory_training/www/maintenance.py) (`context.boot`)
ซึ่งถูกแทรกลงใน HTML ตอน build ด้วย plugin `jinjaBootData`

## 3. ไฟล์ที่เกี่ยวข้อง (Relevant source files)

| ไฟล์ | อ่านเพื่อ |
|---|---|
| [`frontend/package.json`](../../frontend/package.json), `package-lock.json` | เวอร์ชัน frappe-ui ที่ล็อกไว้ (1.2.0) |
| [`frontend/vite.config.ts`](../../frontend/vite.config.ts) | build output, dev proxy |
| [`frontend/src/App.vue`](../../frontend/src/App.vue) | `FrappeUIProvider`, รอ session |
| [`frontend/src/composables/useSession.ts`](../../frontend/src/composables/useSession.ts) | composable + `useCall` + redirect เมื่อยังไม่ login |
| [`frontend/src/api/maintenance.ts`](../../frontend/src/api/maintenance.ts) | `call()` wrappers |
| [`frontend/src/pages/MachineList.vue`](../../frontend/src/pages/MachineList.vue) | `useList` + filters + load more |
| [`frontend/src/pages/WorkOrderDetail.vue`](../../frontend/src/pages/WorkOrderDetail.vue) | `useDoc` + workflow actions |
| [`frontend/src/components/CompleteWorkOrderDialog.vue`](../../frontend/src/components/CompleteWorkOrderDialog.vue) | props, emits, `defineModel`, form validation |
| [`factory_training/www/maintenance.py`](../../factory_training/www/maintenance.py) | หน้า host + boot data + CSRF |
| [`factory_training/api/session.py`](../../factory_training/api/session.py) | API ที่ frontend ใช้รู้ว่าใคร login |
| [`factory_training/hooks.py`](../../factory_training/hooks.py) | `website_route_rules` สำหรับ `/maintenance/*` |

## 4. ขั้นตอน (Step-by-step)

### Step 1 — ติดตั้งและตรวจเวอร์ชัน

```bash
cd frontend
npm install
grep '"version"' node_modules/frappe-ui/package.json
cat node_modules/frappe-ui/src/data-fetching/index.ts
```

ดูว่ามี `useCall`, `useDoc`, `useDoctype`, `useList`, `useNewDoc` และใน `src/index.ts` มี `call`
→ นี่คือการ "ตรวจ API จากของจริง" ที่ต้องทำทุกครั้งก่อนใช้ library

### Step 2 — Build แล้วเปิดใน Frappe

```bash
npm run build                                  # typecheck + build
cd ..                                          # กลับไปที่ bench (หรือ fm shell)
bench build --app factory_training             # link assets (ครั้งแรก)
```

เปิด http://factory-training.localhost/maintenance แล้ว login เป็น `ft.manager@example.com`
จากนั้น logout แล้ว login เป็น `ft.tech1@example.com` — สังเกตว่าเมนู "รายงาน" หายไป
และหน้า "ใบสั่งงานซ่อม" แสดงเฉพาะงานของ Anan

### Step 3 — อ่าน request จริงใน DevTools

เปิด DevTools → Network แล้วเข้าหน้า "เครื่องจักร":

- request: `GET /api/v2/document/Machine?fields=[...]&filters=...&order_by=machine_name asc&start=0&limit=20`
- พิมพ์ในช่องค้นหา → `filters={"machine_name":["like","%CNC%"]}` (frappe-ui เติม `%` ให้)
- กด "โหลดเพิ่ม" (ถ้ามี) → `start=20`

### Step 4 — Dev server กับ hot reload

ทำตาม [FRONTEND_GUIDE.md §6.2](../FRONTEND_GUIDE.md#62-dev-server-hot-reload) (รวมการตั้ง `allowed_referrers` บน dev site)
แล้วแก้ข้อความใน `PageTitle` ของ `Dashboard.vue` → หน้าเว็บเปลี่ยนทันทีโดยไม่ต้อง build

### Step 5 — อ่านโค้ด action หนึ่งตัวตั้งแต่ปุ่มถึงฐานข้อมูล

ไล่ตาม "เริ่มงาน" ใน `WorkOrderDetail.vue`:

1. `start()` → `dialog.confirm({ onConfirm })`
2. `startMaintenance(name)` ใน `api/maintenance.ts` → `call('factory_training.api.maintenance_work_order.start_maintenance')`
3. `factory_training/api/maintenance_work_order.py:start_maintenance` → service `start_maintenance()`
4. service ตรวจสิทธิ์ `write` (has_permission hook: ต้องเป็นช่างที่ได้รับมอบหมาย) → `apply_workflow(..., "Start")`
5. controller: `validate_status_change`, `set_execution_timestamps`, `on_update` → Machine เป็น Under Maintenance
6. กลับมาที่ Vue: `toast.success(...)` แล้ว `workOrder.reload()`

### Step 6 — ทดลองให้ server ปฏิเสธ

Login เป็น `ft.manager@example.com` สร้างคำขอที่หน้า "แจ้งปัญหา" แล้วลองอนุมัติคำขอนั้นด้วยตัวเอง
→ ปุ่มอนุมัติไม่แสดงสำหรับคำขอของตัวเอง (`r.requested_by !== user`) แต่ถ้าเรียก API ตรง:

```bash
curl -X POST .../api/method/factory_training.api.maintenance_request.approve_request -d 'request=MR-...'
```

server ตอบ error เพราะ workflow ตั้ง `allow_self_approval = 0` และ controller ห้าม self-review
→ นี่คือเหตุผลที่ "ซ่อนปุ่ม" ไม่พอ

## 5. แบบฝึกหัด (Practical exercises)

### ฝึกในบท (inline drills)

1. **Props/emits:** เพิ่ม prop `size?: 'sm' | 'md'` ให้ `StatusBadge.vue` แล้วส่งต่อให้ `Badge`
   ผลลัพธ์ที่คาด: `npm run typecheck` ผ่าน และ `<StatusBadge status="Open" size="md" />` แสดงใหญ่ขึ้น
2. **useList filter:** ในหน้า Spare Part เพิ่ม filter `unit_of_measure` (FormControl type select)
   ผลลัพธ์ที่คาด: request มี `"unit_of_measure":"Kg"` เมื่อเลือก Kg และกลับไปหน้าแรกเมื่อเปลี่ยนค่า
3. **useCall:** ใน Dashboard เพิ่มปุ่มเลือก "ล่วงหน้า 7 / 30 วัน" แล้วส่ง `params: () => ({ days_ahead })` และ `refetch: true`
   ผลลัพธ์ที่คาด: request เป็น `GET .../get_summary?days_ahead=30` และรายการเครื่องจักรถึงกำหนดเปลี่ยนตาม
4. **Error state:** login เป็น `ft.tech1@example.com` แล้วเปิด `/maintenance/reports`
   ผลลัพธ์ที่คาด: เมนูรายงานไม่แสดง แต่ถ้าพิมพ์ URL เอง จะเห็นกล่อง "คุณไม่มีสิทธิ์ดูข้อมูลนี้" (server ตอบ PermissionError)

### แบบฝึกหัดหลัก

- [EX21 — Vue: หน้า "My Work Orders"](practice/ex21-vue-my-work-orders-page.md) (Intermediate)
- [EX22 — Vue: หน้ารายละเอียดคำขอซ่อมพร้อม review actions](practice/ex22-vue-request-detail-page.md) (Intermediate)

## 6. ผลลัพธ์ที่คาดหวัง (Expected output)

- `npm run build` สำเร็จ ไม่มี TypeScript error
- `/maintenance` เปิดได้ 9 หน้า เมนูเปลี่ยนตาม role
- ทุกหน้า list แสดง loading → ข้อมูล / empty state / error state ได้ถูกต้อง
- action (อนุมัติ, มอบหมาย, เริ่มงาน, ปิดงาน) แสดง toast เมื่อสำเร็จ และแสดงข้อความจาก server เมื่อไม่สำเร็จ

## 7. ข้อผิดพลาดที่พบบ่อย (Common mistakes)

| ข้อผิดพลาด | ทำไมผิด | ที่ถูก |
|---|---|---|
| `useCall({ url: '/api/method/x' })` | `useCall` อ่าน `response.data` (รูปแบบ v2) → ได้ `null` | `/api/v2/method/x` |
| ตรวจสิทธิ์ด้วย `if (isManager)` อย่างเดียว | ใครก็เรียก API ตรงได้ | ตรวจที่ server; ฝั่ง Vue แค่ซ่อนปุ่ม |
| คำนวณ `total_cost` ใน Vue แล้วส่งไป save | client แก้ค่าได้ | server คำนวณเสมอ (`calculate_maintenance_cost`) |
| เปลี่ยน status ด้วย `useDoc().setValue({status: 'Approved'})` | ข้าม workflow — controller ปฏิเสธ (`InvalidStatusTransitionError`) | เรียก business API ผ่าน `call()` |
| ใช้ `useNewDoc` สร้าง Maintenance Request | ได้แค่ Draft ไม่เข้า workflow | `call('...create_request')` |
| เขียน Axios instance เอง | ต้องจัดการ CSRF/error format เอง ซ้ำกับ frappe-ui | `call()` / `useCall()` |
| ลืม `...frappeUIContent` ใน tailwind config | component ไม่มีสไตล์ | ดู `frontend/tailwind.config.js` |
| ไม่ reset หน้าเมื่อ filter เปลี่ยน | `useList` ต่อท้ายผลลัพธ์ใหม่เข้ากับของเก่า | `resetOnFilterChange()` |

## 8. คำถามทบทวน (Knowledge-check questions)

1. ทำไมโปรเจกต์นี้ใช้ `call()` สำหรับ "อนุมัติคำขอ" แต่ใช้ `useNewDoc()` สำหรับ "เพิ่มอะไหล่"?
2. `useCall` กับ `call()` ต่างกันอย่างไร ทั้งในแง่ HTTP method, URL และรูปแบบ response?
3. ถ้าลบเงื่อนไข `r.requested_by !== user` ออกจาก `RequestList.vue` ระบบจะปลอดภัยน้อยลงหรือไม่? เพราะอะไร?
4. `window.csrf_token` มาจากไหน และทำไม dev server (`npm run dev`) ถึงไม่มีค่านี้?
5. ช่าง Anan เปิดหน้า Work Orders แล้วเห็นแค่ 2 งาน แต่ Manager เห็น 6 งาน — โค้ด Vue ส่วนไหนทำให้เป็นแบบนี้? (ตอบให้ครบทั้ง frontend และ backend)
6. เหตุใด `CompleteWorkOrderDialog` ไม่ส่ง `unit_cost` ของอะไหล่ไปกับ request?
7. อธิบายปัญหาที่ `resetOnFilterChange()` แก้ และเกิดจากพฤติกรรมใดของ `useList`
8. ถ้าอัปเกรด frappe-ui เป็นเวอร์ชันใหม่ คุณจะตรวจอย่างไรว่า `useDoc` ยังมี option `name` เป็น getter ได้?
9. ทำไม `get_technicians()` ต้องเป็น custom API แทนการใช้ `useList({ doctype: 'User' })`?

## 9. เกณฑ์การผ่าน (Completion criteria)

- [ ] build frontend และเปิด `/maintenance` บน dev site ได้ด้วย training users อย่างน้อย 3 role
- [ ] ทำ inline drills ข้อ 1–4 ครบ และ `npm run typecheck` ผ่าน
- [ ] ส่ง PR ของ EX21 และ EX22 ที่ผ่าน `npm run build` และผ่านการ review ตาม [CODE_REVIEW_CHECKLIST.md](../CODE_REVIEW_CHECKLIST.md)
- [ ] ตอบคำถามทบทวนได้อย่างน้อย 7 จาก 9 ข้อ (ผู้สอนตรวจด้วย `instructor/answer_key/lesson_09.md`)
- [ ] อธิบายเส้นทางของ action หนึ่งตัวตั้งแต่ปุ่มใน Vue ถึง controller ได้ (Step 5)
