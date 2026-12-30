from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('remove_only', default_value='false'),
        DeclareLaunchArgument('x_cm', default_value='-8.0'),
        DeclareLaunchArgument('y_cm', default_value='-38.0'),
        DeclareLaunchArgument('height_cm', default_value='35.0'),
        DeclareLaunchArgument('radius_cm', default_value='2.0'),
        Node(
            package='ur5e_gesture_control',
            executable='scene_cylinder',
            output='screen',
            parameters=[{
                'remove_only': ParameterValue(LaunchConfiguration('remove_only'), value_type=bool),
                'x_cm': ParameterValue(LaunchConfiguration('x_cm'), value_type=float),
                'y_cm': ParameterValue(LaunchConfiguration('y_cm'), value_type=float),
                'height_cm': ParameterValue(LaunchConfiguration('height_cm'), value_type=float),
                'radius_cm': ParameterValue(LaunchConfiguration('radius_cm'), value_type=float),
            }],
        ),
    ])
