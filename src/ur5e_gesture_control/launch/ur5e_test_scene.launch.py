from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('remove_only', default_value='false'),
        Node(
            package='ur5e_gesture_control',
            executable='ur5e_test_scene',
            output='screen',
            parameters=[{
                'remove_only': ParameterValue(LaunchConfiguration('remove_only'), value_type=bool),
            }],
        ),
    ])
