# UR5e control and kinematics

The [kinematics package](../../../src/ur5e_motion_utils/ur5e_kinematics_control/README.md)
provides five independent exercises. Run one command at a time in a sourced workspace.
Names are case-sensitive.

| Executable | Input | Result |
|---|---|---|
| `ur5e_model_joints` | Six joint angles | Model configuration and TF pose |
| `ur5e_model_pose` | TCP pose | One IK solution without motion |
| `ur5e_moveJ_joints` | Joint target or timed YAML | Joint trajectory |
| `ur5e_moveJ_pose` | TCP pose | IK and direct joint motion |
| `ur5e_moveL_pose` | TCP pose | Cartesian path and execution if complete |

## Forward kinematics in isolation

Launch the visualization model in one terminal. Close the joint slider GUI.
Keep the driver stopped so there is only one joint state publisher.

```bash
ros2 launch ur_description view_ur.launch.py ur_type:=ur5e
```

In a second terminal, set the configuration from Exercise 3.

```bash
ros2 launch ur5e_kinematics_control ur5e_model_joints.launch.py \
  target_deg:="[0.0, -60.0, -135.0, -30.0, 90.0, 0.0]" base_frame:=base
```

Compare the pose of `tool0` relative to `base` with the DH calculation.
Check units and frames before comparing. Stop the visualization model afterwards.

## Joint motion with fake hardware

Start the [fake driver](../../4a_ROS2_Session.md#3-simulation-with-fake-hardware).
Check the active controller with `ros2 control list_controllers`. The two examples
use the scaled controller by default. For the unscaled controller add
`controller_topic:=/joint_trajectory_controller/joint_trajectory`.

```bash
ros2 launch ur5e_kinematics_control ur5e_moveJ_joints.launch.py \
  target_deg:="[-90.0, -90.0, -90.0, -180.0, -90.0, 90.0]" time_sec:=5.0
```

For multiple targets, times are cumulative from the start. This YAML contains
joint angles and times. The gesture runner uses a separate pose-based format.

```bash
ros2 launch ur5e_kinematics_control ur5e_moveJ_joints.launch.py \
  trajectory_file:=trajectory_handshake.yaml
```

## Inverse kinematics and pose motion

With the fake driver running, start MoveIt 2 and RViz as in 4a. The following
example explicitly uses `base_link`, so no table transform is required.

```bash
ros2 launch ur5e_kinematics_control ur5e_model_pose.launch.py \
  target_xyz:="[400.0, 0.0, 400.0]" target_rpy:="[180.0, 0.0, 0.0]" target_frame:=base_link
```

Use the same arguments with `ur5e_moveJ_pose.launch.py` or
`ur5e_moveL_pose.launch.py` to test motion in simulation. MoveJ does not
check the interpolated path for collisions. For planning with obstacles,
continue to [gesture planning](UR5e_MoveIt_Sequence.md).
