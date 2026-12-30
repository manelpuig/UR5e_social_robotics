#!/usr/bin/env python3

import math

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time

from sensor_msgs.msg import JointState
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


def format_pose(transform):
    """Format the TF rotation and convert only the translation to mm."""
    t, q = transform.translation, transform.rotation
    norm = math.hypot(q.x, q.y, q.z, q.w)
    x, y, z, w = (v / norm for v in (q.x, q.y, q.z, q.w))
    rotation = (
        (1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)),
        (2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)),
        (2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)),
    )
    xyz = [round(v * 1000, 3) or 0.0 for v in (t.x, t.y, t.z)]
    rpy = [round(math.degrees(a), 3) or 0.0 for a in euler_from_quaternion(x, y, z, w)]
    rows = []
    for row, position in zip(rotation, xyz):
        values = " ".join(f"{round(v, 4) or 0.0:8.4f}" for v in row)
        rows.append(f"[{values} {position:10.3f} ]")
    rows.append("[  0.0000   0.0000   0.0000      1.000 ]")
    return "\n".join([
        "Position [mm]: X={:.3f}  Y={:.3f}  Z={:.3f}".format(*xyz),
        "RPY [deg]: roll={:.3f}  pitch={:.3f}  yaw={:.3f}".format(*rpy),
        "Homogeneous transformation (translation in mm):",
        *rows,
    ])


class UR5eModelJoints(Node):

    def __init__(self):
        super().__init__("ur5e_model_joints")

        self.declare_parameter(
            "target_deg",
            [0.0, -90.0, 90.0, 0.0, 90.0, 0.0],
        )
        self.declare_parameter("joint_states_topic", "/joint_states")
        self.declare_parameter("base_frame", "base")
        self.declare_parameter("tcp_frame", "tool0")
        self.declare_parameter("publish_duration_sec", 0.0)
        self.declare_parameter("tf_timeout_sec", 2.0)

        self.target_deg = [
            float(value)
            for value in self.get_parameter("target_deg").value
        ]
        self.joint_states_topic = str(
            self.get_parameter("joint_states_topic").value
        )
        self.base_frame = str(self.get_parameter("base_frame").value)
        self.tcp_frame = str(self.get_parameter("tcp_frame").value)
        self.publish_duration_sec = float(
            self.get_parameter("publish_duration_sec").value
        )
        self.tf_timeout_sec = float(
            self.get_parameter("tf_timeout_sec").value
        )

        if len(self.target_deg) != 6:
            raise RuntimeError(
                "Parameter 'target_deg' must contain exactly 6 values"
            )
        if not all(math.isfinite(a) for a in self.target_deg):
            raise ValueError("Joint angles must be finite")
        if not math.isfinite(self.publish_duration_sec) or self.publish_duration_sec < 0:
            raise ValueError("Use zero for continuous publishing or a positive duration")
        if not math.isfinite(self.tf_timeout_sec) or self.tf_timeout_sec < 0:
            raise ValueError("tf_timeout_sec must be finite and nonnegative")

        self.joint_names = [
            "shoulder_pan_joint",
            "shoulder_lift_joint",
            "elbow_joint",
            "wrist_1_joint",
            "wrist_2_joint",
            "wrist_3_joint",
        ]
        self.target_rad = [math.radians(value) for value in self.target_deg]

        self.publisher = self.create_publisher(
            JointState,
            self.joint_states_topic,
            10,
        )
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.first_stamp_ns = None
        self.last_warning_ns = 0
        self.done = False
        self.pose_printed = False
        self.publish_timer = self.create_timer(0.1, self.publish_joint_state)
        self.get_logger().info(
            f"Publishing {self.joint_states_topic} at 10 Hz. "
            "Close joint_state_publisher_gui. Press Ctrl+C to stop."
        )

    def publish_joint_state(self):
        now = self.get_clock().now()
        if self.first_stamp_ns is None:
            self.first_stamp_ns = self.last_warning_ns = now.nanoseconds
        message = JointState()
        message.header.stamp = now.to_msg()
        message.name = self.joint_names
        message.position = self.target_rad
        self.publisher.publish(message)

        if not self.pose_printed:
            self.try_pose(now.nanoseconds)

        elapsed = (now.nanoseconds - self.first_stamp_ns) * 1e-9
        if self.publish_duration_sec and elapsed >= self.publish_duration_sec:
            if not self.pose_printed:
                self.get_logger().error("Timed run ended without a fresh TF pose.")
            self.done = True

    def try_pose(self, now_ns):
        # Do not block the executor: the listener needs to process incoming TF.
        try:
            tf = self.tf_buffer.lookup_transform(self.base_frame, self.tcp_frame, Time())
        except TransformException as exc:
            reason = str(exc)
        else:
            stamp = tf.header.stamp
            if stamp.sec * 1_000_000_000 + stamp.nanosec >= self.first_stamp_ns:
                self.get_logger().info(
                    f"\nUR5e ROBOT MODEL\nJoint angles [deg]: {self.target_deg}\n"
                    f"Reference frame: {self.base_frame}    Tool frame: {self.tcp_frame}\n"
                    + format_pose(tf.transform)
                )
                self.pose_printed = True
                return
            reason = "Transform predates the first joint state"

        if self.tf_timeout_sec and now_ns - self.last_warning_ns >= self.tf_timeout_sec * 1e9:
            self.get_logger().warning(
                f"Waiting for {self.base_frame} -> {self.tcp_frame}: {reason}"
            )
            self.last_warning_ns = now_ns


def main(args=None):
    rclpy.init(args=args)
    node = UR5eModelJoints()
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.1)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
