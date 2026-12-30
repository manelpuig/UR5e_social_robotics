from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('service_name', default_value='/ur5e/run_gesture'),
        DeclareLaunchArgument('request_topic', default_value='/social_behavior'),
        DeclareLaunchArgument('result_topic', default_value='/social_behavior/result'),
        Node(
            package='ur5e_gesture_control',
            executable='ur5e_gesture_client',
            output='screen',
            parameters=[{
                'service_name': ParameterValue(LaunchConfiguration('service_name'), value_type=str),
                'request_topic': ParameterValue(LaunchConfiguration('request_topic'), value_type=str),
                'result_topic': ParameterValue(LaunchConfiguration('result_topic'), value_type=str),
            }],
        ),
    ])
