# Social Robotics with the UR5e:

# Guided practical activity: previous simulation before real development

### Session 2 - Ubuntu 22.04, VS Code and ROS 2 Humble

### Goal and requirements

Before Session 2, simulate the same `handshake, give5 and custom_motion` movement locally with ROS 2, the fake UR5e driver, MoveIt 2, and RViz. All five ROS 2 processes run on the same Ubuntu computer.

### 1. Create a new ROSject on theConstruct environment

You need Ubuntu 22.04 and **ROS 2 Humble**. Work in TheConstruct environment for this activity. Each time you enter its environment, run:

```bash
sudo apt update
sudo apt install ros-humble-ur
```

### 2. Clone and open the project

In a terminal, run:

```bash
cd /home/user
git clone https://github.com/GITHUB_USERNAME/UR5e_social_robotics.git
cd /home/user/UR5e_social_robotics
```

### 2a. Review `~/.bashrc`

Open it with `code ~/.bashrc` and add these lines at the end. Do not add duplicates if they already exist:

```bash
# ROS 2 Humble and this local workspace
source /opt/ros/humble/setup.bash
source /home/user/UR5e_social_robotics/install/setup.bash
cd /home/user/UR5e_social_robotics
# Local, one-computer simulation
export ROS_DOMAIN_ID=0
export ROS_LOCALHOST_ONLY=0
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
```

For this local activity, `ROS_LOCALHOST_ONLY=0` enables ROS 2 communication on this computer and others in the network.

### 3. Build the workspace

In the VS Code integrated terminal:

```bash
cd /home/user/UR5e_social_robotics
colcon build --packages-up-to ur5e_gesture_control
source install/setup.bash
```


## 4. Define your social movement

Copy [handshake_moveit.yaml](../src/ur5e_gesture_control/motions/handshake_moveit.yaml)
to `src/ur5e_gesture_control/motions/wave_moveit.yaml`. Choose a descriptive name for your gesture.
Keep the `common` block and edit the ordered `steps`. Use millimetres for
`target_xyz` and degrees for `target_rpy`. Select `moveJ`, `moveL` or `planned`
for each step as described in [Session 4a](4a_ROS2_Session.md#define-your-social-movement).
Check the server's reported gestures directory before testing.

### 5. Verify the examples and your social movement

Open **five VS Code terminals**. Then start one process in each terminal.

**Terminal 1 - fake UR5e driver**

```bash
ros2 launch ur_robot_driver ur_control.launch.py \
  ur_type:=ur5e robot_ip:=192.168.0.20 \
  use_fake_hardware:=true launch_rviz:=false
```

**Terminal 2 - MoveIt 2 and RViz**

```bash
ros2 launch ur_moveit_config ur_moveit.launch.py \
  ur_type:=ur5e launch_rviz:=true
```

Wait until RViz displays the robot and MoveIt 2 is ready.

![](./Images/ROS2Activity/moveit2.png)

**Terminal 3 - gesture server**

Use `execute:=true` here only with the fake driver above in a separate ROS domain. For preview only, use `execute:=false`.

```bash
ros2 launch ur5e_gesture_control ur5e_gesture_server.launch.py execute:=true
```

**Terminal 4 - gesture client**

```bash
ros2 run ur5e_gesture_control ur5e_gesture_client
```

**Terminal 5 - example requests**

Send one command at a time. Wait for the client to report completion before sending the next.

```bash
ros2 topic pub --once /social_behavior std_msgs/msg/String "{data: 'handshake_moveit'}"
ros2 topic pub --once /social_behavior std_msgs/msg/String "{data: 'give5_moveit'}"
```

![](./Images/ROS2Activity/init_pose.png)

Both supplied motions must run in RViz.

Finally, send your motion:

```bash
ros2 topic pub --once /social_behavior std_msgs/msg/String "{data: 'wave_moveit'}"
```

For `wave_moveit.yaml`, send `wave_moveit`. Wait for completion before the next request.

**Insert the video of simulated motion here!**

### 6. Delivery

Update the Director's group GitHub repository with:

- `UR5e_social_robotics/src/ur5e_gesture_control/motions/<motion_name>_moveit.yaml`;
- Inserted video of simulated motion.
