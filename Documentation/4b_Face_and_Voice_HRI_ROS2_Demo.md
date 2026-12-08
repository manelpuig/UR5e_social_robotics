# Face and Voice HRI Demo with ROS 2

In this demonstration, the student works on the Teacher PC beside the UR5e
with a dedicated `user` account and a persistent ROS 2 workspace for a six-month
TFG. Start the nodes separately in simulation, repeat an approved gesture on
the real robot, then run the integrated launch.

The [ROS 2 lab session](4a_ROS2_Session.md) covers the client–server exercise.

### Nodes and topics

```mermaid
flowchart TD
    Mic[Microphone] --> Voice[voice_node]
    Voice -->|/voice/text| Interpreter[voice_interpreter_node]
    Interpreter -->|/social_behavior/request| Face[face_verification_node]
    Camera[Camera] --> Face
    Face --> Speaker[Speaker]
    Face -->|/social_behavior after authorisation| Manager[gesture_manager_node]
    Manager -->|starts| Gesture[ur5e_gesture]
    Gesture --> MoveIt[MoveIt 2]
    MoveIt --> Driver[UR driver]
    Driver --> Robot[Fake hardware or real UR5e]
```

## 1. Prepare the TFG workspace

The instructor provisions the `user` account without `sudo` and sets up its
workspace and access to the camera and audio devices. Use the same development
workflow as the instructor's `biorob` account, with a separate checkout and
build in the student's home directory. Keep the hardware configuration and
the `biorob` workspace under the instructor's control.

Log in locally as `user` or open a **VS Code Remote - SSH** window from the
Student PC as `user` on the Teacher PC. Open `~/UR5e_social_robotics` there.
Commands in the remote terminal run on the Teacher PC, where the camera and
audio devices are connected. For the demo, use the Teacher PC's local desktop
to show RViz and the OpenCV face-verification window. An SSH terminal alone
does not display those windows on the Student PC.

Use native ROS 2 Humble or an instructor-provisioned container for `user`.
See [native setup](Files/References/UR5e_ROS2_Setup.md) and the
[Docker guide](Files/Docker/UB_Custom_Docker_container_ur5e.md) for workspace
dependencies. A student container must use the student's workspace. Keep
the system Docker socket and the instructor's privileged Compose setup under
instructor control.

With `.venv-humble` prepared, build from the workspace root:

```bash
source /opt/ros/humble/setup.bash
source .venv-humble/bin/activate
.venv-humble/bin/python /usr/bin/colcon build --base-paths src
source install/setup.bash
```

Use the same sourced workspace and `ROS_DOMAIN_ID` in all demo terminals.
Stop any previous driver or demo that uses the same devices or ROS topics.
Place the authorised participant's reference photo in
`Documentation/Files/Camera&Microphone` and pass its filename as
`authorised_user`. The examples use `Manel.png`.

### Check the camera and audio

Use these commands in the same ROS 2 environment where the demo will run.

- **Microphone.** Run the probe below and use the working index for
  `microphone_index`. Say **robot give me five**, look for a `Transcription:`
  line, then press Ctrl+C to release the microphone.
- **Speaker.** Run `aplay -l` and test the device with the second command.
  Use the working ALSA device for playback.

```bash
python "Documentation/Files/Camera&Microphone/voice_transcription_node.py" --list-mics
python "Documentation/Files/Camera&Microphone/voice_transcription_node.py" --mic 0
espeak-ng --stdout 'Hello' | aplay -D plughw:CARD=USB,DEV=0
```

For a **USB webcam**, run `v4l2-ctl --list-devices` and use the capture device
number for `camera_index`, for example `0` for `/dev/video0`. Omit `image_topic`.

For an **Orbbec Gemini 2**, start the
[camera driver](Files/Camera%26Microphone/Gemini2_installation.md)
in a dedicated terminal:

```bash
ros2 launch orbbec_camera gemini2.launch.py \
  color_width:=640 color_height:=480 color_fps:=15 \
  depth_width:=640 depth_height:=400 depth_fps:=15 \
  depth_registration:=true enable_point_cloud:=false enable_ir:=false
```

Use the RGB topic as `image_topic`. Check the example topic with
`ros2 topic hz /camera/color/image_raw`, then stop the check with Ctrl+C.

## 2. Run the components separately with fake hardware

Run each block in its own prepared terminal. For Orbbec, keep the camera
driver running from the device check.

**Terminal 1 — UR driver with fake hardware**

```bash
ros2 launch ur_robot_driver ur_control.launch.py \
  ur_type:=ur5e robot_ip:=192.168.0.20 \
  use_fake_hardware:=true launch_rviz:=false
```

**Terminal 2 — MoveIt and RViz**

```bash
ros2 launch ur_moveit_config ur_moveit.launch.py ur_type:=ur5e launch_rviz:=true
```

**Terminal 3 — Gesture manager**

Begin with planning only. Once the fake driver and MoveIt are ready, check
the plan in RViz and the runner status in the terminal.

```bash
ros2 launch social_robot_behaviors gesture_behavior.launch.py execute:=false
```

**Terminal 4 — Face verification**

The face node plays the greeting and spoken feedback. Set
`HRI_SPEAKER_DEVICE` and `HRI_SPEECH_VOICE` on this command to override its
playback defaults. The example uses the Orbbec RGB topic and Jabra speaker.
For a USB webcam, omit `image_topic` and set `camera_index`.

```bash
HRI_SPEAKER_DEVICE=plughw:CARD=USB,DEV=0 HRI_SPEECH_VOICE=en-gb \
  ros2 run social_robot_hri face_verification_node --ros-args \
  -p authorised_user:=Manel.png -p image_topic:=/camera/color/image_raw
```

**Terminal 5 — Voice transcription (microphone input)**

```bash
ros2 run social_robot_hri voice_node --ros-args -p microphone_index:=6
```

**Terminal 6 — Voice interpretation**

```bash
ros2 run social_robot_hri voice_interpreter_node --ros-args \
  -p activation_word:=robot -p output_topic:=/social_behavior/request \
  -p speech_feedback:=true
```

1. Show an unrecognised face and say **robot handshake**. Observe the
   transcript and parsed request. Check that the gesture manager does not
   receive a gesture while the face is unrecognised.
2. Show the authorised face. Check that the face node reports authorisation,
   then say **robot handshake** again. Check the runner logs and the plan.
   Authorisation applies for the rest of the face node's session.
3. Restart the gesture manager with `execute:=true` while keeping the driver
   on fake hardware. Repeat the command and observe the simulated motion in
   RViz. Repeat for **robot give me five** if it is part of the demo.

Use `ros2 topic echo` on the three topics above to follow a command between
nodes. The result topic `/social_behavior/result` reports the gesture name.
Use the runner logs to check whether planning and execution succeeded.

## 3. Repeat with the real UR5e

Stop the fake-hardware nodes before switching. The instructor reviews the
selected motion and supervises the trial at the robot, following the
[classroom testing procedure](2_UR5e_Classroom_Architecture.md#shared-testing-procedure).
Load and start the **External Control** program on the teach pendant as part
of the instructor-supervised driver setup.

Repeat the separate-terminal setup with `use_fake_hardware:=false` in the
driver command and the real robot's IP address. Start the gesture manager in
planning-only mode. Once the instructor has reviewed the plan and cleared the
trial, restart the manager with `execute:=true` and repeat the same approved
gesture. Keep the teach pendant and emergency stop accessible. The spoken
command **robot stop** ends the face session. Use the robot's physical safety
controls for an immediate stop.

## 4. Run the integrated launch

Stop the nodes started in the separate terminals before running the integrated
launch. Start it with fake hardware for the final demonstration. It starts
the UR driver, MoveIt/RViz, the gesture manager and the face and voice nodes
when `enable_hri:=true`. With `start_orbbec:=true`, it also starts the
Orbbec driver. Use `start_orbbec:=false` if that driver is already publishing.

**Orbbec Gemini 2 and Jabra speakerphone**

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=true execute:=true \
  enable_hri:=true authorised_user:=Manel.png \
  start_orbbec:=true image_topic:=/camera/color/image_raw \
  microphone_index:=6 \
  speaker_device:=plughw:CARD=USB,DEV=0 speech_voice:=en-gb
```

**USB webcam and USB audio output**

```bash
ros2 launch social_robot_hri face_voice_gesture_hri.launch.py \
  use_fake_hardware:=true execute:=true \
  enable_hri:=true authorised_user:=Manel.png \
  camera_index:=0 microphone_index:=0 \
  speaker_device:=plughw:CARD=Device,DEV=0 speech_voice:=en-gb
```

Use `execute:=false` for planning only. For a later supervised real-robot
trial with the integrated launch, use the same hardware checks as in
[the separate-terminal trial](#3-repeat-with-the-real-ur5e) and set
`use_fake_hardware:=false` and `robot_ip` to the real robot's address.
In the integrated launch, ending the face session also shuts down the nodes
started by that launch.

For a custom motion, add the YAML under `src/ur5e_gesture_control/motions`,
rebuild and source the workspace, pass its filename as `gesture_file`, and
say **robot my gesture**. See the [gesture control README](../src/ur5e_gesture_control/README.md)
for the YAML format and planning scene.
