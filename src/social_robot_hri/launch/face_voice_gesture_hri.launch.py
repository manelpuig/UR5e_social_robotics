"""Local face/voice demo with the gesture runner and optional Orbbec driver."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, GroupAction, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
from pathlib import Path
import re


def gesture_launch(context):
    name = LaunchConfiguration('gesture_file').perform(context)
    if not re.fullmatch(r'[A-Za-z0-9_-]+(?:\.yaml)?', name):
        raise ValueError('gesture_file must be a gesture name or YAML filename, without a path')
    if not name.endswith('.yaml'):
        name += '.yaml'
    path = Path(get_package_share_directory('ur5e_gesture_control')) / 'motions' / name
    if not path.is_file():
        raise ValueError(f'Gesture file not found: {path}. Rebuild and source the workspace.')
    return [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([
            FindPackageShare('social_robot_behaviors'), 'launch', 'gesture_behavior.launch.py'])),
        launch_arguments={'gesture_file': str(path),
                          'execute': LaunchConfiguration('execute'),
                          'publish_table_tf': LaunchConfiguration('publish_table_tf')}.items())]


def generate_launch_description():
    def include(package, filename, arguments, condition=None):
        return IncludeLaunchDescription(
            PythonLaunchDescriptionSource(PathJoinSubstitution(
                [FindPackageShare(package), 'launch', filename])),
            launch_arguments=arguments.items(), condition=condition)

    cfg = LaunchConfiguration
    audio = {'HRI_SPEAKER_DEVICE': cfg('speaker_device'), 'HRI_SPEECH_VOICE': cfg('speech_voice')}
    return LaunchDescription([
        DeclareLaunchArgument('authorised_user', default_value=''),
        DeclareLaunchArgument('gesture_file', default_value='my_gesture_moveit.yaml',
                              description='Gesture name or YAML filename in ur5e_gesture_control/motions'),
        DeclareLaunchArgument('enable_hri', default_value='false'),
        DeclareLaunchArgument('launch_rviz', default_value='true'),
        DeclareLaunchArgument('use_fake_hardware', default_value='true'),
        DeclareLaunchArgument('execute', default_value='false'),
        DeclareLaunchArgument('activation_word', default_value='robot'),
        DeclareLaunchArgument('robot_ip', default_value='192.168.0.20'),
        DeclareLaunchArgument('start_orbbec', default_value='false'),
        DeclareLaunchArgument('image_topic', default_value=''),
        DeclareLaunchArgument('camera_index', default_value='0'),
        DeclareLaunchArgument('microphone_index', default_value='-1'),
        DeclareLaunchArgument('speaker_device', default_value='default'),
        DeclareLaunchArgument('speech_voice', default_value='en-us+f3'),
        DeclareLaunchArgument('publish_table_tf', default_value='true'),
        # Keep the driver's launch_rviz=false local to its include: otherwise
        # it can overwrite the main launch's setting used by MoveIt.
        GroupAction(scoped=True, actions=[include('ur_robot_driver', 'ur_control.launch.py', {
            'ur_type': 'ur5e', 'robot_ip': cfg('robot_ip'),
            'use_fake_hardware': cfg('use_fake_hardware'), 'launch_rviz': 'false'})]),
        include('ur_moveit_config', 'ur_moveit.launch.py', {'ur_type': 'ur5e', 'launch_rviz': cfg('launch_rviz')}),
        OpaqueFunction(function=gesture_launch),
        GroupAction(condition=IfCondition(cfg('enable_hri')), actions=[
        include('orbbec_camera', 'gemini2.launch.py', {}, IfCondition(cfg('start_orbbec'))),
        Node(package='social_robot_hri', executable='voice_node', output='screen',
             parameters=[{'microphone_index': ParameterValue(cfg('microphone_index'), value_type=int)}]),
        Node(package='social_robot_hri', executable='voice_interpreter_node', output='screen',
             parameters=[{'activation_word': ParameterValue(cfg('activation_word'), value_type=str),
                          'output_topic': '/social_behavior/request', 'speech_feedback': True}]),
        Node(package='social_robot_hri', executable='face_verification_node', output='screen', additional_env=audio,
             on_exit=[EmitEvent(event=Shutdown(reason='Face and voice session ended'))],
             parameters=[{'authorised_user': ParameterValue(cfg('authorised_user'), value_type=str),
                          'camera_index': ParameterValue(cfg('camera_index'), value_type=int),
                          'image_topic': ParameterValue(cfg('image_topic'), value_type=str)}]),
        ]),
    ])
