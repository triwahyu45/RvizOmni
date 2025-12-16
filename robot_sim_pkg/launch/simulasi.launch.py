import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    pkg_path = get_package_share_directory('robot_sim_pkg')
    urdf_file = os.path.join(pkg_path, 'urdf', 'robot_omni.urdf')

    # Baca isi file URDF
    with open(urdf_file, 'r') as infp:
        robot_desc = infp.read()

    return LaunchDescription([
        # 1. Robot State Publisher (PENTING: Mengurus URDF & TF Roda)
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{'robot_description': robot_desc}],
            arguments=[urdf_file]
        ),

        # 2. Joy Node
        Node(
            package='joy',
            executable='joy_node',
            name='joy_node'
        ),

        # 3. Driver Node Python Kamu
        Node(
            package='robot_sim_pkg',
            executable='rviz_publisher',
            name='omni_driver'
        ),

        # 4. RViz2
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', os.path.join(pkg_path, 'config', 'omni.rviz')] 
            # (Opsional: Nanti kita save config biar gak setting ulang)
        )
    ])