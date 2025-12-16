from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'joy_rviz_sim'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),

        ('share/' + package_name, ['package.xml']),

        # launch files
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.py')),

        # urdf files
        (os.path.join('share', package_name, 'urdf'),
            glob('urdf/*.urdf')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='triwahyu45',
    maintainer_email='triwahyu45@todo.todo',
    description='RViz simulation using joystick and cmd_vel',
    license='Apache License 2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'cmdvel_to_tf = joy_rviz_sim.cmdvel_to_tf:main',
        ],
    },
)
