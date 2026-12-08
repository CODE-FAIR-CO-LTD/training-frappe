# training-frappe — Factory Maintenance Training Lab

โปรเจกต์ฝึกอบรม **Frappe Framework** แบบลงมือทำ สำหรับนักพัฒนาที่ไม่เคยใช้ Frappe มาก่อน
ผู้เรียนจะได้ศึกษาแอปพลิเคชัน ERP ขนาดเล็กที่ทำงานได้จริง — ระบบซ่อมบำรุงเครื่องจักรในโรงงาน —
แล้วต่อยอดผ่านบทเรียน 12 บท แบบฝึกหัด 22 ข้อ โปรเจกต์ capstone และการสอบปฏิบัติ
เป้าหมายคือให้เข้าใจ **ว่าทำไม** framework ถึงออกแบบแบบนี้ ไม่ใช่แค่จำ **วิธีเขียน**

| | |
|---|---|
| Frappe app | `factory_training` (repo นี้คือ root ของแอป) |
| Module | Maintenance Management |
| Framework | Frappe Framework **v16** (ทดสอบบน 16.61.0, Python 3.14) — **ไม่ต้องใช้ ERPNext** |
| Frontend (optional) | Vue 3 + TypeScript + **frappe-ui 1.2.0** ที่ `/maintenance` |
| Tests | 132 baseline tests (ผ่านทั้งหมด) + exercise tests ที่ปิดไว้โดย default |
| เอกสาร | ภาษาไทย (ศัพท์เทคนิค/โค้ดเป็นภาษาอังกฤษ) |

## สถานการณ์ทางธุรกิจ

พนักงานแจ้งปัญหาเครื่องจักร → ผู้จัดการซ่อมบำรุงพิจารณาและสร้างใบสั่งงาน → ช่างลงมือซ่อม บันทึกอะไหล่ที่ใช้ และปิดงาน →
ผู้จัดการและผู้ตรวจสอบดูต้นทุนและประวัติเครื่องจักร

```mermaid
flowchart LR
    U[Maintenance User<br/>แจ้งปัญหา] -->|Maintenance Request| M[Maintenance Manager<br/>อนุมัติ / ไม่อนุมัติ]
    M -->|Maintenance Work Order| T[Maintenance Technician<br/>เริ่มงาน → ปิดงาน + อะไหล่]
    T -->|ต้นทุน + ประวัติ| R[Reports / Dashboard]
    A[Maintenance Auditor<br/>อ่านอย่างเดียว] --> R
```

DocTypes: Machine, Machine Category, Factory Location, Spare Part, Maintenance Request (submittable + workflow),
Maintenance Work Order (submittable + workflow), Maintenance Work Order Part (child table), Maintenance Settings (single)

## เริ่มต้นอย่างรวดเร็ว

ขั้นตอนเต็ม (ทั้ง Frappe Manager/Docker และ bench แบบปกติ) อยู่ที่ [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)

ติดตั้งเครื่องมือฝั่งเครื่องตัวเองก่อน (`fm`, `bench`, `ruff`, `pre-commit` ตามเวอร์ชันที่ล็อกไว้ใน `tools/requirements.txt`):

```bash
git clone <url-ของ-repo-นี้> training-frappe && cd training-frappe
./tools/setup.sh                  # สร้าง .venv ด้วย Python 3.13 (ต้องมี git และ uv หรือ python3.13)
source .venv/bin/activate         # ทำทุกครั้งที่เปิด terminal ใหม่
```

> `.venv` นี้ใช้ Python **3.13** เพราะ Frappe Manager ยังไม่รองรับ 3.14 ส่วน Frappe เองรันบน Python **3.14** ภายใน bench (คนละ environment กัน)

```bash
# ภายใน bench ที่มี Frappe v16 (อย่าติดตั้งทับ site ที่ใช้งานอยู่แล้ว — สร้าง site ใหม่)
bench get-app <url-ของ-repo-นี้>
bench new-site factory-training.localhost --install-app factory_training
bench --site factory-training.localhost set-config developer_mode 1
bench --site factory-training.localhost execute factory_training.setup.sample_data.create_sample_data
bench start                       # แล้วเปิด http://factory-training.localhost:8000/app

# site แยกสำหรับรัน test
bench new-site ft-test.localhost --install-app factory_training
bench --site ft-test.localhost set-config allow_tests true
bench --site ft-test.localhost run-tests --app factory_training
```

ผู้ใช้สำหรับฝึก (ข้อมูลสมมติทั้งหมด, รหัสผ่านอยู่ใน `factory_training/setup/sample_data.py`):
`ft.operator1@example.com`, `ft.operator2@example.com` (Maintenance User), `ft.tech1@example.com`, `ft.tech2@example.com`
(Maintenance Technician), `ft.manager@example.com` (Maintenance Manager), `ft.auditor@example.com` (Maintenance Auditor)

## แผนที่ของ repository

```text
.
├── factory_training/                 # Frappe app (Python package)
│   ├── hooks.py                      # จุดเชื่อมกับ framework (fixtures, permissions, doc_events, scheduler, routes)
│   ├── api/                          # Custom API แบบ thin (whitelisted methods)
│   ├── maintenance_management/       # module หลัก
│   │   ├── doctype/                  # DocType JSON + controllers + DocType tests
│   │   ├── services/                 # business use cases + cost calculation
│   │   ├── queries/                  # Query Builder (permission-aware)
│   │   ├── permissions.py            # row-level permission hooks
│   │   ├── jobs/  events/            # background jobs, doc_events
│   │   ├── report/                   # 1 Query Report + 4 Script Reports
│   │   └── tests/                    # integration tests (workflow, API, permissions, transactions, jobs, reports)
│   ├── exercises/                    # starter code + exercise tests (ข้ามโดย default)
│   ├── fixtures/                     # Workflow, Workflow State, Workflow Action Master
│   ├── setup/                        # after_install + sample data (ข้อมูลสมมติ)
│   └── www/maintenance.py            # หน้า host ของ Vue frontend
├── frontend/                         # Vue 3 + frappe-ui (optional)
├── tools/                            # setup.sh + requirements สำหรับ .venv ของเครื่องมือ CLI (fm, bench, ruff)
├── docs/                             # เอกสารผู้เรียน (ภาษาไทย) + บทเรียน + แบบฝึกหัด
├── instructor/                       # สำหรับผู้สอนเท่านั้น: เฉลย, rubric, คู่มือ review
└── .github/pull_request_template.md
```

## เอกสาร

เริ่มที่ **[docs/README.md](docs/README.md)** (สารบัญและลำดับการอ่าน) และ **[docs/LEARNING_PATH.md](docs/LEARNING_PATH.md)** (เส้นทางการเรียน 12 บท)

| เอกสาร | เนื้อหา |
|---|---|
| [GETTING_STARTED](docs/GETTING_STARTED.md) | ติดตั้ง bench/site/app, sample data, รัน test, reset |
| [FRAPPE_FUNDAMENTALS](docs/FRAPPE_FUNDAMENTALS.md) | แนวคิดพื้นฐานของ Frappe |
| [ARCHITECTURE](docs/ARCHITECTURE.md) | layer ต่างๆ และกฎว่าโค้ดแต่ละแบบควรอยู่ที่ไหน |
| [DATABASE_DESIGN](docs/DATABASE_DESIGN.md) | ER diagram และทุก field |
| [DATABASE_ACCESS](docs/DATABASE_ACCESS.md) | DocType ถูกเก็บใน MariaDB อย่างไร + วิธีต่อ DB โดยตรง (bench mariadb, Adminer, GUI, read-only user) |
| [API_DOCUMENTATION](docs/API_DOCUMENTATION.md) | REST API มาตรฐาน + custom API พร้อม curl และ Postman |
| [PERMISSION_GUIDE](docs/PERMISSION_GUIDE.md) | role, permlevel, user permission, row-level hooks |
| [WORKFLOW_GUIDE](docs/WORKFLOW_GUIDE.md) | workflow ทั้งสองชุด, status กับ docstatus |
| [FRONTEND_GUIDE](docs/FRONTEND_GUIDE.md) | Vue 3 + frappe-ui 1.2.0 |
| [TESTING_GUIDE](docs/TESTING_GUIDE.md) | การเขียนและรัน test |
| [DEPLOYMENT_GUIDE](docs/DEPLOYMENT_GUIDE.md) | ขึ้น production |
| [GIT_WORKFLOW](docs/GIT_WORKFLOW.md) / [CODE_REVIEW_CHECKLIST](docs/CODE_REVIEW_CHECKLIST.md) | การทำงานเป็นทีม |
| [FINAL_EXAM](docs/FINAL_EXAM.md) | การสอบปฏิบัติ |

## หลักการวิศวกรรมของโปรเจกต์

Framework First · กฎธุรกิจอยู่ที่ backend · controller เล็กและชัด · API บาง · service สำหรับ use case ที่ซับซ้อน ·
ตรวจสิทธิ์ที่ server อย่างชัดเจน · ไม่ commit ใน service · ป้องกันการทำซ้ำ/คำขอซ้ำ · งานช้าไปอยู่ background job ·
มี test อัตโนมัติ · ไม่แก้ไฟล์ของ Frappe core · ไม่ปลอมผลการทดสอบ

## License

MIT — ดู [license.txt](license.txt) · ข้อมูลตัวอย่าง (บริษัท บุคคล หมายเลขซีเรียล) เป็นข้อมูลสมมติทั้งหมด


https://claude.ai/artifact/PW4651qY8hi2QCvhs4XEtV#slide-3a9b76b09666