# UR5e gesture planning in MoveIt 2

This exercise runs locally on fake hardware. Stop the classroom client, server
and HRI manager. Start only the fake driver and MoveIt 2 from
[Session 4a](../../4a_ROS2_Session.md#3-simulation-with-fake-hardware).

## Read the handshake

Open [handshake_moveit.yaml](../../../src/ur5e_gesture_control/motions/handshake_moveit.yaml).
Each step names its target pose and selects a strategy.

| Step | Strategy | What to observe |
|---|---|---|
| home_start | moveJ | IK solution followed by direct joint interpolation |
| approach_handshake | planned | Joint-space plan to the IK solution |
| handshake and retreat_handshake | moveL | Cartesian approach and withdrawal |
| home_end | planned | Return path through the planning scene |

## Preview the sequence

Start the table in a separate terminal and leave it running.

```bash
ros2 run ur5e_gesture_control scene_table
```

The table supplies both collision geometry and the table transform. Disable
the second transform publisher when launching the gesture.

```bash
ros2 launch ur5e_gesture_control ur5e_gesture.launch.py \
  sequence_file:=handshake_moveit.yaml execute:=false publish_table_tf:=false
```

The preview chains the predicted end states. For moveJ only the IK endpoint
is available. A preview cannot establish that the direct path is clear.

## Inspect one step

```bash
ros2 launch ur5e_gesture_control ur5e_gesture_planned.launch.py \
  step_name:=approach_handshake execute:=false publish_table_tf:=false
```

An isolated step starts from the current robot state. It may produce a different
path from the same step inside a sequence. Compare both in RViz.

## Execute on fake hardware

Confirm that only the fake driver is active. Repeat the full sequence with
`execute:=true`. MoveIt computes a fresh trajectory. Compare the planned
approach with the Cartesian handshake segment. For the cylinder experiment
and scene cleanup, follow the [gesture package guide](../../../src/ur5e_gesture_control/README.md).
Keep MoveIt running while removing the scene objects.
