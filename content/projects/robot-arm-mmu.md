---
title: 4-DOF Robot Arm
kind: project
visibility: public
org: MMU–DLSU Student Exchange, Multimedia University, Malaysia
date_start: 2026-06-28
date_end: 2026-07-10
my_part: |
  I assembled the host-provided acrylic arm kit ahead of the guided build.
  I wrote the Arduino control code: a manual mode where each joint follows a potentiometer, and an automatic mode that plays back a programmed sequence.
  I modeled a custom gripper in Autodesk Inventor and 3D printed it.
  After finishing my build, I taught and guided classmates and other students through theirs.
base: host-provided 3 mm laser-cut acrylic arm kit (Arduino Uno R3, potentiometer shield, hobby servos)
skills:
  - {skill: "Embedded programming", depth: core}
  - {skill: "Mechanical CAD", depth: core}
  - {skill: "FDM 3D printing", depth: core}
  - {skill: "Motor and servo drive", depth: core}
  - {skill: "Sensors and signal input", depth: supporting}
  - {skill: "Mechanical assembly", depth: supporting}
  - {skill: "Teaching and mentoring", depth: supporting}
requirements:
  - {id: R1, text: "4 servo axes: base, shoulder, elbow, gripper", evidence: [media/robot-arm-mmu/auto-mode.mp4], status: verified}
  - {id: R2, text: "Custom gripper designed in Inventor and 3D printed", evidence: [media/robot-arm-mmu/gripper-printed.jpg], status: verified}
  - {id: R2b, text: "Inventor model file or screenshot of the gripper", evidence: [], status: pending}
  - {id: R3, text: "Manual mode: each joint follows its potentiometer", evidence: [], status: pending}
  - {id: R4, text: "Auto mode: runs a programmed sequence", evidence: [media/robot-arm-mmu/auto-mode.mp4, media/robot-arm-mmu/classroom-demo.mp4], status: verified}
  - {id: R5, text: "SG90 servos upgraded to MG90S metal-gear servos", evidence: [media/robot-arm-mmu/mg90s-upgrade.jpg], status: verified}
evidence: [media/robot-arm-mmu/kit-assembly.jpg, media/robot-arm-mmu/certificate.jpg]
external_proof:
  - {proof: "MMU–DLSU Student Exchange certificate of participation", skills: []}
documented_later: "2026-12-08, from photos, clips and memory"
cover: media/robot-arm-mmu/gripper-printed.jpg
---
A four-axis desktop robot arm built during the two-week MMU–DLSU Student Exchange at Multimedia University, Malaysia. The frame came as a host-provided kit; the control code, the custom gripper and the teaching were mine.

**Build:** Arduino Uno R3 · potentiometer shield for manual control · SG90 servos, later MG90S metal-gear servos · 3 mm laser-cut acrylic kit frame · 3D-printed gripper.

<!-- pf:start -->
## My part

- I assembled the host-provided acrylic arm kit ahead of the guided build.
- I wrote the Arduino control code: a manual mode where each joint follows a potentiometer, and an automatic mode that plays back a programmed sequence.
- I modeled a custom gripper in Autodesk Inventor and 3D printed it.
- After finishing my build, I taught and guided classmates and other students through theirs.

*Built on: host-provided 3 mm laser-cut acrylic arm kit (Arduino Uno R3, potentiometer shield, hobby servos)*

## Requirements

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| R1 | 4 servo axes: base, shoulder, elbow, gripper | [auto-mode.mp4](../media/robot-arm-mmu/auto-mode.mp4) | ✓ verified |
| R2 | Custom gripper designed in Inventor and 3D printed | [gripper-printed.jpg](../media/robot-arm-mmu/gripper-printed.jpg) | ✓ verified |
| R2b | Inventor model file or screenshot of the gripper | — | … pending |
| R3 | Manual mode: each joint follows its potentiometer | — | … pending |
| R4 | Auto mode: runs a programmed sequence | [auto-mode.mp4](../media/robot-arm-mmu/auto-mode.mp4), [classroom-demo.mp4](../media/robot-arm-mmu/classroom-demo.mp4) | ✓ verified |
| R5 | SG90 servos upgraded to MG90S metal-gear servos | [mg90s-upgrade.jpg](../media/robot-arm-mmu/mg90s-upgrade.jpg) | ✓ verified |

## Evidence

- [kit-assembly.jpg](../media/robot-arm-mmu/kit-assembly.jpg)
- [certificate.jpg](../media/robot-arm-mmu/certificate.jpg)

## External proof

- MMU–DLSU Student Exchange certificate of participation

## Skills

- [[Embedded programming]] (core)
- [[Mechanical CAD]] (core)
- [[FDM 3D printing]] (core)
- [[Motor and servo drive]] (core)
- [[Sensors and signal input]] (supporting)
- [[Mechanical assembly]] (supporting)
- [[Teaching and mentoring]] (supporting)

## Gallery

![[media/robot-arm-mmu/auto-mode.mp4]]
![[media/robot-arm-mmu/certificate.jpg]]
![[media/robot-arm-mmu/classroom-demo.mp4]]
![[media/robot-arm-mmu/gripper-printed.jpg]]
![[media/robot-arm-mmu/kit-assembly-2.jpg]]
![[media/robot-arm-mmu/kit-assembly.jpg]]
![[media/robot-arm-mmu/mg90s-upgrade.jpg]]

*Documented later: 2026-12-08, from photos, clips and memory.*
<!-- pf:end -->
