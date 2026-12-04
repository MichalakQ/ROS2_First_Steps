import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, LogInfo
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # --- Arguments modifiables en ligne de commande ---
    discharge_rate = LaunchConfiguration('discharge_rate')
    web_dir = LaunchConfiguration('web_dir')

    declare_discharge = DeclareLaunchArgument(
        'discharge_rate', default_value='1.0',
        description='Pourcentage de batterie perdu par seconde')

    declare_web_dir = DeclareLaunchArgument(
        'web_dir', default_value=os.path.expanduser('~/ros2_ws/src/web'),
        description='Dossier qui contient index.html')

    # --- 1. Le faux robot ---
    fake_robot = Node(
        package='fake_robot',
        executable='fake_robot',
        name='fake_robot',
        output='screen',
        parameters=[{'discharge_rate': discharge_rate}],
    )

    # --- 2. Le monitor ---
    monitor = Node(
        package='fake_robot',
        executable='monitor',
        name='monitor',
        output='screen',
    )

    # --- 3. rosbridge : on réutilise son propre fichier launch ---
    rosbridge = IncludeLaunchDescription(
        AnyLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('rosbridge_server'),
                'launch', 'rosbridge_websocket_launch.xml'
            ])
        )
    )

    # --- 4. Le serveur web (ce n'est pas un nœud ROS, donc ExecuteProcess) ---
    web_server = ExecuteProcess(
        cmd=['python3', '-m', 'http.server', '8000'],
        cwd=web_dir,
        output='screen',
    )

    return LaunchDescription([
        declare_discharge,
        declare_web_dir,
        fake_robot,
        monitor,
        rosbridge,
        web_server,
        LogInfo(msg='Tout est lancé : ouvre http://localhost:8000'),
    ])
