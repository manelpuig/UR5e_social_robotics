# UR5e gesture control

The classroom server (4a) and the local HRI manager (4b) both run gestures
from [motions](motions/). Send `handshake` on `/social_behavior` to select
[handshake.yaml](motions/handshake.yaml) in either session. Run one route at a time.

| Gesture file | Purpose |
| --- | --- |
| [init.yaml](motions/init.yaml) | Reach the opening TCP pose using IK and moveJ |
| [handshake.yaml](motions/handshake.yaml) | Handshake |
| [give5.yaml](motions/give5.yaml) | High five |
| [hello.yaml](motions/hello.yaml) | Greeting |
| [my_gesture.yaml](motions/my_gesture.yaml) | Student template, initially a copy of the handshake |

For 4a, the server resolves the file stem in its configured gestures directory.
For 4b, the manager maps registered commands to installed files. Rebuild and
source the workspace after changing installed gestures. The `my_gesture`
command uses the launch argument `gesture_file`. Adding a YAML alone does
not register a new voice command.

To preview the initial pose with the fake driver and MoveIt running:

```bash
ros2 launch ur5e_gesture_control ur5e_gesture.launch.py sequence_file:=init.yaml execute:=false
```

This checks the moveJ endpoint only. The IK seed does not guarantee a unique joint configuration.

| Motion type | Behavior |
| --- | --- |
| `moveJ` | IK followed by a direct joint-controller movement. The path is **not collision checked**. |
| `moveL` | MoveIt computes a complete Cartesian path with collision checking and a joint-jump check. |
| `planned` | IK followed by a MoveIt joint-space plan that considers the planning scene. |

YAML positions are in millimetres and orientations in degrees. `moveJ` and
`planned` use the current joints as the IK seed unless `seed_from_joint_states`
is false and `seed_joints` is provided. A seed does not guarantee a particular
posture. `duration` applies to direct `moveJ`; MoveIt times the other motions.
The [classroom guide](../../Documentation/2_UR5e_Classroom_Architecture.md) distinguishes remote gesture requests from local HRI commands.

## Build

On the prepared ROS 2 Humble workspace:

```bash
cd ~/UR5e_social_robotics
source /opt/ros/humble/setup.bash
source .venv-humble/bin/activate
.venv-humble/bin/python /usr/bin/colcon build --packages-up-to ur5e_gesture_control
source install/setup.bash
```

Source the same environment in each terminal and use the same ROS domain.
Start the fake driver in terminal 1:

```bash
ros2 launch ur_robot_driver ur_control.launch.py \
  ur_type:=ur5e robot_ip:=192.168.0.20 \
  use_fake_hardware:=true launch_rviz:=false
```

Start MoveIt and RViz in terminal 2:

```bash
ros2 launch ur_moveit_config ur_moveit.launch.py ur_type:=ur5e launch_rviz:=true
```

## Test with a table and cylinder

In terminal 3, start the table and its `base_link` to `table` TF:

```bash
ros2 run ur5e_gesture_control scene_table
```

In terminal 4, add the default cylinder (x=-8 cm, y=-38 cm, height=35 cm,
radius=2 cm):

```bash
ros2 run ur5e_gesture_control scene_cylinder
```

`x_cm` and `y_cm` use the `table` frame. All dimensions are in centimetres;
the cylinder base is on the table plane. The box is 1 x 1 x 0.05 m. Stop any
other table TF publisher or test-scene node before starting these nodes.
The planning scene is shared by all clients of this MoveIt instance.

In terminal 5, preview the gesture without moving:

```bash
ros2 launch ur5e_gesture_control ur5e_gesture.launch.py \
  sequence_file:=handshake.yaml execute:=false publish_table_tf:=false
```

Add `publish_table_tf:=false` to the **gesture launch command** whenever
`scene_table` is running, because `scene_table` already publishes the TF.
Without `scene_table` or another table TF publisher, omit this argument: the
gesture launch publishes the TF by default. The TF alone is not a table
collision object.

Inspect the scene and paths in RViz. Preview computes only the MoveJ endpoint,
not the controller's path. It uses each predicted endpoint as the next start.
Testing a single step with `step_name:=handshake` instead starts from the
robot's current state.

To execute with fake hardware while `scene_table` is running:

```bash
ros2 launch ur5e_gesture_control ur5e_gesture.launch.py \
  sequence_file:=handshake.yaml execute:=true publish_table_tf:=false
```

It replans; it does not execute the previously displayed preview. MoveJ is not
collision checked. Start with fake hardware and inspect the result before any
real robot test.

To change the cylinder, stop its node with Ctrl+C and run it again with new
parameters. For example, compare these two obstacle heights in RViz:

```bash
# 35 cm: the default test
ros2 run ur5e_gesture_control scene_cylinder --ros-args \
  -p x_cm:=-8.0 -p y_cm:=-38.0 -p height_cm:=35.0 -p radius_cm:=2.0
```
![](./Init.png)
![](./handshake.png)
```bash
# 38 cm: the taller obstacle test
ros2 run ur5e_gesture_control scene_cylinder --ros-args \
  -p x_cm:=-8.0 -p y_cm:=-38.0 -p height_cm:=38.0 -p radius_cm:=2.0
```
![](./Init_colision.png)
![](./handshake_colision.png)

Run only one cylinder node at a time and preview the same gesture for each
height. In the observed fake-hardware test, 35 cm allowed a smooth, nearly
direct planned path. At 38 cm, the planned movement visibly went around the
obstacle and the complete gesture finished. The exact path can vary with the
robot start state, planning scene and planner. Check the result in RViz; neither
outcome is guaranteed for every run. MoveJ remains unchecked for collisions.

At the end, stop the cylinder and then the table while MoveIt is
still running; each node removes its object. If cleanup fails, stop the relevant
node and run:

```bash
ros2 run ur5e_gesture_control scene_cylinder --ros-args -p remove_only:=true
ros2 run ur5e_gesture_control scene_table --ros-args -p remove_only:=true
```

If MoveIt reports an error, inspect its terminal for details such as collision
pairs. The gesture node also reports action and MoveIt/controller error codes.

## Future improvements

- Validate the direct MoveJ trajectory against the planning scene.
- Inspect and execute the same saved plan rather than replanning.
- Add an explicit fallback for a failed step.
- Compare IK solutions and plans using joint travel, obstacle clearance and
  singularity criteria; explore waypoints around obstacles.

## Individual gesture steps

Use the full gesture launch for sequences. Each individual launch requires a
matching step in the selected YAML. These examples preview the default handshake
with `execute:=false`. Set `publish_table_tf:=false` if another node supplies the table TF.

```bash
ros2 launch ur5e_gesture_control ur5e_gesture_moveJ.launch.py step_name:=home_start
ros2 launch ur5e_gesture_control ur5e_gesture_moveL.launch.py step_name:=handshake
ros2 launch ur5e_gesture_control ur5e_gesture_planned.launch.py step_name:=approach_handshake
```

The client, server and scene executables also have matching launch files.
