# EX05 — เฉลย: Checklist (Child Table) ใน Work Order (สำหรับผู้สอนเท่านั้น)

ไฟล์เฉลย: child DocType ใหม่ `maintenance_checklist_item/` + `maintenance_work_order.json` + `maintenance_work_order.py`
และ `solution.patch` — สร้างใหม่ได้ด้วย `python3 instructor/solutions/build_ex01_ex11.py ex05`

## แนวทางที่ถูกต้อง

1. New DocType `Maintenance Checklist Item` → ติ๊ก **Is Child Table**, fields: `item` (Data, reqd),
   `is_mandatory` (Check, default 1), `is_done` (Check, default 0), `remarks` (Small Text) — ไม่มี permission rows (child ใช้ของ parent)
2. Maintenance Work Order: เพิ่ม Section "Checklist" + field `checklist` (Table, options `Maintenance Checklist Item`)
   ไว้ก่อน "Spare Parts Used" — **permlevel 0** เพื่อให้ช่างติ๊กได้
3. ต่อยอด `validate_completion_requirements()` (ถูกเรียกจาก `before_submit()`):

```python
		# EX05: every mandatory checklist item must be done. Collected into the same list, so
		# the technician sees ALL missing information in one message.
		open_items = [row.item for row in self.get("checklist") if row.is_mandatory and not row.is_done]
		if open_items:
			missing.append(_("Checklist: {0}").format(", ".join(open_items)))
```

## ทำไมจึงถูกต้อง (WHY)

- **Child table** เหมาะกับ "รายการที่เป็นส่วนหนึ่งของเอกสารเดียว" (เหมือน Parts) — ถูกบันทึก/ล็อก/ยกเลิกพร้อม parent,
  permission ตาม parent, ไม่ต้องมี workflow ของตัวเอง
- กฎ "ต้องทำครบ" เป็นกฎของ **การปิดงาน** → `before_submit()` คือจังหวะที่ถูกต้องใน lifecycle
  (ใส่ใน `validate()` จะทำให้ช่าง **บันทึกความคืบหน้าระหว่างทางไม่ได้**)
- รวมไว้ใน list `missing` เดิม → ข้อความเดียว, exception เดียว (`IncompleteWorkOrderError`) ที่ API/frontend รู้จักอยู่แล้ว
- เพราะอยู่ใน controller ปุ่ม **Complete** ใน Desk และ API `complete_maintenance` ได้กฎเดียวกัน
- `complete_maintenance` ห่อด้วย `@atomic` อยู่แล้ว → ถ้าปิดงานไม่ผ่าน ข้อมูลที่ส่งมาพร้อมกัน (findings/parts) ถูก rollback

## ตัวอย่างการทำที่ผิด และเหตุผล

**ผิด 1 — ตรวจใน `validate()`**
```python
	def validate(self):
		...
		if any(r.is_mandatory and not r.is_done for r in self.checklist):
			frappe.throw("Checklist not complete")
```
ช่างบันทึกงานที่ทำไปครึ่งหนึ่งไม่ได้ และ Manager เพิ่มรายการใหม่ใน WO ที่ยัง Open ก็ไม่ได้ (เพราะรายการใหม่ยังไม่ done)

**ผิด 2 — ใช้ Link ไปยัง DocType ปกติ (ไม่ใช่ child)** เช่นสร้าง "Checklist" เป็นเอกสารแยกแล้ว link กลับ —
ต้องจัดการ permission, การลบ, การ cancel แยกกันเอง ซับซ้อนโดยไม่จำเป็น

**ผิด 3 — throw คนละ exception / ข้อความแยก** (`frappe.throw("...")` ธรรมดา) — client ที่จับ `IncompleteWorkOrderError` อยู่แล้วจะไม่รู้จัก
และผู้ใช้ต้องแก้ทีละอย่าง

**ผิด 4 — ตั้ง permlevel 1 ให้ตาราง** — ช่างติ๊กไม่ได้ (Frappe reset ค่าเงียบ ๆ) แล้วจะปิดงานไม่ได้เลย

## จุดที่ควรตรวจใน Code Review

- type hints ใน auto-generated block ของ Work Order มี `checklist: DF.Table[MaintenanceChecklistItem]` (Frappe สร้างให้เมื่อ save DocType)
- ข้อสังเกตต่อยอด (ไม่บังคับ): ช่างลบรายการบังคับออกจากตารางได้ เพราะตารางเป็น permlevel 0 —
  ถ้าต้องการป้องกัน ต้องเพิ่มกฎใน `validate()` เทียบกับ `get_doc_before_save()` (เป็นหัวข้อดีสำหรับถามในการรีวิว)

## แนวทางให้คะแนน (10 คะแนน)

| หัวข้อ | คะแนน |
|---|---|
| Child DocType + Table field ถูกต้อง | 3 |
| กฎอยู่ใน lifecycle ที่ถูก (submit) และใช้ exception เดิม | 4 |
| backward compatible + optional items | 1 |
| exercise test + baseline ผ่าน | 2 |

## วิธีตรวจเฉลยด้วยชุดทดสอบ

```bash
git switch -c try/ex05-solution && git apply instructor/solutions/ex05/solution.patch
bench --site ft-test.localhost migrate
bench --site ft-test.localhost set-config enable_exercise_tests 1
bench --site ft-test.localhost run-tests --module factory_training.exercises.tests.test_ex05_work_order_checklist
bench --site ft-test.localhost run-tests --app factory_training
bench --site ft-test.localhost set-config enable_exercise_tests 0
git switch - && git branch -D try/ex05-solution && bench --site ft-test.localhost migrate
```
