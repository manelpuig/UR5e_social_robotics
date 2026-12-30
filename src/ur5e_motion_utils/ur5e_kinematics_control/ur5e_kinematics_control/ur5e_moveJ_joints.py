#!/usr/bin/env python3

import math
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory

import rclpy
from rclpy.duration import Duration as RclpyDuration
from rclpy.node import Node
from rclpy.time import Time

from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from builtin_interfaces.msg import Duration
from tf2_ros import Buffer, TransformException, TransformListener


def euler_from_quaternion(qx, qy, qz, qw):
    """Return roll, pitch and yaw (radians) from an XYZW quaternion."""
    sinr_cosp = 2.0 * (qw * qx + qy * qz)
    cosr_cosp = 1.0 - 2.0 * (qx * qx + qy * qy)
    roll = math.atan2(sinr_cosp, cosr_cosp)

    sinp = 2.0 * (qw * qy - qz * qx)
    if abs(sinp) >= 1.0:
        pitch = math.copysign(math.pi / 2.0, sinp)
    else:
        pitch = math.asin(sinp)

    siny_cosp = 2.0 * (qw * qz + qx * qy)
    cosy_cosp = 1.0 - 2.0 * (qy * qy + qz * qz)
    yaw = math.atan2(siny_cosp, cosy_cosp)

    return roll, pitch, yaw


def build_points(targets):
    """Convert six joint angles in degrees and cumulative times to ROS points."""
    if not isinstance(targets, list) or not targets:
        raise ValueError("Expected a non-empty list of targets")
    points = []
    previous_ns = 0
    for index, target in enumerate(targets):
        if not isinstance(target, dict) or "time_sec" not in target:
            raise ValueError(f"Target {index} requires joints_deg and time_sec")
        angles = target.get("joints_deg")
        if not isinstance(angles, list) or len(angles) != 6:
            raise ValueError(f"Target {index} requires six joint angles")
        values = angles + [target["time_sec"]]
        if any(type(x) not in (int, float) or not math.isfinite(x) for x in values):
            raise ValueError(f"Target {index} requires finite numbers")
        time_ns = round(target["time_sec"] * 1e9)
        if time_ns <= previous_ns:
            raise ValueError("Times must be positive and strictly increasing")
        previous_ns = time_ns
        sec, nanosec = divmod(time_ns, 1_000_000_000)
        point = JointTrajectoryPoint()
        point.positions = [math.radians(q) for q in angles]
        point.time_from_start = Duration(sec=sec, nanosec=nanosec)
        points.append(point)
    return points


class UR5eMoveJJoints(Node):

    def __init__(self):
        super().__init__("ur5e_moveJ_joints")

        self.declare_parameter(
            "target_deg",
            [0.0, -90.0, 90.0, 0.0, 90.0, 0.0]
        )
        self.declare_parameter(
            "time_sec",
            5.0
        )
        self.declare_parameter(
            "controller_topic",
            "/scaled_joint_trajectory_controller/joint_trajectory"
        )
        self.declare_parameter("base_frame", "base_link")
        self.declare_parameter("tcp_frame", "tool0")
        self.declare_parameter("tf_timeout_sec", 2.0)

        self.declare_parameter("trajectory_file", "")
        self.target_deg = self.get_parameter("target_deg").value
        self.time_sec = float(self.get_parameter("time_sec").value)
        self.controller_topic = str(
            self.get_parameter("controller_topic").value
        )
        self.base_frame = str(self.get_parameter("base_frame").value)
        self.tcp_frame = str(self.get_parameter("tcp_frame").value)
        self.tf_timeout_sec = float(
            self.get_parameter("tf_timeout_sec").value
        )

        filename = self.get_parameter("trajectory_file").value
        if filename:
            path = Path(filename).expanduser()
            if not path.is_absolute():
                share = get_package_share_directory("ur5e_kinematics_control")
                path = Path(share) / "config" / path
            with path.open(encoding="utf-8") as stream:
                data = yaml.safe_load(stream)
            self.targets = data.get("targets") if isinstance(data, dict) else None
            self.get_logger().info(f"Using trajectory from {path} instead of target_deg and time_sec")
        else:
            self.targets = [{"joints_deg": list(self.target_deg), "time_sec": self.time_sec}]
        self.points = build_points(self.targets)
        self.time_sec = float(self.targets[-1]["time_sec"])

        self.pub = self.create_publisher(
            JointTrajectory,
            self.controller_topic,
            10
        )

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.get_logger().info(
            f"Publishing trajectory to: {self.controller_topic}"
        )

        self.start_timer = self.create_timer(1.0, self.send_trajectory)
        self.shutdown_timer = None

        self.sent = False
        self.done = False

    def send_trajectory(self):
        if self.sent:
            return


        msg = JointTrajectory()
        msg.joint_names = [
            "shoulder_pan_joint",
            "shoulder_lift_joint",
            "elbow_joint",
            "wrist_1_joint",
            "wrist_2_joint",
            "wrist_3_joint",
        ]

        msg.points = self.points
        self.pub.publish(msg)
        self.get_logger().info(f"Sent {len(msg.points)} point(s), duration {self.time_sec} s")
        self.sent = True
        self.start_timer.cancel()
        self.shutdown_timer = self.create_timer(self.time_sec, self.finish_node)

    def finish_node(self):
        self.get_logger().info("Motion time finished. Reading TCP pose from TF.")

        try:
            transform = self.tf_buffer.lookup_transform(
                self.base_frame,
                self.tcp_frame,
                Time(),
                timeout=RclpyDuration(seconds=self.tf_timeout_sec),
            )

            translation = transform.transform.translation
            rotation = transform.transform.rotation
            roll, pitch, yaw = euler_from_quaternion(
                rotation.x,
                rotation.y,
                rotation.z,
                rotation.w,
            )

            self.get_logger().info(
                f"TCP pose ({self.base_frame} -> {self.tcp_frame})"
            )
            self.get_logger().info(
                "  position [m]: "
                f"x={translation.x:.6f}, y={translation.y:.6f}, "
                f"z={translation.z:.6f}"
            )
            self.get_logger().info(
                "  quaternion [x, y, z, w]: "
                f"[{rotation.x:.6f}, {rotation.y:.6f}, "
                f"{rotation.z:.6f}, {rotation.w:.6f}]"
            )
            self.get_logger().info(
                "  RPY [deg]: "
                f"roll={math.degrees(roll):.3f}, "
                f"pitch={math.degrees(pitch):.3f}, "
                f"yaw={math.degrees(yaw):.3f}"
            )
        except TransformException as error:
            self.get_logger().error(
                f"Could not obtain transform {self.base_frame} -> "
                f"{self.tcp_frame}: {error}"
            )

        self.get_logger().info("Closing node.")
        if self.shutdown_timer is not None:
            self.shutdown_timer.cancel()
        self.done = True


def main(args=None):
    rclpy.init(args=args)
    node = UR5eMoveJJoints()

    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.1)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
