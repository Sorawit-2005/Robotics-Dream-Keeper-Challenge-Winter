# GuardianBot Roadmap — RDK Winter 2026

Dates below are project targets. See the [organizer timeline](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/blob/main/TIMELINE.md) for challenge milestones.

| Date | Planned work | Completion evidence |
|---|---|---|
| Nov 19–22 | Review the proposal, architecture, BOM and scope for the original hardware design. | Linked documents and list of compatibility decisions or open items. |
| Nov 23–26 | Publish the initial design documents and submit Stage 2. | Public roadmap, proposal, architecture, engineering plan, Discord permalink and updated Showcase PR. |
| Nov 27–Dec 2 | Validate the official BPU path on RDK X5 and bench-test camera, range and drive interfaces in isolation. | Model/runtime record, BPU-path proof, range logs and unloaded motion/stop evidence. |
| Dec 3–7 | Update the design for the Cytron Robo Base Mini 4WD and Yahboom STM32 board. Check mounting, direct USB serial, motor/driver compatibility and forward range sensing. Integrate perception and event logging in parallel. | Updated BOM, recorded motor-drive decision, USB link and bench stop results when hardware is available. |
| Dec 8–11 | Run repeatable bench and floor tests. Measure accuracy, FPS, event latency and final stopping clearance. | Benchmark table and results with known limitations. |
| Dec 12–15 | Rehearse, record demo and publish final package. | Public video, source and license, quick start and technical docs, benchmarks, final community permalink and Showcase PR. |

Baseline demo: onboard BPU detection with CPU tracking, local event logging and supervised Mecanum motion with front stop protection. The [Stage 3 integration plan](docs/stage3/INTEGRATION_PLAN.md) records the December 5 hardware revision and verification steps for the direct Yahboom link and the Robo Base Mini 4WD. Waypoint patrol and the dashboard enter the demo only if the baseline is stable and each addition is validated.

Stage 1 follow-up when the board is available is tracked in the [Ignite report](stages/state%201/STAGE1_IGNITE.md).
