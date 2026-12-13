# License scope and third-party notices

The original GuardianBot software that its project owner has authority to license is offered under GNU Affero General Public License version 3.0 only (AGPL-3.0-only). See [LICENSE](LICENSE).

Project media, benchmark footage, datasets, organizer materials and third-party assets retain their applicable terms. The repository license grant covers original GuardianBot software.

| Component | Origin and notice |
| --- | --- |
| BPU detection decoder | The D-Robotics Python decoder in `stages/stage3/perception/bpu/Ultralytics_YOLO_Detect_YUV420SP.py` retains its copyright header and [Apache-2.0 license](stages/stage3/perception/bpu/LICENSE-D-Robotics.txt). In the standalone RDK runtime bundle, find these files in `bpu/`. |
| YOLO model assets | Ultralytics describes its [YOLO model licensing](https://docs.ultralytics.com/models/#which-license-applies-to-ultralytics-yolo-models) separately. The runtime ZIP contains derived YOLO11n exports for local testing. Check corresponding-source and dataset attribution requirements before making that model ZIP public. |
| ORB-SLAM3 and its examples | See the [upstream ORB-SLAM3 project](https://github.com/UZ-SLAMLab/ORB_SLAM3) for its source, copyright and license. The Stage 3 source snapshot contains the GuardianBot runner and scripts. |
