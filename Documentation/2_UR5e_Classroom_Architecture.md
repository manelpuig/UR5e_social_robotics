# UR5e classroom architecture

The Student PCs are clients. They request social movements over the classroom
network. The Teacher PC runs the motion service and has the Ethernet connection
to the UR5e. The instructor supervises execution.

## Classroom network

```text
Student PC 1 ─┐
Student PC 2 ─┼── classroom network ── Teacher PC ── Ethernet ── UR5e
Student PC 3 ─┤
Student PC 4 ─┘
```

The Teacher PC has two network interfaces.

| Device | Network | Address |
|---|---|---|
| Teacher PC | Classroom LAN | `192.168.1.5/24` |
| Teacher PC | Robot Ethernet | `192.168.0.10/24` |
| UR5e | Robot Ethernet | `192.168.0.20/24` |
| Student PCs 1–4 | Classroom LAN | `192.168.1.15/24`, `192.168.1.25/24`, `192.168.1.35/24`, `192.168.1.45/24` |

## How each session uses the network

| Session | Student request | Teacher execution |
|---|---|---|
| [Python sockets](3a_Python_Sockets_Session.md) | Send the complete YAML over TCP port `5000` and receive `OK` or `ERROR`. | Simulate in RoboDK or send URScript to the robot on TCP port `30002`. |
| [4a · ROS 2](4a_ROS2_Session.md) | Publish `handshake` on `/social_behavior`. | The gesture server reads the matching YAML on the Teacher PC. |
| [4b · Face and voice](4b_Face_and_Voice_HRI_ROS2_Demo.md) | Speak **robot handshake** at the Teacher PC. | The local gesture manager maps `handshake` to `handshake.yaml`. |

For ROS 2, match the Teacher's `ROS_DOMAIN_ID` to the selected Student PC
(group 1–4). DDS uses domain-dependent UDP ports. A domain groups discovery,
and access to real-robot control is reserved for the Teacher PC.

## Two routes to the same gesture

### 4a · Classroom client and server

```mermaid
flowchart TD
    A["Student · /social_behavior"] --> B["ur5e_gesture_client"]
    B -->|"/ur5e/run_gesture"| C["Teacher · ur5e_gesture_server"]
    C --> D["ur5e_gesture"]
```

The service uses `ur5e_interfaces/srv/RunGesture`. The client sends the file
stem. Copy the YAML to the server's `gestures_dir` first. Check the client log
for success or failure. The result topic carries the gesture name in either case.

### 4b · Local voice and face demo

```mermaid
flowchart TD
    A["Voice interpreter"] -->|"/social_behavior/request"| B["Face verification"]
    B -->|"/social_behavior"| C["gesture_manager_node"]
    C --> D["ur5e_gesture"]
```

Stop the 4a client and server before starting 4b. Both routes subscribe to
`/social_behavior`. Direct publication bypasses the voice and face checks.

### Motion execution

Both routes use [ur5e_gesture_control](../src/ur5e_gesture_control/README.md).
Each YAML step selects a motion type.

| Type | How the robot reaches the pose |
|---|---|
| `moveJ` | IK and direct joint interpolation. No path collision check. |
| `moveL` | Cartesian path with collision checking against the planning scene. |
| `planned` | IK followed by joint-space planning with MoveIt 2. |

The [kinematics exercises](Files/References/UR5e_Control_and_Kinematics.md)
run independently of both gesture routes. Session 5 is pending redesign.

## Shared testing procedure

Verify these motions in this order:

1. `handshake`;
2. `give5`;
3. the new motion prepared at home (`<motion_name>`).

Use the same gesture name in 4a and 4b. For example, `handshake` selects `handshake.yaml` in both sessions. First run the three motions in simulation. Then run them on the real UR5e in the same order.

Before a real test, the instructor reviews every pose and trajectory for
workspace, collision and joint-limit risks. Confirm the TCP and payload, keep
the workspace clear and the emergency stop accessible, and run at reduced
speed with instructor approval. Stop if the real motion differs from simulation.

For each motion, record the simulation result, the real-robot result, any
error or protective stop, and the main difference between the two executions.
