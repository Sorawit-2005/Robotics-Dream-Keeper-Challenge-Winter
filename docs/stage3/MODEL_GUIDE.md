# GuardianBot — วิธีรันโมเดลสำหรับ Stage 3

อัปเดต 11 ธันวาคม 2026 สำหรับ RDK X5, RDK OS 3.2.3 และ Logitech B525 ความละเอียด 640×480

## ลำดับทดสอบ

1. เปิด YOLO11n Face Covering Detection และ YOLO11n Weapon Detection ทีละโหมดผ่านกล้อง B525 บันทึก FPS ชื่อคลาส วิดีโอ และข้อความ ROS 2 สำหรับแต่ละรอบ
2. ทดสอบ ORB-SLAM3 แยกด้วยคลิปและกล้อง B525 วัดสัดส่วนเฟรมที่ได้ pose และตรวจการปิด Viewer หากจะทดสอบพร้อม YOLO11n ให้ใช้ตัวรับภาพเดียว แล้วแยกเฟรมพร้อม timestamp ไปแต่ละงาน

## ORB-SLAM3

ORB-SLAM3 ใช้จุดเด่น ORB เพื่อหาตำแหน่งกล้องและสร้างแผนที่ การใช้กับ B525 ต้องคาลิเบรตค่ากล้องที่ความละเอียดเดียวกับคลิป ส่วน ORB Vocabulary มาพร้อมโครงการ ใช้ชุดเดิมทดสอบได้ [ORB-SLAM3](https://github.com/UZ-SLAMLab/ORB_SLAM3) · [OpenCV camera calibration](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html)

ชุดทดสอบใน Bitvise ต้องมี `run_orb_slam3_rdk.sh` และ `guardianbot_mono_video.cc` ฉบับแก้การปิด Viewer อยู่ในโฟลเดอร์เดิม การรันครั้งแรกหลังเปลี่ยนไฟล์จะ build เป้าหมายเดิมโดยใช้ไฟล์ build ที่มีอยู่

```bash
runner="$HOME/guardianbot-orb-slam3/run_orb_slam3_rdk.sh"
bash "$runner"                           # คลิป TUM ตัวอย่างแบบไม่เปิดหน้าต่าง
DISPLAY=:0 bash "$runner" --viewer        # คลิป TUM ตัวอย่างพร้อม Viewer
bash "$runner" --record                   # เก็บคลิป B525 20 วินาทีพร้อมภาพสด
```

สำหรับคลิป B525 ให้แทนสองพาธด้านล่างด้วยไฟล์จริงที่อัดและ YAML ที่คาลิเบรตแล้ว

```bash
DISPLAY=:0 bash "$runner" --viewer "$clip" "$calibration"
```

`--viewer "$clip"` ใช้ค่ากล้อง TUM3 ชั่วคราวสำหรับดูหน้าต่างและทดสอบการปิดโปรแกรม เก็บ `Processed frames`, `Frames with valid pose`, median/p95, สถานะ exit และไฟล์ trajectory จาก Results directory แยกการทดลองด้วย TUM3 ออกจากผลคาลิเบรตของ B525

## YOLO11n ที่เทรนสำหรับ GuardianBot

| ชื่อโมเดล | รหัสโหมดและไฟล์น้ำหนัก | คลาส |
| --- | --- | --- |
| YOLO11n Face Covering Detection | `2026` · `runs/yolo11n-2026/weights/best.pt` | ศีรษะและใบหน้า 10 คลาส เช่น หน้ากาก แว่น หมวก และการก้มหน้า |
| YOLO11n Weapon Detection | `v3-7` · `runs/yolo11n-v3-7/weights/best.pt` | `Handgun`, `Knife`, `Rifle` |

ทั้งสองชุดเทรน 50 epoch ที่อินพุต 640×640 และตรวจการเรียกใช้บนภาพตัวอย่างจากชุด test แล้ว การรันแต่ละโหมดใช้ไฟล์และรายการคลาสของชุดนั้น Face Covering Detection ใช้ป้ายกำกับจากชุดเทรน ส่วน Weapon Detection แสดงการจำแนกวัตถุในภาพให้ผู้ควบคุมตรวจสอบ

วัดจากไฟล์ `best.pt` บนชุด test ของแต่ละโมเดลก่อนแปลง BPU YOLO11n Face Covering Detection ได้ mAP50 92.2% จาก 325 ภาพ และYOLO11n Weapon Detection ได้ mAP50 73.3% จาก 865 ภาพ

ไฟล์ BPU ทั้งสองชุดแปลงด้วย `hb_mapper` 1.24.3 บน Ubuntu x86-64 จาก ONNX แบบหกเอาต์พุต ใช้ภาพจากชุด train ของแต่ละโมเดล 40 ภาพสำหรับ quantization และตรวจ metadata ของไฟล์ `.bin` แล้วว่ารับ NV12 ที่ 640×640 สำหรับ Bayes-e ผล FPS และการโหลดบน RDK X5 ต้องตรวจจาก B525 หลังติดตั้ง [คู่มือโหมดทดสอบ](../../stages/stage3/perception/README.md) · [คู่มือแปลงโมเดล D-Robotics](https://github.com/D-Robotics/rdk_model_zoo/blob/rdk_x5/samples/vision/ultralytics_yolo/conversion/README.md)

## บันทึกการเตรียมชุดข้อมูล YOLO11n Weapon Detection

ทดลองบนโน้ตบุ๊กจากข้อมูลที่ตรวจสิทธิ์แล้วและให้คนตรวจภาพแจ้งเตือน ใช้ป้ายชื่อวัตถุในภาพ เช่น `handgun`, `knife` และ `rifle` ตามขอบเขตข้อมูล แยกคำว่า “ภัยคุกคาม” เป็นการประเมินบริบทโดยคน เช่น มีดในครัวเป็นวัตถุที่ระบบเห็นได้ แต่การตัดสินสถานการณ์ต้องอาศัยบริบท การทดลองนี้ส่งผลเป็นกรอบภาพและแจ้งเตือนให้คนตรวจ โดยวงจรขับและการหยุดใช้ระบบควบคุมแยกตามแผนความปลอดภัย

- หน้าชุดข้อมูล mergepr ในภาพแสดง `Knife` กับ `knife` และ `pistol` กับ `Handgun` ให้ตรวจภาพจริงก่อนรวมคลาส ตรวจความครบของกรอบ ภาพซ้ำ และที่มาของภาพ ตรวจเงื่อนไข CC BY 4.0 และระบุที่มาก่อนเผยแพร่
- แบ่ง train/val/test ตามคลิป ฉาก และแหล่งภาพ เพื่อไม่ให้เฟรมใกล้กันหลุดข้ามชุด ใส่ภาพพื้นหลังและของใช้ปกติที่หน้าตาคล้ายกันจากพื้นที่ที่ได้รับอนุญาต
- Fine-tune จาก `yolo11n.pt` ด้วย `data.yaml` ของชุดที่ตรวจแล้ว ลองสั้น ๆ ก่อนเพื่อดูว่าโหลดภาพและป้ายกำกับถูกต้อง เก็บ precision, recall และจำนวนแจ้งเตือนผิดในคลิปที่กันไว้
- เมื่อผลออฟไลน์ผ่านเกณฑ์ ให้ export จาก `best.pt` ไป ONNX แล้วใช้ขั้นตอน quantize/compile ของ D-Robotics สำหรับ runtime และชิปจริง ทดสอบผลก่อนและหลังแปลงแยกกัน ตรวจไลเซนส์ของโมเดล ซอฟต์แวร์ และชุดข้อมูลก่อนเผยแพร่ [Roboflow workspace](https://universe.roboflow.com/new-workspace-bjaa4) · [Ultralytics YOLO11](https://docs.ultralytics.com/models/yolo11) · [D-Robotics conversion guide](https://github.com/D-Robotics/rdk_model_zoo/blob/rdk_x5/samples/vision/ultralytics_yolo/conversion/README.md)

```bash
yolo detect train model=yolo11n.pt data=data.yaml imgsz=640 epochs=10 project=runs/alerts name=pilot
yolo detect val model=runs/alerts/pilot/weights/best.pt data=data.yaml split=test imgsz=640
```

จำนวน epoch ข้างต้นเป็นรอบทดลองสั้นสำหรับตรวจข้อมูลและกระบวนการเทรน ให้ตรวจว่ารายการ `test` ใน `data.yaml` ชี้ไปยังชุดทดสอบ เก็บชุด test แยกจากการปรับโมเดล และบันทึกทางเดินข้อมูลกับอัตราแจ้งผิดก่อนพิจารณาใช้จริง

## Dataset attribution and model distribution

- YOLO11n Face Covering Detection uses SISTEMA's [2026 Object Detection Dataset](https://universe.roboflow.com/sistema-p1bnl/2026-e8z7a), version 1, marked [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) by the dataset publisher. GuardianBot trained a detector and exported it for RDK inference. The dataset images are outside this release.
- The YOLO11n Weapon Detection training record references a merged dataset. Its exact source versions and inherited attribution are still under review.
- Trained weights, converted model binaries and datasets are outside the public stationary source release. Follow the [recorded baseline Quick Start](QUICK_START.md#setup-on-the-rdk-x5) for the external YOLOv8n Model Zoo download.
