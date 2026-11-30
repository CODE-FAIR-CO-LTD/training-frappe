# คู่มือการ Deploy (Deployment Guide)

เอกสารนี้อธิบายการนำ `factory_training` ขึ้น **production** บนเซิร์ฟเวอร์ Linux ด้วย bench, การอัปเดตเวอร์ชัน, การสำรอง/กู้คืนข้อมูล, การเฝ้าระวัง และแผนย้อนกลับ

> บทเรียนนี้เน้น development เป็นหลัก แต่ junior developer ต้องเข้าใจว่าโค้ดของตัวเองถูกรันอย่างไรบน production — เพราะหลาย bug เกิดเฉพาะเมื่อมี worker, scheduler และ nginx จริง

---

## 1. Development vs Production — อะไรต่างกัน

| | Development (เครื่องคุณ) | Production |
|---|---|---|
| รัน process ด้วย | `bench start` (honcho, หน้าต่างเดียว) หรือ Frappe Manager | **supervisor** (หรือ systemd) ดูแล gunicorn, workers, scheduler, socketio |
| Web server | `bench serve` (werkzeug, reload อัตโนมัติ) | **nginx** → gunicorn |
| `developer_mode` | `1` (แก้ DocType แล้ว export เป็นไฟล์) | **`0` เสมอ** — schema ต้องมาจาก git เท่านั้น |
| `allow_tests` | เปิดเฉพาะ test site | **ห้ามเปิด** |
| ข้อมูลฝึก (`create_sample_data`) | ได้ | **ห้าม** — ถูกบล็อกโดย `_guard()` ใน [`setup/sample_data.py`](../factory_training/setup/sample_data.py) เว้นแต่มีคนไปเปิด `developer_mode`/`allow_training_data` ซึ่งห้ามทำ |
| HTTPS | ไม่จำเป็น | **จำเป็น** (Let's Encrypt) |
| Scheduler | เปิดเมื่อต้องการทดสอบ | เปิด (`enable-scheduler`) |
| Backup | ไม่บังคับ | อัตโนมัติ + เก็บนอกเครื่อง |

---

## 2. เตรียมเซิร์ฟเวอร์ (Ubuntu 24.04)

ขั้นต่ำสำหรับระบบขนาดเล็ก: 2 vCPU, 4 GB RAM (แนะนำ 8 GB), SSD 40 GB

1. ติดตั้ง dependencies ตาม [GETTING_STARTED.md ทาง B](GETTING_STARTED.md#4-ทาง-b--bench-แบบปกติ-ไม่ใช้-docker) (Python 3.14, Node 24, MariaDB 10.6–11.8 + utf8mb4, Redis, bench)
2. สร้าง Linux user สำหรับ bench (ห้ามใช้ root):

```bash
sudo adduser frappe
sudo usermod -aG sudo frappe
su - frappe
```

3. สร้าง bench และ site:

```bash
bench init frappe-bench --frappe-branch version-16 --python "$(uv python find 3.14)"
cd frappe-bench
bench new-site maintenance.example.com --db-root-username root --admin-password '<รหัสผ่านที่แข็งแรง>'
bench get-app https://<git-server>/<team>/training-frappe.git --branch main
bench --site maintenance.example.com install-app factory_training
bench --site maintenance.example.com enable-scheduler
bench use maintenance.example.com
```

> ใช้ชื่อ site = domain จริง เพราะ nginx เลือก site จาก hostname (`dns_multitenant`)

---

## 3. ตั้งค่า Production (supervisor + nginx + SSL)

```bash
cd ~/frappe-bench
bench config dns_multitenant on
sudo bench setup production frappe          # สร้าง config ของ supervisor + nginx และ reload
```

`bench setup production` จะ:
- สร้าง `config/supervisor.conf` → gunicorn (web), `worker-short`, `worker-default`, `worker-long`, `schedule`, `socketio`, redis
- สร้าง `config/nginx.conf` → serve static files (`/assets`, `/files`) โดยตรง และ proxy ที่เหลือไป gunicorn
- ลิงก์ config เข้า `/etc/supervisor/conf.d/` และ `/etc/nginx/conf.d/`

ตรวจสอบ:

```bash
sudo supervisorctl status          # ทุก process ต้อง RUNNING
bench --site maintenance.example.com doctor     # สถานะ scheduler และ worker
```

### HTTPS ด้วย Let's Encrypt

```bash
sudo bench setup lets-encrypt maintenance.example.com
```

ต้องชี้ DNS ของ domain มาที่เซิร์ฟเวอร์และเปิด port 80/443 ก่อน (bench ตั้ง cron ต่ออายุใบรับรองให้)

### Workers และ queue ของ app นี้

| Queue | งานของ `factory_training` ที่ใช้ |
|---|---|
| `short` | `notify_request_decision`, `notify_technician_assignment`, `notify_managers_about_disabled_technician` |
| `long` | `create_maintenance_reminders` (จาก scheduler รายวัน) |
| `default` | งานของ Frappe core |

ถ้างานแจ้งเตือนช้า ให้เพิ่มจำนวน worker ของ queue นั้นใน `common_site_config.json` (`background_workers`) แล้ว `bench setup supervisor` + `sudo supervisorctl reread && sudo supervisorctl update`

---

## 4. `site_config.json` สำหรับ production

ไฟล์ `sites/maintenance.example.com/site_config.json` (bench สร้างให้ตอน `new-site` — อย่า commit ลง git เพราะมีรหัส database)

```json
{
  "db_name": "...",
  "db_password": "...",
  "encryption_key": "...",
  "developer_mode": 0,
  "allow_tests": 0
}
```

ตรวจด้วย:

```bash
bench --site maintenance.example.com show-config | grep -E "developer_mode|allow_tests|allow_training_data|enable_exercise_tests"
```

ห้ามมีค่าต่อไปนี้ใน production: `developer_mode: 1`, `allow_tests: 1`, `allow_training_data: 1`, `enable_exercise_tests: 1`

**เก็บ `encryption_key` ไว้ที่ปลอดภัย** — ถ้าหาย จะถอดรหัส password field (เช่นรหัสผ่านของ Email Account) จาก backup ไม่ได้

---

## 5. Deploy เวอร์ชันใหม่ (update)

```mermaid
flowchart LR
    A[Merge PR เข้า main<br/>CI tests ผ่าน] --> B[Backup<br/>bench backup --with-files]
    B --> C[บันทึก commit ปัจจุบัน<br/>git rev-parse HEAD]
    C --> D[Maintenance mode on]
    D --> E[git pull]
    E --> F[bench setup requirements<br/>ถ้า dependency เปลี่ยน]
    F --> G[bench migrate]
    G --> H[bench build + build frontend]
    H --> I[bench restart]
    I --> J[Maintenance mode off<br/>+ smoke test]
```

```bash
cd ~/frappe-bench
SITE=maintenance.example.com

# 1. สำรองข้อมูลก่อนเสมอ
bench --site $SITE backup --with-files

# 2. จำ commit ปัจจุบันไว้สำหรับ rollback
git -C apps/factory_training rev-parse HEAD > ~/factory_training.previous_commit

# 3. ปิดรับผู้ใช้ชั่วคราว (ผู้ใช้เห็นหน้า "under maintenance")
bench --site $SITE set-maintenance-mode on

# 4. ดึงโค้ด
git -C apps/factory_training pull origin main

# 5. ถ้า pyproject.toml / package.json เปลี่ยน
bench setup requirements

# 6. sync schema, รัน patches, import fixtures (Workflow)
bench --site $SITE migrate

# 7. build assets ของ Desk
bench build --app factory_training

# 8. (ถ้าใช้ frontend /maintenance) build Vue app — ดูคำสั่งที่ FRONTEND_GUIDE.md
#    ไฟล์ที่ build แล้วไม่ได้อยู่ใน git จึงต้อง build บนเซิร์ฟเวอร์ (หรือใน CI แล้วส่งขึ้นไป)

# 9. รีสตาร์ต web + workers + scheduler (สำคัญ: worker ไม่ reload โค้ดเอง)
bench restart

# 10. เปิดให้ใช้งาน
bench --site $SITE set-maintenance-mode off
```

### สิ่งที่ `bench migrate` ทำกับ app นี้

1. sync DocType ทุกตัวที่ `modified` ใน JSON ใหม่กว่าใน database
2. รัน patches ใน [`patches.txt`](../factory_training/patches.txt) (ตอนนี้ยังไม่มี)
3. เรียก `after_migrate` → `ensure_roles()` ([`setup/install.py`](../factory_training/setup/install.py))
4. import fixtures ทับของเดิม → **Workflow ที่ใครไปแก้ใน Desk ของ production จะถูกเขียนทับ** ถ้าต้องการเปลี่ยน workflow ให้แก้ใน dev → `export-fixtures` → commit → deploy

### ทำไมต้อง `bench restart`

worker (RQ) โหลดโค้ด Python ไว้ในหน่วยความจำ ถ้าไม่รีสตาร์ต job จะรันโค้ดเก่า หรือถ้าเพิ่ม module ใหม่จะ fail ด้วย `ModuleNotFoundError` — เราเจอปัญหานี้จริงตอนติดตั้ง app ครั้งแรก

### Smoke test หลัง deploy

- [ ] login ได้, เปิด `/app/maintenance-work-order` ได้
- [ ] สร้าง Maintenance Request ทดสอบด้วยบัญชีทดสอบ แล้วลบทิ้ง (หรือทำใน staging)
- [ ] `/app/error-log` ไม่มี error ใหม่
- [ ] `bench --site $SITE doctor` — scheduler active, workers online
- [ ] `/app/rq-job` ไม่มี job ใหม่ที่ status = failed

---

## 6. Backup และ Restore

### Backup

```bash
bench --site maintenance.example.com backup --with-files
# ได้ไฟล์ใน sites/maintenance.example.com/private/backups/
#   <timestamp>-<site>-database.sql.gz
#   <timestamp>-<site>-files.tar          (public files)
#   <timestamp>-<site>-private-files.tar
#   <timestamp>-<site>-site_config_backup.json
```

ตั้ง backup อัตโนมัติ:

```bash
bench setup backups          # เพิ่ม cron job ให้ bench backup ทุก 6 ชั่วโมง
```

**ต้องคัดลอก backup ออกนอกเครื่อง** (S3, NAS, อีก region) — backup ที่อยู่บนเครื่องเดียวกับ database ไม่ช่วยเมื่อดิสก์เสีย ทดสอบ restore อย่างน้อยเดือนละครั้ง (backup ที่ไม่เคยทดสอบ restore = ไม่มี backup)

### Restore (ลง site ใหม่ก่อนเสมอ)

```bash
# กู้คืนลง site ทดสอบก่อน อย่าทับ production ทันที
bench new-site restore-check.localhost --db-root-username root --admin-password admin
bench --site restore-check.localhost restore \
    sites/maintenance.example.com/private/backups/<ts>-database.sql.gz \
    --with-public-files  sites/maintenance.example.com/private/backups/<ts>-files.tar \
    --with-private-files sites/maintenance.example.com/private/backups/<ts>-private-files.tar
bench --site restore-check.localhost migrate
```

ถ้าต้อง restore ทับ production จริง: เปิด maintenance mode, backup สถานะปัจจุบันอีกชุด (เผื่อพลาด), แล้วใช้คำสั่งเดียวกันกับ site production — ใช้ `encryption_key` เดิมจาก `site_config_backup.json`

---

## 7. Monitoring — ดูอะไร ที่ไหน

| ดูอะไร | ที่ไหน | ใช้เมื่อ |
|---|---|---|
| Error ที่ถูก log ด้วย `frappe.log_error()` และ exception ที่ไม่ได้จับ | Desk → **Error Log** (`/app/error-log`) | ทุกวัน, หลัง deploy — reminder job ที่ fail รายเครื่องจะมาอยู่ที่นี่พร้อม reference ไปที่ Machine |
| ประวัติการรัน scheduled job | **Scheduled Job Log** (`/app/scheduled-job-log`), **Scheduled Job Type** (`/app/scheduled-job-type`) | reminder รายวันรันหรือยัง? |
| Background job ที่ค้าง/ล้มเหลว | **RQ Job** (`/app/rq-job`), **RQ Worker** (`/app/rq-worker`), `bench --site <site> show-pending-jobs` | notification ไม่มา |
| สถานะ scheduler/worker | `bench --site <site> doctor` | หลัง restart / deploy |
| log ของ app | `logs/factory_training.log` และ `sites/<site>/logs/factory_training.log` (`frappe.logger("factory_training")` ใน service) | ไล่ว่าใครอนุมัติ/ปิดงานอะไร |
| log ของ web/worker | `logs/web.error.log`, `logs/worker.error.log`, `logs/scheduler.log` | gunicorn/worker crash |
| อีเมลที่ส่งไม่ได้ | **Email Queue** (`/app/email-queue`) | ตั้ง Email Account แล้วแต่ notification email ไม่ถึง |

ตั้งค่า outgoing **Email Account** ให้ถูกต้องใน production มิฉะนั้น Error Log จะเต็มไปด้วย "Failed to send notification email" (notification ในระบบยังทำงาน แต่ผู้ใช้ไม่ได้อีเมล)

---

## 8. แผนย้อนกลับ (Rollback Plan)

| สถานการณ์ | วิธีย้อน |
|---|---|
| โค้ดใหม่มี bug แต่ **ไม่มี** schema/data เปลี่ยน | `git -C apps/factory_training checkout $(cat ~/factory_training.previous_commit)` → `bench build --app factory_training` → `bench restart` |
| migrate เปลี่ยน schema หรือ patch แก้ข้อมูลไปแล้ว | patch ของ Frappe **ย้อนอัตโนมัติไม่ได้** → maintenance mode on → checkout commit เดิม → restore database จาก backup ที่ทำก่อน deploy → `bench --site <site> migrate` → `bench restart` |
| เพิ่ม field ใหม่อย่างเดียว | โค้ดเก่าส่วนใหญ่ทำงานกับคอลัมน์เกินได้ ย้อนโค้ดอย่างเดียวพอ (คอลัมน์ค้างไว้ไม่เป็นไร) |

กฎที่ทำให้ rollback ง่าย:
- deploy ทีละน้อย บ่อย ๆ (PR เล็ก) แทนก้อนใหญ่
- อย่าลบ/เปลี่ยนชื่อ field ใน deploy เดียวกับที่เพิ่ม logic ใหม่ — แยกเป็นสองรอบ
- ทดสอบ migrate บน **staging** ที่ restore จาก backup ของ production ก่อนเสมอ

---

## 9. ทางเลือกอื่น

- **Frappe Cloud** (hosting ที่ดูแลโดยผู้สร้าง Frappe): เชื่อม Git repo ของ app แล้ว deploy ผ่าน dashboard, backup และ SSL จัดการให้ เหมาะกับทีมที่ไม่อยากดูแลเซิร์ฟเวอร์เอง — ข้อควรระวัง: frontend ของเราไม่ถูก build โดย `bench build` อัตโนมัติ (ไม่มี `package.json` ที่ root ของ app) ต้องวางขั้นตอน build เพิ่มถ้าต้องใช้ `/maintenance`
- **Frappe Manager โหมด prod**: `fm create <domain> --environment prod` แล้วเพิ่ม SSL ด้วย `fm ssl add` — สะดวกสำหรับเซิร์ฟเวอร์ภายในที่ใช้ Docker อยู่แล้ว (ทดสอบในโปรเจกต์นี้เฉพาะโหมด dev)

---

## 10. Checklist ก่อนขึ้น production

- [ ] `bench --site ft-test.localhost run-tests --app factory_training` ผ่านใน CI จาก commit ที่จะ deploy
- [ ] `ruff check factory_training` ผ่าน
- [ ] `developer_mode = 0`, ไม่มี `allow_tests` / `allow_training_data` / `enable_exercise_tests`
- [ ] ไม่มีข้อมูลฝึกหรือผู้ใช้ `ft.*@example.com` บน production
- [ ] รหัส Administrator แข็งแรงและไม่ใช่ `admin`
- [ ] HTTPS ทำงาน, port ของ MariaDB/Redis ไม่เปิดสู่ภายนอก (firewall: `bench setup firewall` หรือ `ufw`)
- [ ] scheduler เปิด, worker ทุก queue online (`bench doctor`)
- [ ] Email Account ตั้งค่าและทดสอบแล้ว
- [ ] backup อัตโนมัติ + คัดลอกนอกเครื่อง + **ทดสอบ restore แล้ว**
- [ ] มีบันทึก commit ก่อนหน้าและขั้นตอน rollback
- [ ] กำหนดผู้ใช้จริงให้ role ถูกต้อง (Maintenance User / Technician / Manager / Auditor) — ไม่ให้ System Manager กับคนที่ไม่จำเป็น
