# ทดสอบ ORB-SLAM3 กับ Logitech B525 บน RDK X5

อัปเดต 14 ธันวาคม 2026 ปิดกำลังขับรถขณะทดสอบ และหยุดโปรแกรมอื่นที่เปิดกล้อง USB เช่น YOLO หรือ ffplay ก่อนเริ่ม

## หลักฐานที่ตรวจแล้ว

| รอบบน RDK X5 | เฟรมมี pose / เฟรมประมวลผล | FPS | การจบโปรแกรม |
| --- | ---: | ---: | --- |
| คลิป TUM 640×480, headless, CPU | 1,214 / 1,261 (96.3%) | 9.03 | เห็นข้อความ demo complete และบันทึก TrackedFrames.txt กับ KeyFrameTrajectory.txt |
| คลิป TUM รันซ้ำ 11 ธ.ค., headless, CPU | 1,214 / 1,261 (96.3%) | 9.02 | เห็น demo complete และกลับสู่ prompt มีไฟล์ทั้งสองรายการ |
| คลิป TUM รันซ้ำพร้อม Viewer | 1,210 / 1,261 (96.0%) | 8.20 | Viewer เริ่มทำงาน คลิปจบและบันทึก trajectory ทั้งสองไฟล์ ยืนยัน Launcher exit: 0 ด้วย launcher รุ่นเดิม |
| คลิปที่บันทึกจาก B525 640×480, Viewer, ใช้ intrinsics ของ TUM3 | 41 / 300 (13.7%) | 12.85 | ประมวลผลจนครบ 300 เฟรม แล้วเกิด segmentation fault ตอนปิด |
| B525 สดพร้อม Viewer 30 วินาที ใช้ TUM3 ชั่วคราว | 0 / 225 (0.0%) | 7.49 | เปิดกล้องและปิด Viewer ตามเวลา ขึ้น exit 3 เพราะระบบยังไม่เริ่ม tracking |
| B525 สดพร้อม Viewer แบบต่อเนื่อง ใช้ TUM3 ชั่วคราว | 0 / 755 (0.0%) | 7.47 | จบด้วย SIGINT หลัง 101.07 วินาที, Viewer joined, launcher exit 0 |
| B525 สดพร้อม Viewer วันที่ 12 ธ.ค. ใช้ TUM3 ชั่วคราว | 328 / 644 (50.93%) | 6.84 | จบด้วย SIGINT หลังประมวลผล 94.19 วินาที, Viewer joined, launcher exit 0 มีไฟล์เส้นทางทั้งสองไฟล์ |
| B525 สดพร้อม Viewer หลังคาลิเบรต | รอวัด | รอวัด | รอทดสอบทั้งหมดเวลาและสั่งหยุด |

ผล TUM รอบแรกและคลิป B525 ตรวจจากภาพเทอร์มินัล Bitvise ในแชทเดิม คลิป TUM ที่อยู่บน Windows ถอดรหัสได้ครบ 1,261 เฟรมที่ 640×480, 30 FPS อัตรา 9.03 FPS คือ throughput ที่โปรแกรมวัดบน CPU ของ RDK ค่ามัธยฐาน TrackMonocular 102.4 ms และ p95 113.3 ms บันทึกเดิมอยู่ใน [แผน Stage 3](INTEGRATION_PLAN.md#orb-slam3-playback-and-live-camera)

ผลรันซ้ำวันที่ 11 ธ.ค. จากภาพ Bitvise ที่ผู้ใช้แนบแสดง TrackMonocular p50 102.03 ms และ p95 113.81 ms มี 1,215 บรรทัดใน TrackedFrames.txt (รวมหัวตาราง) และ 44 บรรทัดใน KeyFrameTrajectory.txt ภาพแสดงข้อความจบและ prompt ส่วนค่าตัวเลข exit status ยังไม่ปรากฏ ข้อความ demo complete ตรงกับ launcher รุ่นเดิม

ผล TUM พร้อม Viewer จากภาพ Bitvise รอบถัดมาอยู่ที่ 8.20337 FPS, TrackMonocular p50 112.50 ms และ p95 127.29 ms มี 1,211 บรรทัดใน TrackedFrames.txt (รวมหัวตาราง) และ 44 บรรทัดใน KeyFrameTrajectory.txt เห็น Starting the Viewer, demo complete และ prompt หลังจบ ภาพยืนยันเพิ่มเติมของรอบเดียวกันแสดง Launcher exit: 0 ส่วนการปิดหน้าต่างทั้งสองบนจอบอร์ดไม่ได้อยู่ในภาพเทอร์มินัล คำเตือน AT-SPI ไม่ขัดขวางการจบรอบนี้

รอบกล้องสดวันที่ 12 ธ.ค. ยืนยันว่า B525 เริ่ม tracking ได้ด้วยค่ากล้องชั่วคราว และบันทึก pose ได้ 328 จาก 644 เฟรม ระหว่างรันมีช่วงหลุดและเริ่มแผนที่ใหม่ ผลนี้ยืนยันการทำงานระดับต้นแบบ การวัดความแม่นยำหลังคาลิเบรต B525 ยังอยู่ระหว่างเตรียมทดสอบ [ตาราง Benchmark และ log](BENCHMARK.md#orb-slam3-on-the-cpu)

## 1. ยืนยันคลิปเดิมจาก Bitvise xterm

ใช้เซสชัน sunrise ที่เชื่อมกับบอร์ด IP อาจเปลี่ยนตามการแจก DHCP ถ้าต่อใหม่ ให้ดู IP บนจอ RDK X5 ด้วย hostname -I หรือใช้ Host ของเซสชันที่กำลังเชื่อมอยู่ คำสั่งต่อไปใช้ runner ที่อยู่บนบอร์ดเดิมและเขียน log แยก

~~~bash
runner="$HOME/guardianbot-orb-slam3/run_orb_slam3_rdk.sh"
test -r "$runner" && bash "$runner" 2>&1 | tee "$HOME/guardianbot-tum-rerun.log"
~~~

เทียบเฟรมทั้งหมดและ FPS กับแถว TUM ด้านบน จำนวน pose อาจเปลี่ยนได้เล็กน้อยเมื่อรันซ้ำ อัปเดตสถานะเป็นผ่านเมื่อจบด้วยข้อความ demo/run complete และไฟล์ trajectory ทั้งสองมีข้อมูล

## 2. ชุดอัปเดตสำหรับกล้องสดและตรวจจอบอร์ด

อัปโหลด GuardianBot-B525-update.zip ผ่าน Bitvise SFTP ลง Home ของ sunrise ชุดเล็กนี้มี launcher, C++ runner และสคริปต์คาลิเบรต ใช้คลิป TUM และซอร์สจากชุดเดิมที่อยู่ใน Home บนบอร์ด สำรองไฟล์เดิม แล้วแตกอัปเดตโดยใช้ Bitvise xterm

~~~bash
bundle="$HOME/guardianbot-orb-slam3"
test -r "$bundle/TUM3.yaml" && test -r "$bundle/tum-sitting-xyz.avi" &&
  backup=$(mktemp -d "$HOME/guardianbot-orb-backup.XXXXXX") &&
  cp -- "$bundle/run_orb_slam3_rdk.sh" "$bundle/guardianbot_mono_video.cc" "$backup/" &&
  python3 -m zipfile -e "$HOME/GuardianBot-B525-update.zip" "$bundle"
~~~

เปิดเดสก์ท็อปบนจอ HDMI ของ RDK X5 และใช้บัญชีเดียวกับผู้เปิดเดสก์ท็อป ตรวจจอและอุปกรณ์จาก xterm

~~~bash
ls -l /dev/v4l/by-id/
v4l2-ctl --list-devices
DISPLAY=:0 xdpyinfo >/dev/null && echo 'HDMI X display ready'
~~~

เลือก video-index0 หรืออุปกรณ์ที่ v4l2-ctl แสดง Video Capture และรองรับ MJPG 640×480 ใส่พาธที่ตรงกับกล้องจริง ตัวอย่างด้านล่างเริ่มที่ /dev/video0

~~~bash
camera=/dev/video0
v4l2-ctl -d "$camera" --list-formats-ext
v4l2-ctl -d "$camera" --list-ctrls
~~~

ถ้า xdpyinfo แจ้งเรื่องสิทธิ์จอ ให้เปิดเทอร์มินัลจากเดสก์ท็อปบนจอบอร์ดแล้วใช้ DISPLAY / XAUTHORITY ของเซสชันนั้น ถ้า v4l2-ctl ยังไม่มี ใช้แพ็กเกจ Ubuntu v4l-utils หรือ ls -l /dev/v4l/by-id/ เพื่อตรวจชื่ออุปกรณ์ หาก OpenCV Python ขาด ให้ใช้แพ็กเกจ python3-opencv ของ RDK OS เมื่อพร้อมติดตั้ง

แยกตรวจทาง Viewer/การปิดกับคลิป TUM ก่อนรอบ B525 คำสั่งแรกหลังอัปเดตอาจ build เป้าหมายเดิมอีกครั้ง และตอนเปิดโปรแกรมอาจใช้ประมาณ 36 วินาทีเพื่อโหลด vocabulary

~~~bash
runner="$bundle/run_orb_slam3_rdk.sh"
set -o pipefail
DISPLAY=:0 bash "$runner" --viewer 2>&1 | tee "$HOME/guardianbot-tum-viewer.log"
~~~

สังเกตหน้าต่าง ORB-SLAM3: Current Frame และ Map Viewer ปล่อยให้จบเองแล้วตรวจ log สำหรับ Viewer joined, SLAM shutdown returned และ Runner exit status: 0 การเห็นหน้าต่างหายยังไม่พอสำหรับยืนยัน exit status

## 3. คาลิเบรต B525 ที่ 640×480

ใช้แผ่นลายตาราง A4 แบบ 9 × 6 มุมด้านใน ติดบนแผ่นเรียบ พิมพ์ขนาดจริงและวัดด้านช่องจริง ถ้า B525 รองรับการล็อกโฟกัส ให้ล็อกด้วยค่าที่ทดสอบว่าภาพชัดในระยะใช้งานก่อนเก็บภาพ จากนั้นเก็บและใช้โฟกัสเดียวกันสำหรับการวัดผล [แบบตาราง OpenCV สำหรับพิมพ์](https://docs.opencv.org/4.x/da/d0d/tutorial_camera_calibration_pattern.html)

~~~bash
caldir=$(mktemp -d "$HOME/b525-cal.XXXXXX")
DISPLAY=:0 /usr/bin/python3 "$bundle/calibrate_b525.py" capture "$camera" "$caldir"
~~~

เมื่อเห็นตารางครบในภาพ ให้กด Space ในหน้าต่างภาพบนจอ RDK หรือพิมพ์ s แล้วกด Enter ใน Bitvise xterm ที่กำลังรันสคริปต์ สคริปต์ตรวจมุมเฉพาะตอนสั่งบันทึกและแสดง Saved หรือ Checkerboard not found เก็บ 20–25 มุมมองที่ต่างกัน ทั้งกลางภาพ ใกล้ขอบ เอียงหลายแกน และหลายระยะ โดยให้ตารางอยู่ในโฟกัส จบด้วย Q ในหน้าต่างภาพ หรือพิมพ์ q แล้วกด Enter ใน Bitvise ใส่ขนาดช่องที่วัดได้ในหน่วยมิลลิเมตรเมื่อคำสั่งถาม

~~~bash
read -rp 'Measured square size (mm): ' square_mm
/usr/bin/python3 "$bundle/calibrate_b525.py" calibrate \
    "$caldir" "$square_mm" "$bundle/TUM3.yaml" "$caldir/B525-640x480.yaml" \
    | tee "$caldir/calibration.log"
~~~

เก็บ YAML และ log คู่กัน ตรวจ RMS รวมและค่ารายภาพ หากมีภาพที่ผิดปกติ ให้เก็บมุมมองทดแทนแล้วประมวลผลใหม่ไปยัง YAML ชื่อใหม่ หากปิด autofocus ไม่ได้ให้บันทึกว่าเปิดอยู่ พร้อมระยะและสภาพแสงของรอบวัด

## 4. ทดสอบกล้องสดบนจอบอร์ดและวัดการปิด

จัดฉากที่มีขอบและรายละเอียด เช่น ชั้นหนังสือ ให้มีแสงพอ หลังเปิด Current Frame จึงเลื่อนกล้องช้า ๆ ไปด้านข้างและเดินหน้าเล็กน้อยเพื่อให้เกิด parallax จดเวลาเมื่อขึ้นสถานะ Tracking และเมื่อหลุด ทดสอบครั้งละ 30 วินาทีและเก็บอย่างน้อย 3 รอบเพื่อดูความแปรปรวน เริ่มด้วยรอบที่ปล่อยให้ครบเวลาโดยไม่กดปุ่ม Stop ใน Viewer

~~~bash
runlog=$(mktemp "$HOME/guardianbot-b525-live.XXXXXX.log")
DISPLAY=:0 bash "$runner" --live "$camera" "$caldir/B525-640x480.yaml" 30 \
    2>&1 | tee "$runlog"
status=${PIPESTATUS[0]}
printf 'Launcher exit=%s, log=%s\n' "$status" "$runlog"
~~~

ตรวจภาพสด จุด ORB และแถบสถานะด้านล่างของ Current Frame หากกล้องเปิดได้แต่จอมีปัญหา ใช้ --live-headless กับอาร์กิวเมนต์ชุดเดิมเพื่อแยกปัญหา Viewer ออกจากการจับภาพและ tracking เก็บภาพจอบอร์ดหรือคลิปสั้นพร้อม log เฉพาะเมื่อทดลองเห็นจริง

ใช้ --continuous แทนตัวเลขระยะเวลาเพื่อรันสดต่อเนื่อง หลังเห็น Continuous live ให้กด Ctrl+C หนึ่งครั้งใน Bitvise xterm ที่สั่งรันเพื่อให้โปรแกรมปิด Viewer และเขียนผลโดยใช้ทางออกปกติ ใช้ tee -i เพื่อให้ log รับบรรทัดสรุปหลัง Ctrl+C

~~~bash
runlog=$(mktemp "$HOME/guardianbot-b525-live.XXXXXX.log")
DISPLAY=:0 bash "$runner" --live "$camera" "$caldir/B525-640x480.yaml" --continuous \
    2>&1 | tee -i "$runlog"
status=${PIPESTATUS[0]}
printf 'Launcher exit=%s, log=%s\n' "$status" "$runlog"
~~~

รอบทดสอบหยุดด้วยสัญญาณแบบกำหนดเวลา ให้เริ่มใหม่แบบ 90 วินาที เมื่อเห็น Current Frame ทำงานและบรรทัด Runner PID ให้ใช้ Bitvise xterm อีกหน้าต่าง ใส่ PID จากรอบนั้น แล้วส่ง TERM ไปยัง runner ตัวเดียว

~~~bash
read -rp 'Runner PID from the current run: ' pid
if [ "$(cat "/proc/$pid/comm" 2>/dev/null)" = guardianbot_mon ]; then
  kill -TERM "$pid"
fi
~~~

เกณฑ์ปิดสำเร็จสำหรับรอบหมดเวลาและรอบ TERM คือทั้งสองหน้าต่างปิดเอง โปรแกรมกลับสู่ prompt ขึ้น Stop reason ที่ตรงกับวิธีหยุด, Viewer joined, SLAM shutdown returned และ Runner exit status: 0 สำหรับรอบที่มี pose ใช้ตรวจ trajectory สองไฟล์ด้วย ถ้าหลัง TERM ไม่จบ ให้เก็บ log กับ PID ไว้และระบุว่าการปิดค้าง หัวข้อสาเหตุการหยุดแยกจากผล tracking

| ค่าที่เก็บ | วิธีอ่าน |
| --- | --- |
| FPS ที่ประมวลผล | Processing throughput = เฟรมที่ส่งเข้า TrackMonocular / เวลาช่วงประมวลผล รวมการรอรับภาพและตัดช่วงโหลด Vocabulary/ปิดโปรแกรมออก ค่า reported input rate เป็นอัตราที่อุปกรณ์รายงาน |
| สัดส่วน pose | Frames with valid pose / Processed frames โดย pose ต้องอยู่ใน state OK และมีค่าตัวเลข finite นับเฟรมช่วงเริ่มและช่วงหลุดในตัวหาร |
| สถานะ tracking | Current Frame และ FrameStatus.csv ตัวเลขตาม ORB-SLAM3 ได้แก่ 1 = NOT_INITIALIZED, 2 = OK, 3 = RECENTLY_LOST, 4 = LOST |
| ความหน่วงและการปิด | TrackMonocular p50/p95, Shutdown and output time, exit code และการปิดหน้าต่างบนจอ เก็บ log และไฟล์จาก Results directory |
| คุณภาพเส้นทาง | สังเกตการกลับมาติดตามและการรีเซต โหมด monocular ให้สเกลสัมพัทธ์ ยังใช้วัดระยะเป็นเมตรหรือควบคุมการหยุดของรถไม่ได้ |

ขั้นต่ำของ smoke test คือเห็นภาพจริง เริ่ม tracking ได้ มี trajectory และจบทั้งสองแบบข้างต้น รายงานสัดส่วน pose/FPS ของแต่ละรอบพร้อมลักษณะฉาก การคาลิเบรตและการวัดเทียบระยะจริงเป็นงานก่อนประเมินความแม่นยำหรือใช้กับระบบนำทาง [ORB-SLAM3](https://github.com/UZ-SLAMLab/ORB_SLAM3)
