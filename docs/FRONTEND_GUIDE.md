# Frontend Guide — Vue 3 + Frappe UI

> เอกสารนี้อธิบาย frontend แบบ **optional** ของ Factory Maintenance Training Lab
> ส่วน backend (DocType, API, Workflow, Report, Test) ทำงานได้ครบโดยไม่ต้อง build frontend เลย
> ใช้คู่กับ [Lesson 09](exercises/lesson_09.md) และแบบฝึกหัด [EX21](exercises/practice/ex21-vue-my-work-orders-page.md), [EX22](exercises/practice/ex22-vue-request-detail-page.md)

## 1. ภาพรวม

| หัวข้อ | ค่า |
|---|---|
| Framework | Vue 3 (Composition API, `<script setup lang="ts">`) + TypeScript (strict) |
| UI library | **frappe-ui 1.2.0** (`package.json`: `"frappe-ui": "^1.2.0"`) |
| Build tool | Vite 6 + `frappe-ui/vite` plugin |
| CSS | Tailwind CSS 3 + preset ของ frappe-ui |
| URL | `https://<site>/maintenance` (เช่น http://factory-training.localhost/maintenance) |
| Source | [`frontend/`](../frontend) |
| Build output | `factory_training/public/frontend/` และ `factory_training/www/maintenance.html` (อยู่ใน `.gitignore`) |

> **เรื่องเวอร์ชัน:** โจทย์เดิมระบุ `frappe-ui: ^1.0.2` แต่ตอนสร้างโปรเจกต์ (พ.ย. 2026) เวอร์ชันล่าสุดคือ 1.2.0
> และทีมเลือกใช้เวอร์ชันใหม่ ทุก API ในเอกสารนี้ตรวจจาก source ที่ติดตั้งจริงใน
> `frontend/node_modules/frappe-ui/src/` (ไม่ได้อ้างจากเว็บ docs ซึ่งอาจเป็นคนละเวอร์ชัน)
> ถ้าอัปเกรด frappe-ui ให้ตรวจ API อีกครั้งตามหัวข้อ [9. วิธีตรวจ API ของ frappe-ui ด้วยตัวเอง](#9-วิธีตรวจ-api-ของ-frappe-ui-ด้วยตัวเอง)

### ทำไมเป็น "optional"

- ผู้เรียนต้องเข้าใจ Frappe (DocType, Controller, Permission) ก่อน — Desk (`/app`) ใช้งานระบบได้ครบทุกอย่างอยู่แล้ว
- Frontend เป็น *ผู้ใช้* ของ backend เท่านั้น: ไม่มี business rule ใดอยู่ใน Vue
  ถ้าลบ `frontend/` ทิ้ง ระบบยังถูกต้องและปลอดภัยเหมือนเดิม

## 2. โครงสร้างไฟล์

```text
frontend/
├── package.json / package-lock.json   # dependencies (lockfile ล็อก frappe-ui 1.2.0)
├── vite.config.ts                     # frappe-ui plugin, build output, dev proxy
├── tailwind.config.js                 # preset + content globs ของ frappe-ui
├── tsconfig.json                      # strict TypeScript
├── index.html                         # entry (ตอน build จะมี Jinja boot script แทรกเข้าไป)
└── src/
    ├── main.ts                        # createApp + router
    ├── App.vue                        # FrappeUIProvider + รอ session ก่อน render
    ├── router.ts                      # routes ทั้งหมดอยู่ใต้ /maintenance
    ├── types.ts                       # TypeScript interfaces ของ DocType ที่ใช้
    ├── utils.ts                       # errorMessage(), formatCurrency(), formatDate()
    ├── api/maintenance.ts             # wrapper ของ business API (call())
    ├── composables/
    │   ├── useSession.ts              # user ปัจจุบัน + roles (useCall, เรียกครั้งเดียว)
    │   └── useListFilters.ts          # resetOnFilterChange() สำหรับ useList
    ├── components/                    # AppLayout, StatusBadge, PageTitle, EmptyState,
    │                                  # ErrorState, StatCard, LoadMore, CompleteWorkOrderDialog
    └── pages/                         # 9 หน้า (ดูตารางด้านล่าง)
```

| # | หน้า | Route | ไฟล์ | สาธิต |
|---|---|---|---|---|
| 1 | Dashboard | `/` | `pages/Dashboard.vue` | `useCall()` GET custom API, loading/error/empty states |
| 2 | Machine List | `/machines` | `pages/MachineList.vue` | `useList()` + filters + load more |
| 3 | Machine Detail | `/machines/:name` | `pages/MachineDetail.vue` | `useDoc()` + `useList()` ข้อมูลที่เกี่ยวข้อง, route props |
| 4 | Spare Part List | `/spare-parts` | `pages/SparePartList.vue` | `useList()` + `useNewDoc()` ใน Dialog |
| 5 | Maintenance Request List | `/requests` | `pages/RequestList.vue` | `TabButtons`, `call()`, `dialog.confirm` / `dialog.prompt`, `toast` |
| 6 | Create Maintenance Request | `/requests/new` | `pages/RequestNew.vue` | form handling + client validation + `call()` |
| 7 | Work Order List | `/work-orders` | `pages/WorkOrderList.vue` | row-level permission (ช่างเห็นเฉพาะงานตัวเอง) |
| 8 | Work Order Detail | `/work-orders/:name` | `pages/WorkOrderDetail.vue` | `useDoc()` + workflow actions + component ที่มี props/emits |
| 9 | Maintenance Reports | `/reports` | `pages/Reports.vue` | เรียก `frappe.desk.query_report.run` ด้วย `useCall()` แบบ reactive params |

## 3. Vue คุยกับ Frappe อย่างไร

```mermaid
sequenceDiagram
    participant B as Browser (Vue app)
    participant N as nginx / Frappe web
    participant W as www/maintenance.py
    participant API as Frappe API (/api/...)
    participant C as Controller + Permission

    B->>N: GET /maintenance/work-orders
    N->>W: website_route_rules → route "maintenance"
    W-->>B: maintenance.html + boot {csrf_token, site_name, ...}
    B->>N: GET /assets/factory_training/frontend/assets/*.js
    B->>API: GET /api/v2/method/factory_training.api.session.get_session_info
    API-->>B: {data: {user, roles, is_manager, ...}}
    B->>API: GET /api/v2/document/Maintenance Work Order?fields=...&filters=...
    API->>C: get_list + permission_query_conditions
    C-->>B: {data: [...], has_next_page}
    B->>API: POST /api/method/...complete_maintenance (X-Frappe-CSRF-Token)
    API->>C: service → controller → workflow (ใน transaction เดียว)
    C-->>B: {message: {...}} หรือ error (exc_type)
```

ประเด็นสำคัญ:

1. **Authentication = session cookie** ของ Frappe — ผู้ใช้ login ที่ `/login` ตามปกติ
   ไม่มี token เก็บใน localStorage ถ้ายังไม่ login, `useSession()` จะพาไปหน้า `/login?redirect-to=...`
2. **CSRF token**: request ที่เปลี่ยนข้อมูล (POST/PUT/DELETE) ต้องส่ง header `X-Frappe-CSRF-Token`
   frappe-ui ส่งให้อัตโนมัติจาก `window.csrf_token` ซึ่ง [`www/maintenance.py`](../factory_training/www/maintenance.py)
   ใส่ไว้ใน `boot` และ plugin `jinjaBootData` แทรกเป็น `<script>window["csrf_token"] = ...</script>` ตอน build
3. **Permissions อยู่ที่ server ทั้งหมด**: หน้า Work Order List ส่ง request เหมือนกันทุกคน
   แต่ server เติมเงื่อนไข `assigned_technician = <user>` ให้ช่างเอง (hook `permission_query_conditions`)
   การซ่อนปุ่มใน Vue เป็นแค่ความสะดวก ไม่ใช่ความปลอดภัย

### REST v1 vs v2 — ต้องรู้ก่อนใช้ frappe-ui 1.x

| API | URL ที่เรียก | รูปแบบ response | ใช้ใน |
|---|---|---|---|
| `call(method, args)` | `POST /api/method/<dotted.path>` (v1) | `{"message": ...}` → resolve ด้วยค่า `message` | `src/api/maintenance.ts` |
| `useCall({url})` | URL ที่เรากำหนด — **ต้องเป็น `/api/v2/...`** | `{"data": ...}` / `{"errors": [...]}` | Dashboard, useSession, Reports, technicians |
| `useList({doctype})` | `GET /api/v2/document/<DocType>` | `{"data": [...], "has_next_page": bool}` | ทุกหน้า list |
| `useDoc({doctype, name})` | `GET /api/v2/document/<DocType>/<name>` | `{"data": {...}}` (รวม child tables) | MachineDetail, WorkOrderDetail |
| `useNewDoc(doctype, values)` | `POST /api/v2/document/<DocType>` | `{"data": {...}}` | SparePartList |
| `useDoctype(doctype)` | `POST/PUT/DELETE /api/v2/document/<DocType>[/<name>]` | `{"data": ...}` | (อธิบายในหัวข้อ 4.6) |

> **กับดัก:** ถ้าเขียน `useCall({ url: '/api/method/...' })` (v1) จะได้ `data = null` เสมอ
> เพราะ `useCall` อ่าน `response.data` ไม่ใช่ `response.message` — ดู `node_modules/frappe-ui/src/data-fetching/useCall/useCall.ts`

## 4. Frappe UI data API ที่ใช้ (ตรวจกับ 1.2.0 แล้ว)

### 4.1 `call()` — action ทางธุรกิจแบบ imperative

```ts
// src/api/maintenance.ts
import { call } from 'frappe-ui'

export function approveRequest(request: string, review_comment?: string) {
  return call<RequestResponse>('factory_training.api.maintenance_request.approve_request', {
    request,
    review_comment,
  })
}
```

- signature: `call<TResponse>(method: string, args?: Record<string, any>, options?: CallOptions): Promise<TResponse>`
- **POST เสมอ** — ตรงกับ `@frappe.whitelist(methods=["POST"])` ของ business API ทุกตัว
- ถ้า server raise exception → promise reject ด้วย error ที่มี `exc_type` และ `messages: string[]`
  (`errorMessage()` ใน `src/utils.ts` แปลงเป็นข้อความ)
- ใช้เมื่อ: กดปุ่มแล้วต้องทำ action หนึ่งครั้ง (approve, start, complete)

### 4.2 `useCall()` — request ที่ผูกกับ component (reactive)

```ts
// src/pages/Dashboard.vue
const summary = useCall<DashboardSummary>({
  url: '/api/v2/method/factory_training.api.dashboard.get_summary',
})
// template: summary.loading, summary.error, summary.data, summary.reload()
```

- options ที่ใช้ในโปรเจกต์: `url`, `method` (default `'GET'`), `params` (object หรือ getter), `immediate` (default `true`),
  `refetch` (ส่งใหม่เมื่อ params เปลี่ยน), `onError`, `cacheKey`
- ค่าที่คืน (reactive object): `data`, `error`, `loading`, `reload()`, `fetch()`, `submit(params)`
- **generic ตัวที่สองคือชนิดของ params** — ถ้าส่ง `params` ต้องระบุ:
  `useCall<ReportResult, { report_name: string; filters: string }>({...})` (ดู `pages/Reports.vue`)
  ไม่ระบุ → TypeScript error `not assignable to type '() => undefined'`
- `immediate: false` + เรียก `.fetch()` เองเมื่อพร้อม (ดู technicians ใน `WorkOrderDetail.vue`)

### 4.3 `useList()` — รายการเอกสาร

```ts
// src/pages/MachineList.vue
const filters = computed(() => ({
  machine_name: ['like', search.value] as [string, string],
  status: status.value || undefined,
}))

const machines = useList<Machine>({
  doctype: 'Machine',
  fields: ['name', 'machine_name', 'machine_category', 'location', 'status', 'next_maintenance_date'],
  filters: () => filters.value,
  orderBy: 'machine_name asc',
  limit: 20,
})
resetOnFilterChange(machines, filters)
```

- `filters` รับ object หรือ getter — frappe-ui ข้ามค่า `like` ที่ว่าง และ key ที่เป็น `undefined` หายไปเอง
  และเติม `%...%` ให้ค่า `like` อัตโนมัติ
- `refetch` default `true` → filters เปลี่ยน = ยิง request ใหม่
- **Pagination แบบ "load more":** `next()` เพิ่ม `start` แล้ว **ต่อท้าย** (append) แถวใหม่เข้า `data`;
  `hasNextPage` มาจาก `has_next_page` ของ v2 API
- **กับดัก:** ถ้าผู้ใช้กด "โหลดเพิ่ม" ไปแล้ว (start = 20) แล้วเปลี่ยน filter, useList จะดึงหน้า 2 ของผลลัพธ์ใหม่
  มาต่อท้ายข้อมูลเก่า — `resetOnFilterChange()` ใน `src/composables/useListFilters.ts` แก้โดยเรียก
  `previous()` จน `start` กลับเป็น 0 ทุกครั้งที่ filter เปลี่ยน
- ค่าที่คืน: `data`, `loading`, `error`, `hasNextPage`, `start`, `next()`, `previous()`, `reload()`,
  และ `insert`, `setValue`, `delete` (action ของ doctype นั้น)

### 4.4 `useDoc()` — เอกสารเดียว

```ts
// src/pages/WorkOrderDetail.vue
const props = defineProps<{ name: string }>()
const workOrder = useDoc<WorkOrder>({ doctype: 'Maintenance Work Order', name: () => props.name })
// workOrder.doc, workOrder.error, workOrder.reload()
```

- `name` เป็น getter → เปลี่ยน route จาก MWO-1 ไป MWO-2 แล้วโหลดใหม่เอง
- ได้ child table (`doc.parts`) มาด้วยใน request เดียว
- field ที่ผู้ใช้ไม่มีสิทธิ์อ่าน (permlevel) server ตัดออกให้แล้ว
- มี `setValue` (PUT) และ `delete` — **แต่โปรเจกต์นี้ไม่ใช้ setValue กับ status** เพราะการเปลี่ยนสถานะต้องผ่าน workflow/service

### 4.5 `useNewDoc()` — สร้างเอกสารใหม่

```ts
// src/pages/SparePartList.vue
const newPart = useNewDoc<SparePart & { part_code: string }>('Spare Part', {
  part_code: '', part_name: '', unit_of_measure: 'Pcs', standard_cost: 0, is_active: 1,
})
// template: v-model="newPart.doc.part_code" ...
const created = await newPart.submit()   // reject ถ้า server ไม่ผ่าน validation
```

- signature: `useNewDoc<T>(doctype, initialValues?, options?)` → `doc` (reactive), `submit()`, `loading`, `error`
- ใช้กับ master data ธรรมดา (Spare Part) ที่การสร้าง = insert เฉยๆ
- **ไม่ใช้** กับ Maintenance Request เพราะการแจ้งปัญหาต้อง insert + ส่งเข้า workflow ใน transaction เดียว
  → ใช้ `call('...create_request')` แทน (ดูคอมเมนต์ใน `pages/RequestNew.vue`)

### 4.6 `useDoctype()` — action ระดับ DocType (ไม่ผูกกับเอกสารใดเอกสารหนึ่ง)

```ts
import { useDoctype } from 'frappe-ui'
const parts = useDoctype<SparePart>('Spare Part')
await parts.insert.submit({ part_code: 'X-1', part_name: 'Test', standard_cost: 10 })
await parts.setValue.submit({ name: 'X-1', standard_cost: 12 })
await parts.delete.submit({ name: 'X-1' })
```

- คืน `insert`, `setValue`, `delete`, `runDocMethod`, `runMethod` — แต่ละตัวมี `submit()`, `loading`, `error`
- เหมาะกับหน้าที่ทำ action กับหลายเอกสาร (เช่น bulk toggle `is_active`)
- โปรเจกต์ baseline ไม่ได้ใช้ (ไม่มี use case ที่เหมาะ) — ใช้ได้ใน EX21/EX22 ถ้าต้องการ

### 4.7 Components และ helper อื่นที่ใช้

| ของ frappe-ui | ใช้ที่ | หมายเหตุ (1.2.0) |
|---|---|---|
| `FrappeUIProvider` | `App.vue` | ต้องครอบ app ถ้าใช้ `toast` หรือ `dialog.*` |
| `Button` | ทุกหน้า | props: `variant` (`solid/subtle/outline/ghost`), `theme` (`gray/blue/green/red`), `label`, `icon-left`, `loading`, `route`, `href` |
| `Badge` | `StatusBadge.vue` | `theme`: `gray/blue/green/amber/red/violet` |
| `FormControl` | forms | `type`: `text/number/select/textarea/checkbox/...`, `label`, `error`, `required`, `options` |
| `Combobox` | RequestNew, WorkOrderDetail | ค้นหาใน options ได้ (`[{label, value}]`) |
| `TabButtons` | RequestList, WorkOrderList | `options: [{label, value}]`, `v-model` |
| `Dialog` | SparePartList, CompleteWorkOrderDialog | `v-model:open`, `title`, `size` |
| `dialog.confirm()` / `dialog.prompt()` | RequestList, WorkOrderDetail | throw ใน `onConfirm` → แสดง error ใน dialog |
| `toast.success()` / `toast.error()` | ทุก action | notification มุมจอ |
| `Alert`, `ErrorMessage`, `LoadingText` | `ErrorState.vue`, forms | |
| ไอคอน | ทั่วไป | ใช้ class `lucide-<ชื่อ>` เช่น `icon-left="lucide-plus"` หรือ `<span class="lucide-wrench size-4" />` |
| สี | ทั่วไป | ใช้ semantic tokens: `text-ink-gray-8`, `bg-surface-gray-2`, `border-outline-gray-2` (ไม่มี `surface-white` — ใช้ `surface-base`) |

## 5. แนวคิด Vue ที่สาธิตในโค้ด

| แนวคิด | ตัวอย่างในโปรเจกต์ |
|---|---|
| Composition API, `<script setup>` | ทุกไฟล์ `.vue` |
| `ref`, `reactive`, `computed`, `watch` | `RequestNew.vue` (form = `reactive`, errors = `computed`), `useListFilters.ts` (`watch`) |
| Components | `components/*.vue` — แยกส่วนที่ใช้ซ้ำ |
| Props | `StatusBadge` (`status`), `PageTitle` (`title`, `subtitle`), `CompleteWorkOrderDialog` (`workOrder`) |
| Emits | `ErrorState` (`retry`), `LoadMore` (`more`), `CompleteWorkOrderDialog` (`completed`) |
| `v-model` บน component | `CompleteWorkOrderDialog` ใช้ `defineModel('open')` → parent เขียน `v-model:open="showComplete"` |
| Slots | `PageTitle` (`#actions`), `EmptyState` (default slot สำหรับปุ่ม) |
| Composables | `useSession()` (state ร่วมทั้ง app), `resetOnFilterChange()` |
| Router + route props | `router.ts` (`props: true`), `createWebHistory('/maintenance')` |
| Loading / Error / Empty states | ทุกหน้า: `ErrorState` → `LoadingText` → `EmptyState` → ข้อมูล |
| Form validation | `RequestNew.vue`, `CompleteWorkOrderDialog.vue` (แสดง error หลังกด submit ครั้งแรก) |
| Notifications | `toast.success/error` หลังทุก action |
| List filtering + pagination | `MachineList`, `SparePartList`, `RequestList`, `WorkOrderList` |

### ทำไม validation ฝั่ง client ถึง "ไม่พอ"

`RequestNew.vue` ตรวจว่าเลือกเครื่องจักรและคำอธิบาย ≥ 10 ตัวอักษร เพื่อให้ผู้ใช้รู้ทันที
แต่กฎเดียวกันอยู่ใน `maintenance_request.py` ด้วย และมีกฎที่ client ตรวจไม่ได้
(คำขอซ้ำ, เครื่องจักร Retired, สิทธิ์) — ทุก error จาก server ถูกแสดงผ่าน `ErrorMessage`
**อย่าย้ายกฎจาก server มาไว้ใน Vue อย่างเดียว** ใครก็เรียก API ตรงได้โดยไม่ผ่านหน้าเว็บ

## 6. การรันในเครื่อง (development)

### 6.1 ติดตั้งครั้งแรก

```bash
cd frontend
npm install          # ติดตั้งตาม package-lock.json (frappe-ui 1.2.0)
npm run typecheck    # vue-tsc --noEmit (ต้องผ่านก่อน commit)
```

### 6.2 Dev server (hot reload)

```bash
cd frontend
npm run dev                                  # Vite ที่ http://127.0.0.1:8080
# ถ้าใช้ bench start (ไม่ใช่ Frappe Manager):
FRAPPE_SERVER=http://127.0.0.1:8000 npm run dev
```

เปิด **http://factory-training.localhost:8080/maintenance** (ต้องใช้ชื่อ site ไม่ใช่ `localhost`
เพราะ Vite ส่งต่อ Host header ให้ Frappe เลือก site) — `/api`, `/login`, `/assets`, `/app` ถูก proxy ไปที่ Frappe
(ดู `server.proxy` ใน `vite.config.ts`) ล็อกอินที่ http://factory-training.localhost:8080/login ก่อน

**CSRF ตอน dev:** dev server เสิร์ฟ `index.html` เอง จึงไม่มี `window.csrf_token`
เมื่อ session มี CSRF token อยู่แล้ว (เช่น เคยเปิด Desk หรือ `/maintenance` ที่ build แล้ว) POST จะได้ `CSRFTokenError`
วิธีที่ปลอดภัยกว่าการปิด CSRF ทั้งหมด คืออนุญาตเฉพาะ origin ของ dev server — **ทำบน dev site เท่านั้น**:

```bash
bench --site factory-training.localhost set-config --parse allowed_referrers '["http://factory-training.localhost:8080"]'
# ค่านี้ถูก cache สองชั้น: site config ใน web process และค่า "allowed_referrers" ใน Redis
# ลำดับสำคัญ: restart web ก่อน แล้วค่อยล้าง Redis cache
bench restart        # Frappe Manager: docker restart fm__factory-training_localhost__frappe
bench --site factory-training.localhost clear-cache
```

> เราทดสอบจริงแล้ว: ก่อนตั้งค่า POST จาก origin `:8080` ได้ `CSRFTokenError`, หลังตั้งค่า + restart + clear-cache
> ผ่าน และ origin อื่นยังถูกบล็อก ถ้าล้าง cache **ก่อน** restart, web process เก่า (ที่ยังอ่าน config เดิม)
> จะสร้าง cache ค่าว่าง `[]` กลับมาทันที — อาการคือ "ตั้งค่าแล้วแต่ยังโดน CSRF"
> **ห้ามใช้ `ignore_csrf` หรือ `allowed_referrers` แบบนี้บน production**

### 6.3 Build สำหรับ deploy

```bash
cd frontend
npm run build        # = vue-tsc --noEmit && vite build
```

ผลลัพธ์:

- `factory_training/public/frontend/assets/*` — JS/CSS (เสิร์ฟที่ `/assets/factory_training/frontend/...`)
- `factory_training/www/maintenance.html` — HTML ที่มี Jinja `{% for key in boot %}` สำหรับ boot data

ทั้งสองอยู่ใน `.gitignore` → **ต้อง build บนเครื่องที่ deploy** (ดู [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md))
หลัง build ครั้งแรกบน bench ให้ `bench build --app factory_training` (สร้าง symlink assets) แล้วเปิด `/maintenance`

## 7. ตาราง "อะไรอยู่ที่ไหน" — Frontend vs Backend

| เรื่อง | Frontend (Vue) | Backend (Frappe) |
|---|---|---|
| ใครเห็นเมนูอะไร | `AppLayout.vue` ซ่อนเมนูตาม role (สะดวก) | Role Permission, `has_permission`, `permission_query_conditions` (บังคับจริง) |
| คำอธิบายปัญหาสั้นเกินไป | แจ้งทันทีใต้ช่องกรอก | `MaintenanceRequest.validate_problem_description()` |
| ราคาอะไหล่ | แสดง "ประมาณการ" | `set_unit_costs_from_master()` — client ส่งราคามาก็ถูกทับ |
| ปิดงานต้องมี findings/solution | ตรวจก่อนส่ง | `MaintenanceWorkOrder.validate_completion_requirements()` |
| เปลี่ยนสถานะ | เรียก business API ผ่าน `call()` | service + workflow + controller |
| ข้อความ error | `errorMessage()` แสดงผล | `exceptions.py` + `frappe.throw(..., exc=...)` |

## 8. ข้อผิดพลาดที่พบบ่อย

| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| `useCall` ได้ `data` เป็น `null` ทั้งที่ server ตอบ 200 | ใช้ URL v1 `/api/method/...` | ใช้ `/api/v2/method/...` |
| ปุ่ม/สไตล์ของ frappe-ui ไม่มีสี | ไม่ได้ใส่ `...frappeUIContent` ใน `tailwind.config.js` | Tailwind v3 ไม่ merge `content` จาก preset — ต้อง spread เอง |
| `CSRFTokenError` ตอน dev | dev server ไม่มี boot data | ตั้ง `allowed_referrers` บน dev site (หัวข้อ 6.2) |
| หน้า `/maintenance` 404 หลัง deploy | ยังไม่ได้ `npm run build` | build แล้ว `bench build --app factory_training` |
| เปลี่ยน filter แล้วแถวเก่ายังอยู่ | useList ต่อท้ายหน้าใหม่เมื่อ `start > 0` | `resetOnFilterChange()` |
| ช่างเห็นรายการว่างใน Work Orders | ไม่ใช่ bug — server กรองให้เห็นเฉพาะงานที่ assign ให้ตัวเอง | assign งานให้ช่างก่อน |
| Manager โหลดรายชื่อ User ไม่ได้ | Manager ไม่มีสิทธิ์อ่าน User (ถูกต้องแล้ว) | ใช้ `get_technicians()` API ที่คืนแค่ `name`, `full_name` |
| TypeScript error ใน `node_modules/frappe-ui/src/*.ts` | frappe-ui 1.x ส่ง source `.ts` ที่ import path ลงท้าย `.ts` | `"allowImportingTsExtensions": true` ใน `tsconfig.json` |

## 9. วิธีตรวจ API ของ frappe-ui ด้วยตัวเอง

ก่อนใช้ API ใดๆ ของ frappe-ui ให้ตรวจจากแพ็กเกจที่ติดตั้งจริง:

```bash
cd frontend
grep '"version"' node_modules/frappe-ui/package.json          # เวอร์ชันที่ติดตั้ง
grep -A3 '"node_modules/frappe-ui"' package-lock.json        # เวอร์ชันที่ lockfile ล็อกไว้
sed -n 1,200p node_modules/frappe-ui/src/index.ts             # สิ่งที่ export ทั้งหมด
cat node_modules/frappe-ui/src/data-fetching/index.ts        # useCall/useList/useDoc/useNewDoc/useDoctype
cat node_modules/frappe-ui/src/components/Button/Button.api.md   # props/emits/slots ของ component
```

ทุก component ใน 1.2.0 มีไฟล์ `*.api.md` (สร้างอัตโนมัติจาก source) ที่บอก props/emits/slots ตรงกับเวอร์ชันที่ติดตั้ง
และ `npm run typecheck` จะจับการใช้ prop ผิดชนิดได้ส่วนใหญ่ — ให้รันทุกครั้งก่อน commit
