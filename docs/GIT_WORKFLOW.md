# Git Workflow สำหรับทีม (Git & Team Development)

> เป้าหมาย: ทุกการเปลี่ยนแปลงไปถึง `main` ผ่าน **feature branch → Pull Request → Code Review → Merge**
> เพื่อให้ทุกบรรทัดมีคนอ่านอย่างน้อยหนึ่งคน และ `main` พร้อม deploy ได้ตลอดเวลา

## 1. ภาพรวม

```mermaid
gitGraph
    commit id: "main: baseline"
    branch feature/machine-warranty
    checkout feature/machine-warranty
    commit id: "feat: add warranty_expiry_date"
    commit id: "test: warranty validation"
    checkout main
    branch fix/maintenance-cost-calculation
    commit id: "fix: round amount per row"
    checkout main
    merge fix/maintenance-cost-calculation id: "PR #12 merged"
    checkout feature/machine-warranty
    merge main id: "update from main"
    checkout main
    merge feature/machine-warranty id: "PR #13 merged"
```

กฎพื้นฐาน:

1. **ไม่ commit ตรงเข้า `main`** — ตั้ง branch protection บน GitHub/GitLab ให้ต้องผ่าน PR + review 1 คน + CI ผ่าน
2. **หนึ่ง branch = หนึ่งเรื่อง** (หนึ่งแบบฝึกหัด, หนึ่ง feature, หนึ่ง bug) — PR เล็ก review ง่าย
3. **ก่อนเปิด PR ต้องผ่าน:** baseline tests, exercise test ของงานนั้น (ถ้ามี), `ruff check`, (frontend) `npm run typecheck`

## 2. ตั้งชื่อ branch

รูปแบบ: `<ประเภท>/<คำอธิบายสั้น-คั่นด้วยขีด>`

| ประเภท | ใช้เมื่อ | ตัวอย่าง |
|---|---|---|
| `feature/` | ความสามารถใหม่ | `feature/create-machine-doctype`, `feature/maintenance-request-api`, `feature/work-order-workflow` |
| `fix/` | แก้ bug | `fix/maintenance-cost-calculation` |
| `refactor/` | ปรับโครงสร้างโดยพฤติกรรมไม่เปลี่ยน | `refactor/extract-cost-service` |
| `test/` | เพิ่ม/แก้ test อย่างเดียว | `test/work-order-permissions` |
| `docs/` | เอกสาร | `docs/lesson-05-typos` |
| `exercise/` (ตัวเลือก) | งานแบบฝึกหัดในคอร์ส | `exercise/ex09-reassign-technician` |

ใช้ตัวพิมพ์เล็ก ภาษาอังกฤษ ไม่มีช่องว่าง — แต่ละแบบฝึกหัดใน `docs/exercises/practice/` บอกชื่อ branch ที่แนะนำไว้แล้ว

## 3. วงจรการทำงานของหนึ่งงาน

```bash
# 1) เริ่มจาก main ล่าสุดเสมอ
git switch main
git pull --ff-only

# 2) สร้าง branch
git switch -c feature/machine-warranty

# 3) ทำงาน + commit ทีละขั้นที่มีความหมาย
git status
git diff                                   # อ่านสิ่งที่จะ commit ทุกครั้ง
git add factory_training/maintenance_management/doctype/machine/
git commit -m "feat(machine): add warranty_expiry_date with validation"

# 4) ตรวจก่อน push
bench --site ft-test.localhost run-tests --app factory_training
ruff check factory_training && ruff format --check factory_training

# 5) push แล้วเปิด PR
git push -u origin feature/machine-warranty
gh pr create --fill        # หรือเปิดผ่านหน้าเว็บ — template จะถูกเติมให้อัตโนมัติ
```

### สิ่งที่ "ต้อง" และ "ห้าม" commit ในโปรเจกต์ Frappe

| ✅ commit | ❌ ห้าม commit |
|---|---|
| DocType JSON + controller `.py` + `.js` ที่ Frappe export ให้ใน developer mode | `sites/*/site_config.json` (มีรหัสผ่าน DB) |
| `fixtures/*.json` ที่ export ด้วย `bench export-fixtures` | `factory_training/public/frontend/`, `www/maintenance.html` (build output) |
| test ของงานนั้น | `node_modules/`, `__pycache__/`, `.env`, API key/secret |
| `frontend/package-lock.json` เมื่อเปลี่ยน dependency | ไฟล์ backup หรือ dump ฐานข้อมูล |

> **DocType ที่แก้ผ่าน Desk:** ใน developer mode Frappe เขียน JSON ลงโฟลเดอร์ของแอปทันทีที่กด Save
> อย่าลืม `git add` ไฟล์เหล่านั้น — ถ้าไม่ commit เพื่อนร่วมทีมจะไม่ได้ field ใหม่
> และถ้าแก้ JSON ด้วยมือ ต้องเปลี่ยน `"modified"` ด้วย ไม่งั้น `bench migrate` จะไม่ import (ดู [GETTING_STARTED.md](GETTING_STARTED.md))

## 4. Commit message

ใช้รูปแบบ [Conventional Commits](https://www.conventionalcommits.org/) แบบง่าย:

```
<type>(<scope>): <สรุปสั้นๆ ภาษาอังกฤษ รูปคำสั่ง ไม่เกิน ~70 ตัวอักษร>

<ทำไมต้องเปลี่ยน (ภาษาไทยได้) — ปัญหาเดิม, แนวทางที่เลือก, ผลกระทบ>
```

| type | ความหมาย |
|---|---|
| `feat` | ความสามารถใหม่ |
| `fix` | แก้ bug |
| `test` | เพิ่ม/แก้ test |
| `refactor` | ปรับโครงสร้าง ไม่เปลี่ยนพฤติกรรม |
| `docs` | เอกสาร |
| `chore` | งานอื่น (dependency, config) |

ตัวอย่างดี:

```
fix(permissions): check stored assignment in work order has_permission hook

The hook compared doc.assigned_technician of the in-memory document, which
Desk's savedocs builds from client JSON. A technician could send their own
name and edit another technician's work order. Read the value from the DB.
Adds a regression test.
```

ตัวอย่างไม่ดี: `update`, `fix bug`, `wip`, `แก้ตามที่คุยกัน` — อ่านแล้วไม่รู้ว่าเปลี่ยนอะไร/ทำไม

**commit ให้เล็กและสมบูรณ์ในตัวเอง:** แต่ละ commit ควร run ได้ (test ไม่พัง) ช่วยให้ `git bisect` และการ revert ง่าย

## 5. Pull Request

1. เปิด PR เข้า `main` — template ใน [`.github/pull_request_template.md`](../.github/pull_request_template.md) จะถาม:
   อะไร/ทำไม, วิธีทดสอบ (คำสั่ง + ผล), ผลกระทบด้าน permission/migration, checklist
2. ใส่ผลการรัน test จริง (copy บรรทัด `Ran N tests ... OK`) — **ห้ามเขียนว่า "ผ่าน" ถ้าไม่ได้รัน**
3. PR ควรมีขนาด < ~400 บรรทัดที่เปลี่ยน (ไม่นับ JSON ที่ generate) ถ้าใหญ่กว่านั้นให้แบ่ง
4. ขอ review จากผู้สอนหรือเพื่อน 1 คน
5. แก้ตาม comment ด้วย commit ใหม่ (อย่า force-push ระหว่าง review เพราะ reviewer จะหา diff ที่เปลี่ยนไม่เจอ)
6. merge เมื่อได้ approve + CI ผ่าน — ใช้ **Squash and merge** สำหรับงานแบบฝึกหัด (ประวัติ `main` สะอาด)

## 6. Code Review

- ผู้ส่ง PR: ตรวจตัวเองด้วย [CODE_REVIEW_CHECKLIST.md](CODE_REVIEW_CHECKLIST.md) **ก่อน** ขอ review
- ผู้ review: อ่านตามลำดับ correctness → security/permissions → transactions/data integrity → framework-first → tests → readability
  (รายละเอียดสำหรับผู้สอนอยู่ใน `instructor/CODE_REVIEW_GUIDE.md`)
- เขียน comment ที่บอก **ทำไม** และให้ทางเลือก เช่น
  > "ถ้าใช้ `frappe.db.set_value` ตรงนี้ `validate()` ของ Machine จะไม่ทำงาน วันที่ผิดจะถูกบันทึกได้ —
  > ลองเรียก `machine.record_completed_maintenance()` แทนไหม?"
- ใช้ prefix บอกความหนัก: `blocker:` (ต้องแก้), `suggestion:` (ควรแก้), `nit:` (เล็กน้อย), `question:` (สงสัย)

## 7. Merge conflict

conflict เกิดเมื่อสอง branch แก้บรรทัดเดียวกัน วิธีแก้:

```bash
git switch feature/machine-warranty
git fetch origin
git merge origin/main             # หรือ git rebase origin/main ถ้าทีมตกลงใช้ rebase
# Git แจ้งไฟล์ที่ conflict
git status
# เปิดไฟล์ แก้ส่วน <<<<<<< ======= >>>>>>> ให้ถูกต้อง แล้ว
git add <ไฟล์>
git commit                         # (merge) หรือ git rebase --continue
bench --site ft-test.localhost run-tests --app factory_training   # ต้องรันใหม่เสมอหลังแก้ conflict
```

### Conflict ที่เจอบ่อยใน Frappe และวิธีคิด

| ไฟล์ | สาเหตุ | วิธีแก้ |
|---|---|---|
| `doctype/*/*.json` | สองคนเพิ่ม field ใน DocType เดียวกัน | รวม `fields` ทั้งสองชุด, ตรวจ `field_order` ให้มีทุก field ครบไม่ซ้ำ, ใช้ `"modified"` ที่ใหม่กว่า แล้ว `bench migrate` + เปิดฟอร์มใน Desk ดูว่าเรียงถูก |
| controller `.py` | สองคนเพิ่ม method ใน `validate()` | เก็บทั้งสองการเรียก ตรวจลำดับที่ควรเป็น แล้วรัน test ของ DocType นั้น |
| `fixtures/workflow.json` | สองคนแก้ transitions | รวม transitions และตรวจ `ALLOWED_TRANSITIONS` ใน controller ให้ตรงกัน |
| `hooks.py` | เพิ่ม scheduler/doc_events คนละอัน | dict/list รวมกันได้ — ระวัง key ซ้ำ (key หลังจะทับ key แรกโดยไม่เตือน) |
| `package-lock.json` | dependency เปลี่ยนทั้งสองฝั่ง | อย่าแก้มือ: เลือก `package.json` ที่ถูก แล้ว `npm install` สร้าง lockfile ใหม่ |

> หลังแก้ conflict ใน DocType JSON ให้เปิด Desk → DocType นั้น → Save หนึ่งครั้งใน developer mode
> Frappe จะเขียน JSON ใหม่ในรูปแบบมาตรฐาน ช่วยตรวจว่า JSON ที่รวมมือไม่เสีย

## 8. Workflow ของคอร์สนี้ (ฝึกปฏิบัติ)

1. ผู้สอนสร้าง repository กลาง (fork ของ repo นี้) ให้ผู้เรียนแต่ละคนหรือแต่ละทีม
2. ผู้เรียนทำแต่ละแบบฝึกหัดใน branch ของตัวเอง → PR → ผู้สอน review ตาม rubric
3. Capstone (Lesson 12) และ Final Exam ([FINAL_EXAM.md](FINAL_EXAM.md)) ต้องส่งเป็น PR เช่นกัน —
   ประวัติ commit และคุณภาพ PR ถูกนับในหมวด "Code Quality and Git Workflow" (10 คะแนน)

### Checklist ทักษะ Git ที่ต้องทำได้ก่อนจบคอร์ส

- [ ] สร้าง branch ตามรูปแบบ, commit message ตาม Conventional Commits
- [ ] เปิด PR ด้วย template ครบถ้วนและผลการรัน test จริง
- [ ] ตอบ review comment และแก้ด้วย commit ใหม่
- [ ] แก้ merge conflict ใน DocType JSON ได้และ migrate ผ่าน
- [ ] review PR ของเพื่อนอย่างน้อย 2 ครั้ง โดยใช้ checklist
