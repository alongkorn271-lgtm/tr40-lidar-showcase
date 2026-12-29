# NARIT Atmos LiDAR (TR40) — main_v2 บนเว็บ (Streamlit)

เปิดมาที่วิดีโอแนะนำเต็มจอ (นักวิทย์การ์ตูนเล่า ใน media/ แตะ ▶ เล่นพร้อมเสียง หรือกดข้าม) → หน้าเล่นเกม (game/lidar_game.html)
→ ปุ่มไปดูข้อมูลจริง
หน้า Display ของ main_v2 วาดสดจากตัวเลขของ TR40 + ภาพ Particle type ของวันที่ 2026-12-23 ถึง 2026-12-27
(5 วัน) · LiDAR TR40 532 nm · NARIT เชียงใหม่ · ข้อมูลใน pictures/ เตรียมด้วย `render_pictures`
สร้างจาก repo หลักด้วย `web_showcase/pack_streamlit.py` — อย่าแก้ไฟล์ในนี้ด้วยมือ ให้ pack ใหม่

## Deploy บน Streamlit Community Cloud
1. สร้าง repo ใหม่บน GitHub (ว่าง ๆ ไม่ต้องติ๊ก README)
2. ในโฟลเดอร์นี้:
   ```
   git init -b main
   git add .
   git commit -m "TR40 week showcase"
   git remote add origin https://github.com/<บัญชี>/<repo>.git
   git push -u origin main
   ```
3. share.streamlit.io → Create app → เลือก repo, branch `main`, Main file `streamlit_app.py` → Deploy
   (ตั้งชื่อ URL ได้ เช่น `tr40-lidar.streamlit.app`)
4. ทำ QR จาก URL นั้น

## อัปเดตข้อมูลสัปดาห์ใหม่
ใน repo หลัก: `build_site` → `render_pictures` (ช่วงวันใหม่ทั้งคู่)
→ `python -m web_showcase.pack_streamlit --out "<โฟลเดอร์ repo นี้>"`
→ `git add . && git commit && git push` แล้ว Streamlit Cloud จะ deploy ใหม่เอง

## หมายเหตุ
- แอปฟรีจะหลับเมื่อไม่มีคนเข้านาน เปิดเองสักครั้งก่อนงานเริ่มให้ตื่นก่อนคนสแกน
- ข้อมูลเปิดให้ดาวน์โหลดสาธารณะ — สัญญาอนุญาต: CC BY 4.0

## รันในเครื่อง
```
pip install -r requirements.txt
streamlit run streamlit_app.py
```
