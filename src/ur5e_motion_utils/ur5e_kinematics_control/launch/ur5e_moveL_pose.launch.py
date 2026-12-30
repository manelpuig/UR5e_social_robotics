from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('target_xyz'),
        DeclareLaunchArgument('target_rpy'),
        DeclareLaunchArgument('target_frame', default_value='table'),
        DeclareLaunchArgument('planning_frame', default_value='base_link'),
        DeclareLaunchArgument('group_name', default_value='ur_manipulator'),
        DeclareLaunchArgument('ik_link', default_value='tool0'),
        DeclareLaunchArgument('joint_states_topic', default_value='/joint_states'),
        DeclareLaunchArgument('cartesian_service', default_value='/compute_cartesian_path'),
        DeclareLaunchArgument('execute_action', default_value='/execute_trajectory'),
        DeclareLaunchArgument('cartesian_step_m', default_value='0.01'),
        Node(
            package='ur5e_kinematics_control',
            executable='ur5e_moveL_pose',
            output='screen',
            parameters=[{
                'target_xyz': LaunchConfiguration('target_xyz'),
                'target_rpy': LaunchConfiguration('target_rpy'),
                'target_frame': ParameterValue(LaunchConfiguration('target_frame'), value_type=str),
                'planning_frame': ParameterValue(LaunchConfiguration('planning_frame'), value_type=str),
                'group_name': ParameterValue(LaunchConfiguration('group_name'), value_type=str),
                'ik_link': ParameterValue(LaunchConfiguration('ik_link'), value_type=str),
                'joint_states_topic': ParameterValue(LaunchConfiguration('joint_states_topic'), value_type=str),
                'cartesian_service': ParameterValue(LaunchConfiguration('cartesian_service'), value_type=str),
                'execute_action': ParameterValue(LaunchConfiguration('execute_action'), value_type=str),
                'cartesian_step_m': ParameterValue(LaunchConfiguration('cartesian_step_m'), value_type=float),
            }],
        ),
    ])
