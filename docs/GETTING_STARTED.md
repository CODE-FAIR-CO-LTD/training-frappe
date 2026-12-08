# เริ่มต้นใช้งาน (Getting Started)

เอกสารนี้พาคุณตั้งค่าเครื่องให้รัน **Factory Maintenance Training Lab** (Frappe app ชื่อ `factory_training`) ได้ครบ ตั้งแต่ติดตั้งโปรแกรมพื้นฐาน, สร้าง bench และ site, ติดตั้ง app, โหลดข้อมูลตัวอย่าง ไปจนถึงรัน automated test

> **กฎเหล็กก่อนเริ่ม — ห้ามเขียนทับของเดิม**
> - ห้าม `bench new-site` ทับ site ที่มีอยู่แล้ว และห้ามใช้ `--force` กับ site ที่มีข้อมูลจริง
> - ห้าม `bench get-app` ทับโฟลเดอร์ `apps/<app>` ที่มีอยู่ (bench จะถามก่อน — ให้ตอบ **No** ถ้าไม่แน่ใจ)
> - ห้าม `fm delete` / `bench drop-site` bench หรือ site ของคนอื่น ให้สร้างของใหม่ที่ชื่อไม่ซ้ำแทน
> - ก่อนทำอะไรที่ย้อนกลับไม่ได้ ให้ `bench --site <site> backup --with-files` ก่อนเสมอ
>
> เหตุผล: bench หนึ่งตัวอาจมีหลาย site และหลาย app ที่คนอื่นใช้อยู่ การเขียนทับคือการลบงานของคนอื่น

---

## 1. ภาพรวม: เราจะสร้างอะไรบ้าง

```mermaid
flowchart LR
    subgraph Bench["bench: frappe-bench/"]
        direction TB
        Apps["apps/<br/>frappe (framework)<br/>factory_training (app ของเรา)"]
        subgraph Sites["sites/"]
            Dev["factory-training.localhost<br/>(site สำหรับพัฒนา + ข้อมูลตัวอย่าง)"]
            Test["ft-test.localhost<br/>(site สำหรับรัน test เท่านั้น)"]
        end
    end
    DB[(MariaDB<br/>1 database ต่อ 1 site)]
    Redis[(Redis<br/>cache + queue)]
    Sites --> DB
    Bench --> Redis
```

| สิ่งที่ใช้ | เวอร์ชันที่ทดสอบแล้วในโปรเจกต์นี้ |
|---|---|
| Frappe Framework | **16.61.0** (branch `version-16`) |
| Python (ใน bench) | **3.14.2** (Frappe v16 ต้องการ `>=3.14,<3.15`) |
| Python (เครื่องมือ CLI ใน `.venv`) | **3.13** — `./tools/setup.sh` สร้างให้ (Frappe Manager ต้องการ `>=3.13,<3.14`) |
| Frappe Manager (`fm`) | 0.19.0 |
| Node.js | **24** (Frappe v16 ต้องการ `node >= 24`) |
| bench CLI | 5.31.1 |
| MariaDB | 10.6.28 (Frappe v16 รองรับ 10.6 – 11.8) |
| Redis | 8 (image `redis:8-alpine` ของ Frappe Manager) |
| frappe-ui (frontend เสริม) | 1.2.0 |

ไม่ต้องติดตั้ง ERPNext — app นี้ใช้แค่ Frappe Framework

มี 2 ทางให้เลือก:

- **ทาง A — Frappe Manager (Docker)**: ง่ายที่สุดและเป็นวิธีที่ใช้สร้าง/ทดสอบโปรเจกต์นี้จริง ทุกอย่าง (MariaDB, Redis, nginx, worker) อยู่ใน container
- **ทาง B — bench แบบปกติ**: ติดตั้งทุกอย่างลงเครื่องตรง ๆ ได้เห็นว่าแต่ละชิ้นคืออะไร (ใกล้เคียง production)

---

## 2. Prerequisites

### ทุกระบบปฏิบัติการ

- Git
- พื้นที่ดิสก์ว่างอย่างน้อย ~10 GB และ RAM 8 GB ขึ้นไป (Docker แนะนำ 16 GB)
- Editor (VS Code แนะนำ) และ terminal

### macOS

```bash
# Homebrew: https://brew.sh
brew install git
# ทาง A: ติดตั้ง Docker Desktop แล้วเปิดให้ทำงาน (ไอคอนวาฬต้องขึ้น "running")
# ทาง B: ดูหัวข้อ 4.1
```

### Linux (Ubuntu 24.04 เป็นตัวอย่าง)

```bash
sudo apt update
sudo apt install -y git curl
# ทาง A: ติดตั้ง Docker Engine ตามเอกสารของ Docker แล้วเพิ่มตัวเองเข้า group docker
#        sudo usermod -aG docker $USER   (logout/login ใหม่)
```

### Windows

ใช้ **WSL2 + Ubuntu** แล้วทำตามขั้นตอนของ Linux ทั้งหมด *ภายใน* WSL (อย่าเก็บโค้ดไว้ใต้ `/mnt/c/...` เพราะช้ามากและมีปัญหาเรื่อง file permission ให้เก็บไว้ใน home ของ WSL เช่น `~/work/`)
สำหรับทาง A ให้ติดตั้ง Docker Desktop และเปิด "Use the WSL 2 based engine"

---

## 3. ทาง A — Frappe Manager (Docker) ✅ วิธีที่ใช้จริงในโปรเจกต์นี้

[Frappe Manager](https://github.com/rtCamp/Frappe-Manager) (`fm`) สร้าง bench ให้ใน Docker โดยอัตโนมัติ: แต่ละ bench มี container ของ frappe (web), worker, scheduler, socketio, redis และใช้ MariaDB กลางร่วมกัน (`fm_global-db`)

### 3.1 ติดตั้ง Frappe Manager

```bash
git clone <url-ของ-repo-นี้> training-frappe && cd training-frappe
./tools/setup.sh                 # สร้าง .venv (Python 3.13) พร้อม fm, bench, ruff, pre-commit ตาม tools/requirements.txt
source .venv/bin/activate        # ทำทุกครั้งที่เปิด terminal ใหม่
fm --version                     # ต้องได้ 0.19.0
docker info                      # ต้องไม่ error — ถ้า error ให้เปิด Docker Desktop ก่อน
```

`tools/setup.sh` ต้องมี `git` และ [uv](https://docs.astral.sh/uv/) (แนะนำ: `curl -LsSf https://astral.sh/uv/install.sh | sh` — uv ดาวน์โหลด Python 3.13 ให้เอง) หรือมี `python3.13` อยู่ในเครื่อง สคริปต์รันซ้ำได้ ถ้า `.venv` เดิมสร้างด้วย Python เวอร์ชันอื่นจะสร้างใหม่ให้

> **ทำไมไม่ `pipx install frappe-manager` ตรง ๆ:** Frappe Manager 0.19 ขึ้นไปรองรับเฉพาะ Python 3.13
> ถ้า pipx ใช้ Python 3.14 (เช่น เพราะเห็นว่า Frappe v16 ใช้ 3.14) pip จะถอยไปติดตั้ง fm 0.18.0 โดยไม่เตือน
> แล้ว `fm` จะพังตั้งแต่เริ่มด้วย `ValueError: Field 'alg' in JSONObject 'Header' has no type annotation.`
> Python 3.14 ใช้ *ภายใน* bench เท่านั้น — ส่วน `fm` รันบนเครื่องคุณ ถ้าเคยติดตั้งแบบนั้นไว้ให้ `pipx uninstall frappe-manager` ก่อน

### 3.2 ตรวจสอบของเดิมก่อนสร้าง (อย่าข้ามขั้นนี้)

```bash
fm list                                   # มี bench อะไรอยู่แล้วบ้าง
ls ~/frappe/sites/                        # FM เก็บ bench ไว้ที่นี่
```

ถ้ามีชื่อ `factory-training.localhost` อยู่แล้ว **อย่าลบ** ให้ใช้ของเดิม หรือสร้างชื่อใหม่ เช่น `factory-training-<ชื่อคุณ>.localhost`

### 3.3 สร้าง bench + site (Frappe v16, developer mode)

```bash
fm create factory-training.localhost --apps frappe:version-16 --environment dev --developer-mode enable
```

ใช้เวลาหลายนาทีในครั้งแรก (ดาวน์โหลด image) เมื่อเสร็จ FM จะแสดงตารางข้อมูล เช่น

- Frappe Username / Password: `administrator` / `admin`
- Root DB User / Root DB Password (ใช้ตอนสร้าง site ที่สอง — **เก็บเป็นความลับ**)
- URL: http://factory-training.localhost

ดูข้อมูลนี้ซ้ำได้ด้วย `fm info factory-training.localhost`

โฟลเดอร์ของ bench บนเครื่องคุณ: `~/frappe/sites/factory-training.localhost/workspace/frappe-bench/`
(ใน container คือ `/workspace/frappe-bench/`)

### 3.4 เข้าไปใน container

```bash
fm shell factory-training.localhost          # เปิด shell ที่ /workspace/frappe-bench
```

หรือใช้ Docker ตรง ๆ (ชื่อ container คือ `fm__<ชื่อ bench โดยแทน - ด้วย _ ตามรูปแบบของ FM>__frappe`):

```bash
docker ps --format '{{.Names}}' | grep factory          # ดูชื่อ container
docker exec -it -u frappe -w /workspace/frappe-bench fm__factory-training_localhost__frappe bash
```

> **FM quirk ที่เจอจริง:** `fm shell factory-training.localhost -c "bench new-app --help"` จะ crash ด้วย `KeyError: 'services'`
> เพราะ FM ไปอ่าน `--help` เป็น option ของตัวเอง วิธีเลี่ยง: ส่งคำสั่งทาง stdin
> ```bash
> printf '%s\n' 'bench new-app --help' | fm shell factory-training.localhost
> ```
> หรือใช้ `docker exec ... bash -lc "<คำสั่ง>"` แทน

### 3.5 นำ app เข้า bench

ทำใน container (`fm shell`):

```bash
# จาก Git remote ของทีม (วิธีปกติ)
bench get-app https://<git-server>/<team>/training-frappe.git --branch main
```

bench จะ clone repo ไว้ที่ `apps/` และตั้งชื่อโฟลเดอร์ตามชื่อ Python package คือ `apps/factory_training`
จากนั้นแก้โค้ดได้ที่ `~/frappe/sites/factory-training.localhost/workspace/frappe-bench/apps/factory_training/` บนเครื่องคุณโดยตรง (เป็น git clone ปกติ — commit/push จากที่นี่ได้) หรือเปิด VS Code ที่ต่อเข้า container ด้วย `fm code factory-training.localhost`

### 3.6 ติดตั้ง app ลง site

```bash
bench --site factory-training.localhost install-app factory_training
```

สิ่งที่เกิดขึ้น (อ่าน [FRAPPE_FUNDAMENTALS.md](FRAPPE_FUNDAMENTALS.md) ประกอบ):
1. สร้างตารางของ DocType ทั้ง 8 ตัว (`tabMachine`, `tabMaintenance Request`, …)
2. เรียก `after_install` → [`factory_training/setup/install.py`](../factory_training/setup/install.py) สร้าง Role 4 ตัว และบันทึกค่าเริ่มต้นของ Maintenance Settings
3. import fixtures ([`factory_training/fixtures/`](../factory_training/fixtures/)) → Workflow State, Workflow Action, และ Workflow ทั้งสองตัว

### 3.7 รีสตาร์ต worker หลังติดตั้ง app (สำคัญมาก)

worker/scheduler container ที่เริ่มทำงาน **ก่อน** ติดตั้ง app จะไม่เห็น Python package ใหม่ → background job ทุกตัวจะ fail ด้วย `ModuleNotFoundError: No module named 'factory_training'` (เราเจอจริง — notification ทั้งหมดหายเงียบ)

```bash
# รันบนเครื่องคุณ (นอก container)
docker restart fm__factory-training_localhost__short-worker \
               fm__factory-training_localhost__long-worker \
               fm__factory-training_localhost__schedule

# หรือให้ FM รีสตาร์ต service ทั้งหมดของ bench (web, workers, redis, nginx)
fm restart factory-training.localhost
```

ทำแบบนี้ทุกครั้งที่แก้โค้ด Python ที่ background job ใช้ด้วย — worker ไม่ reload โค้ดเอง (ถ้าหน้าเว็บยังเห็นโค้ดเก่า ให้รีสตาร์ต container `fm__factory-training_localhost__frappe` ด้วย)

ไปต่อที่ [หัวข้อ 5](#5-สร้าง-site-สำหรับรัน-test-ft-testlocalhost)

---

## 4. ทาง B — bench แบบปกติ (ไม่ใช้ Docker)

### 4.1 ติดตั้ง dependencies

**Ubuntu 24.04**

```bash
sudo apt update
sudo apt install -y git curl build-essential pkg-config \
    mariadb-server mariadb-client libmariadb-dev \
    redis-server xvfb libfontconfig wkhtmltopdf cron

# Python 3.14 ผ่าน uv
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.14

# Node.js 24 ผ่าน nvm + yarn
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/master/install.sh | bash
source ~/.bashrc
nvm install 24
npm install -g yarn

# bench CLI: ใช้ตัวใน .venv ของ repo (เวอร์ชันล็อกไว้)
git clone <url-ของ-repo-นี้> ~/work/training-frappe && cd ~/work/training-frappe
./tools/setup.sh && source .venv/bin/activate
bench --version                     # 5.31.1
```

**macOS**

```bash
brew install python@3.14 mariadb redis node@24 pkg-config uv
brew services start mariadb
brew services start redis
npm install -g yarn
git clone <url-ของ-repo-นี้> ~/work/training-frappe && cd ~/work/training-frappe
./tools/setup.sh && source .venv/bin/activate    # bench CLI จาก .venv ของ repo
```

> `.venv` ใช้ Python 3.13 แต่ bench ต้องสร้าง env ของ Frappe ด้วย 3.14 — จึงต้องใส่ `--python` ตอน `bench init` เสมอ (หัวข้อ 4.3)

ตรวจว่า MariaDB อยู่ในช่วงที่ Frappe v16 รองรับ (10.6 – 11.8): `mariadb --version`
(Frappe จะเตือนตอนสร้าง site ถ้าเวอร์ชันเก่ากว่า 10.6 หรือใหม่กว่า 11.8)

### 4.2 ตั้งค่า MariaDB ให้ใช้ utf8mb4

แก้ไฟล์ config ของ MariaDB (Ubuntu: `/etc/mysql/mariadb.conf.d/50-server.cnf`, macOS/Homebrew: `$(brew --prefix)/etc/my.cnf`) เพิ่ม:

```ini
[mysqld]
character-set-client-handshake = FALSE
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci

[mysql]
default-character-set = utf8mb4
```

```bash
sudo systemctl restart mariadb        # macOS: brew services restart mariadb
sudo mariadb-secure-installation      # ตั้งรหัส root ของ MariaDB
```

ทำไม: ภาษาไทยและ emoji ต้องใช้ `utf8mb4` ถ้าใช้ `utf8` เก่าจะบันทึกตัวอักษรบางตัวไม่ได้

### 4.3 สร้าง bench

```bash
cd ~/work                             # โฟลเดอร์ที่คุณต้องการ — ตรวจว่ายังไม่มี frappe-bench อยู่
bench init frappe-bench --frappe-branch version-16 --python "$(uv python find 3.14)"
cd frappe-bench
```

`bench init` จะ clone Frappe ไว้ที่ `apps/frappe`, สร้าง Python virtualenv ที่ `env/`, ติดตั้ง Node packages และ build assets

### 4.4 สร้าง site

```bash
bench new-site factory-training.localhost --admin-password admin --db-root-username root
# จะถาม MariaDB root password ที่ตั้งไว้ในข้อ 4.2
```

`*.localhost` ทุกชื่อชี้มาที่เครื่องตัวเองอัตโนมัติในเบราว์เซอร์สมัยใหม่ จึงไม่ต้องแก้ `/etc/hosts`

### 4.5 นำ app เข้า bench และติดตั้ง

```bash
# จาก Git remote ของทีม
bench get-app https://<git-server>/<team>/training-frappe.git --branch main
# หรือจาก repo ที่ clone ไว้บนเครื่อง (path ต้องอยู่นอกโฟลเดอร์ apps/)
bench get-app ~/work/training-frappe

bench --site factory-training.localhost install-app factory_training
```

### 4.6 เปิด developer mode และ scheduler

```bash
bench --site factory-training.localhost set-config developer_mode 1
bench --site factory-training.localhost enable-scheduler
bench --site factory-training.localhost clear-cache
```

- **developer mode** ทำให้การแก้ DocType ใน Desk ถูก export กลับเป็นไฟล์ JSON ใน app (สำหรับ commit ลง git) และสร้าง type hints ใน controller ให้ (เพราะ [`hooks.py`](../factory_training/hooks.py) เปิด `export_python_type_annotations = True`) — **ห้ามเปิดใน production**
- **scheduler** ต้องเปิดเพื่อให้ `scheduler_events` (การแจ้งเตือนเครื่องจักรที่ใกล้ถึงรอบซ่อมบำรุง) ทำงาน

### 4.7 เริ่ม development server

```bash
bench start
```

`bench start` รัน web server, socketio, redis, scheduler และ worker ตาม `Procfile` เปิด http://factory-training.localhost:8000 แล้ว login ด้วย `Administrator` / `admin`

`bench serve` (web) ในโหมด dev จะ reload เมื่อไฟล์ Python เปลี่ยน แต่ **worker ไม่ reload** — หลังแก้โค้ดที่ background job ใช้ ให้หยุด `bench start` (Ctrl+C) แล้วสั่งใหม่

---

## 5. สร้าง site สำหรับรัน test (`ft-test.localhost`)

**ทำไมต้องแยก site?** Test framework ของ Frappe rollback ข้อมูลหลังจบแต่ละ test class ก็จริง แต่บางขั้นตอน (เช่นการสร้าง test record ของ framework) จะ commit ลง database ถ้ารัน test บน site ที่ใช้พัฒนา/มีข้อมูลตัวอย่าง ข้อมูลจะปนกัน และการทดลองที่เปลี่ยน schema (เช่น แบบฝึกหัดที่สร้าง DocType ใหม่) อาจทิ้งของค้างไว้ site แยกจึงปลอดภัยกว่า

### Frappe Manager

```bash
fm shell factory-training.localhost
bench new-site ft-test.localhost \
    --db-root-username root --db-root-password '<Root DB Password จาก fm info>' \
    --admin-password admin --install-app factory_training
bench --site ft-test.localhost set-config allow_tests true
bench --site ft-test.localhost set-config developer_mode 1
```

### bench แบบปกติ

```bash
bench new-site ft-test.localhost --admin-password admin --db-root-username root --install-app factory_training
bench --site ft-test.localhost set-config allow_tests true
```

`allow_tests` ต้องเป็น `true` ไม่อย่างนั้น `run-tests` จะปฏิเสธการรัน (เป็นการป้องกันไม่ให้ใครเผลอรัน test บน production)

---

## 6. รัน automated tests

```bash
# ทั้ง app (baseline — ต้องผ่านทั้งหมด 132 tests)
bench --site ft-test.localhost run-tests --app factory_training

# เฉพาะ DocType เดียว
bench --site ft-test.localhost run-tests --doctype "Machine"

# เฉพาะ module เดียว
bench --site ft-test.localhost run-tests --module factory_training.maintenance_management.tests.test_workflow
```

ผลที่คาดหวัง:

```
Ran 132 tests in ~10s
OK
```

### Exercise tests (แบบฝึกหัด)

Exercise test อธิบาย feature ที่ **ยังไม่มี** ใน baseline โดยตั้งใจ จึง fail จนกว่าคุณจะทำแบบฝึกหัดเสร็จ ค่าเริ่มต้นถูก skip ไว้ (baseline จึงเขียวเสมอ) เปิดใช้เฉพาะตอนทำแบบฝึกหัด:

```bash
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex02_machine_warranty
bench --site ft-test.localhost set-config enable_exercise_tests 0      # ปิดเมื่อเสร็จ
```

ดูรายละเอียดใน [TESTING_GUIDE.md](TESTING_GUIDE.md) และกลไก gate ที่ [`factory_training/exercises/tests/base.py`](../factory_training/exercises/tests/base.py)

---

## 7. ข้อมูลตัวอย่างและผู้ใช้สำหรับฝึก

ข้อมูลทั้งหมดเป็นของสมมติ (บริษัท/บุคคล/serial number ไม่มีอยู่จริง อีเมลใช้โดเมน `example.com` ที่สงวนไว้ จึงไม่มีอีเมลหลุดไปหาใครจริง)
คำสั่งเหล่านี้ทำงานได้เฉพาะ site ที่เปิด `developer_mode` หรือ `allow_training_data` เท่านั้น (ดู `_guard()` ใน [`factory_training/setup/sample_data.py`](../factory_training/setup/sample_data.py)) — ป้องกันการสร้างข้อมูลฝึกบน production

```bash
# ทุกอย่าง: master data + ผู้ใช้ฝึก + Maintenance Request / Work Order ในทุกสถานะ
bench --site factory-training.localhost execute factory_training.setup.sample_data.create_sample_data

# เฉพาะผู้ใช้ฝึก 6 คน
bench --site factory-training.localhost execute factory_training.setup.sample_data.create_training_users

# ลบข้อมูลตัวอย่าง (ลบเฉพาะ record ตัวอย่าง ข้อมูลที่คุณสร้างเองยังอยู่) — ต้องยืนยัน
bench --site factory-training.localhost execute factory_training.setup.sample_data.reset_sample_data \
    --kwargs "{'confirm': 'yes'}"
```

ข้อมูลตัวอย่างถูกสร้าง **ผ่าน service function ตัวเดียวกับที่ API ใช้ และ login เป็นผู้ใช้ที่เหมาะสม** (`frappe.set_user`) ข้อมูลตัวอย่างจึงผ่าน business rule ทุกข้อ — ไม่มี "ข้อมูลผี" ที่ระบบจริงสร้างไม่ได้

### ผู้ใช้ฝึก (รหัสผ่าน `Train#Factory2026`)

| User | Role | ใช้ฝึกอะไร |
|---|---|---|
| `ft.operator1@example.com` | Maintenance User | แจ้งปัญหาเครื่องจักร เห็นเฉพาะ request ของตัวเอง |
| `ft.operator2@example.com` | Maintenance User | เหมือนด้านบน + มี **User Permission** เห็นเฉพาะเครื่องจักรใน "Plant B - Press Shop" |
| `ft.tech1@example.com` | Maintenance Technician | เห็น/ทำงานเฉพาะ Work Order ที่ถูก assign |
| `ft.tech2@example.com` | Maintenance Technician | ใช้ทดสอบว่าช่างคนอื่นมองไม่เห็นงานของกัน |
| `ft.manager@example.com` | Maintenance Manager | อนุมัติ request, สร้าง/assign Work Order, ยกเลิกงาน |
| `ft.auditor@example.com` | Maintenance Auditor | อ่านอย่างเดียว ดูรายงาน |

เปลี่ยนรหัสผ่านเริ่มต้นได้ด้วย `--kwargs "{'password': '...'}"` หรือกำหนด `training_user_password` ใน `site_config.json`

### ข้อมูลที่จะได้หลัง `create_sample_data`

- Machine Category 5 ประเภท, Factory Location 3 แห่ง, Machine 8 เครื่อง (มีทั้ง Active, Inactive, Retired, และเครื่องที่ถึงรอบซ่อมแล้ว/ใกล้ถึง)
- Spare Part 10 รายการ (1 รายการ inactive)
- Maintenance Request 8 ใบ ครบทุกสถานะ (Draft, Open, Approved, Rejected)
- Maintenance Work Order 6 ใบ ครบทุกสถานะ (Draft, Open, In Progress, Completed) พร้อมค่าแรง/อะไหล่

ทดสอบ scheduled job ด้วยมือ (ไม่ต้องรอข้ามวัน):

```bash
bench --site factory-training.localhost execute \
    factory_training.maintenance_management.jobs.maintenance_reminders.send_upcoming_maintenance_reminders
```

แล้ว login เป็น `ft.manager@example.com` ดูกระดิ่งแจ้งเตือนมุมขวาบน

---

## 8. Frontend (Vue 3 + Frappe UI) — ทางเลือกเสริม

Backend และบทเรียนส่วนใหญ่ **ไม่ต้องใช้** frontend นี้เลย frontend เป็นโมดูลเสริมสำหรับบทเรียนที่ 9 อยู่ในโฟลเดอร์ [`frontend/`](../frontend/) เมื่อ build แล้วจะเปิดที่ `http://<site>/maintenance`
วิธีติดตั้ง, รัน dev server และ build ดูที่ [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md)

---

## 9. ตรวจว่าทุกอย่างพร้อม (checklist)

- [ ] เปิด http://factory-training.localhost (FM) หรือ http://factory-training.localhost:8000 (bench) แล้ว login ได้
- [ ] ค้นหา "Machine" ใน Desk (`/app/machine`) แล้วเห็นเครื่องจักรตัวอย่าง
- [ ] login เป็น `ft.tech1@example.com` แล้วเห็นเฉพาะ Work Order ของตัวเองใน `/app/maintenance-work-order`
- [ ] `bench --site ft-test.localhost run-tests --app factory_training` ได้ `OK`
- [ ] รัน reminder job แล้ว manager ได้ notification (ถ้าไม่ได้ → ดูหัวข้อ 10 แถว ModuleNotFoundError)

---

## 10. Troubleshooting (ปัญหาที่เจอจริงตอนสร้างโปรเจกต์นี้)

| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| รัน `fm` แล้วพังทันที: `ValueError: Field 'alg' in JSONObject 'Header' has no type annotation.` | ติดตั้ง Frappe Manager ด้วย Python 3.14 → pip ถอยไปลง fm 0.18.0 ซึ่งใช้ certbot/josepy รุ่นที่ไม่รองรับ 3.14 | `pipx uninstall frappe-manager` แล้วใช้ `./tools/setup.sh` + `source .venv/bin/activate` (หัวข้อ 3.1) |
| `install-app` ล้มด้วย `ModuleNotFoundError: No module named 'factory_training.factory_training'` | `bench new-app` สร้าง module ชื่อ "Factory Training" ไว้ แล้วเราเปลี่ยนเป็น "Maintenance Management" แต่ module map เก่ายังค้างใน Redis cache | `bench --site <site> clear-cache` แล้ว install ใหม่ |
| Notification ไม่มา, ใน RQ มี failed job: `ModuleNotFoundError: No module named 'factory_training'` | worker เริ่มทำงานก่อนติดตั้ง app (หรือก่อนแก้โค้ด) | รีสตาร์ต worker (หัวข้อ 3.7 หรือหยุด/เริ่ม `bench start`) failed job สั่ง requeue ได้จาก RQ หรือสั่งงานใหม่ |
| Error Log มี "Failed to send notification email" | ยังไม่ได้ตั้ง outgoing Email Account — notification ในระบบ (กระดิ่ง) ยังทำงานปกติ | ตั้ง Email Account ใน Desk ถ้าต้องการอีเมล บน FM มี Mailpit ไว้ดูอีเมลทดสอบที่ http://factory-training.localhost/mailpit (ต้องตั้ง SMTP ชี้ไปที่ Mailpit เอง) |
| แก้ไฟล์ `.json` ของ DocType/Report ด้วยมือแล้ว `bench migrate` แต่ไม่เปลี่ยน | `migrate` import ไฟล์ JSON ใหม่เฉพาะเมื่อค่า `modified` ในไฟล์ใหม่กว่าใน database | แก้ค่า `"modified"` ในไฟล์ให้เป็นเวลาปัจจุบัน หรือแก้ผ่าน Desk ใน developer mode (Frappe export ให้เอง) |
| แก้ Workflow ใน Desk แล้ว `bench migrate` ค่ากลับเป็นแบบเดิม | Workflow เป็น fixture ของ app — ถูก import ทับทุกครั้งที่ migrate | แก้ใน Desk แล้ว `bench --site <site> export-fixtures --app factory_training` เพื่อเขียนกลับลงไฟล์ แล้ว commit |
| `run-tests` ปฏิเสธ: tests not allowed | site ยังไม่เปิด `allow_tests` | `bench --site ft-test.localhost set-config allow_tests true` |
| `fm shell <bench> -c "... --help"` crash: `KeyError: 'services'` | FM อ่าน `--help` เป็น option ของตัวเอง | ส่งคำสั่งทาง stdin หรือใช้ `docker exec` (หัวข้อ 3.4) |
| `Cannot connect to the Docker daemon` | Docker Desktop ยังไม่เปิด | เปิด Docker Desktop รอจน `docker info` ทำงาน |
| `create_sample_data` error: "Training data can only be created on a development site" | site ไม่ได้เปิด `developer_mode` (ตั้งใจป้องกันไว้) | ใช้บน dev site เท่านั้น หรือ `set-config allow_training_data 1` บน site ฝึกที่ไม่ใช่ production |
| หน้า `/maintenance` เป็น 404 | ยังไม่ได้ build frontend (ไฟล์ build ไม่ถูก commit ลง git) | ทำตาม [FRONTEND_GUIDE.md](FRONTEND_GUIDE.md) |

---

ขั้นต่อไป: อ่าน [FRAPPE_FUNDAMENTALS.md](FRAPPE_FUNDAMENTALS.md) แล้วเริ่ม [บทเรียนที่ 1](exercises/lesson_01.md)
