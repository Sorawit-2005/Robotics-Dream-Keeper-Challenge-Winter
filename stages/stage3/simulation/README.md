# GuardianBot แบบจำลอง

เว็บนี้จำลองการสำรวจพื้นที่ การยืนยันแผนที่ การเปิด YOLO11n Weapon Detection และการแจ้งเตือนพร้อมบันทึกคลิป ใช้ภาพห้องครัวที่สร้างขึ้นสำหรับเดโม ค่าตรวจจับและข้อมูลแผนที่มาจากฉากจำลอง ส่วนไฟล์แผนที่และคลิป MP4 ถูกสร้างและบันทึกจริงโดยโปรแกรม

## เปิดโปรแกรม

ใช้ Python พร้อม Pillow และ FFmpeg ที่รองรับ `libx264` ติดตั้ง Pillow ใน Python environment ที่ใช้รันโปรแกรม

```console
python -m pip install Pillow
python stages/stage3/simulation/server.py --host 0.0.0.0 --port 8765
```

เมื่อ FFmpeg อยู่นอก PATH ให้เพิ่ม `--ffmpeg "path/to/ffmpeg.exe"` หรือระบุ `GUARDIANBOT_FFMPEG` โปรแกรมบันทึกไฟล์ใน `guardianbot-simulation` ภายใต้โฟลเดอร์ผู้ใช้ เปลี่ยนได้ด้วย `--data`

เปิด `http://127.0.0.1:8765/` จากคอมเครื่องที่รันโปรแกรมเพื่อสั่งงาน สำหรับมือถือหรือคอมอีกเครื่องในเครือข่ายเดียวกัน เปิด `http://<IP-ของคอมที่รัน>:8765/` เพื่อดูสถานะและคลิป การกดเริ่มและยืนยันใช้หน้า localhost ของเครื่องที่รัน

1. กด **เริ่มสร้างแผนที่** แล้วรอจนแสดง **รอคุณยืนยันแผนที่**
2. ตรวจเส้นทางที่แสดง แล้วกด **ยืนยันแผนที่และเปิด YOLO**
3. ระบบจำลองเหตุการณ์แรกโดยอัตโนมัติหลังเริ่มเฝ้าระวังประมาณ 7 วินาที และเก็บคลิปก่อนเหตุสูงสุด 2 วินาทีกับหลังเหตุ 4 วินาที เมื่อคลิปแรกเสร็จ สามารถกด **จำลองเหตุอีกครั้ง**
4. กด **เปิดคลิป** ในรายการเหตุการณ์เพื่อเล่นหรือดาวน์โหลดไฟล์ เสียงแจ้งเตือนทำงานหลังมีการกดในหน้าเว็บตามพฤติกรรมของเบราว์เซอร์

โฟลเดอร์ `maps/` เก็บผังและเวลาที่ผู้ใช้ยืนยัน โฟลเดอร์ `events/` เก็บข้อมูลเหตุการณ์ JSON และคลิป MP4 การสร้างแผนที่รอบใหม่เก็บไฟล์รอบก่อนหน้าไว้ กด `Ctrl+C` ในเทอร์มินัลที่เปิดเซิร์ฟเวอร์เพื่อหยุด

## ภาพกล้องสำหรับเดโม

ไฟล์ `web/camera.png` สร้างด้วยเครื่องมือสร้างภาพในงานนี้จากคำอธิบายต่อไปนี้

> Wide 16:9 photorealistic synthetic fixed security camera view of a clean compact apartment kitchen, from a slightly raised straight-on camera at the opposite side of a kitchen island. Quiet late afternoon daylight, slate blue painted cabinetry and warm oak laminate, pale walls, dark room edges, realistic natural textures. A small ordinary silver kitchen knife with a dark handle lies flat horizontally on an oak cutting board near x=63%, y=61% of frame, in full view. Empty room, no people, no blood, no threat, no labels, no HUD, no lettering or watermark. The image will be a clearly labeled simulated webcam feed for a robotics dashboard. Keep the scene camera-like and practical, no fisheye.
