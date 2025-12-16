import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from sensor_msgs.msg import Joy, JointState
from tf2_ros import TransformBroadcaster
import math

# === FUNGSI BANTUAN MATEMATIKA (EULER TO QUATERNION) ===
def get_quaternion_from_euler(roll, pitch, yaw):
    """
    Mengubah sudut Euler (Radians) menjadi Quaternion (x,y,z,w)
    Agar robot bisa muter di visualisasi TF.
    """
    qx = math.sin(roll/2) * math.cos(pitch/2) * math.cos(yaw/2) - math.cos(roll/2) * math.sin(pitch/2) * math.sin(yaw/2)
    qy = math.cos(roll/2) * math.sin(pitch/2) * math.cos(yaw/2) + math.sin(roll/2) * math.cos(pitch/2) * math.sin(yaw/2)
    qz = math.cos(roll/2) * math.cos(pitch/2) * math.sin(yaw/2) - math.sin(roll/2) * math.sin(pitch/2) * math.cos(yaw/2)
    qw = math.cos(roll/2) * math.cos(pitch/2) * math.cos(yaw/2) + math.sin(roll/2) * math.sin(pitch/2) * math.sin(yaw/2)
    return [qx, qy, qz, qw]

class RvizPublisher(Node):
    def __init__(self):
        super().__init__('rviz_publisher_node')
        
        self.tf_broadcaster = TransformBroadcaster(self)
        self.joint_pub = self.create_publisher(JointState, 'joint_states', 10)
        self.subscription = self.create_subscription(Joy, 'joy', self.joy_callback, 10)
        
        self.timer = self.create_timer(0.03, self.update_robot)
        
        # Posisi Robot
        self.x = 0.0
        self.y = 0.0
        self.th = 0.0  # Theta (Sudut Hadap Robot)
        
        # Kecepatan Input
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.vel_z = 0.0 # Kecepatan Putar
        
        self.wheel_positions = [0.0, 0.0, 0.0, 0.0]

    def joy_callback(self, msg):
        scale = 0.05
        rot_scale = 0.05 

        # 1. GERAK LINEAR (Sudah Fix)
        self.vel_x = -msg.axes[0] * scale 
        self.vel_y = msg.axes[1] * scale
        
        # 2. ROTASI (L2 & R2)
        # Axis 2 = L2, Axis 5 = R2
        raw_l2 = msg.axes[5]
        raw_r2 = msg.axes[4]
        
        # --- PENGAMAN NILAI AWAL (BUG FIX) ---
        # Kadang controller nilai awalnya 0.0 (padahal harusnya 1.0 pas dilepas).
        # Kita paksa kalau 0.0 dianggap dilepas.
        if raw_l2 == 0.0:
            l2_val = 0.0
        else:
            l2_val = (1.0 - raw_l2) / 2.0 # Ubah range 1..-1 jadi 0..1

        if raw_r2 == 0.0:
            r2_val = 0.0
        else:
            r2_val = (1.0 - raw_r2) / 2.0

        # --- FIX ARAH ROTASI ---
        # User bilang: L2 malah ke Kanan (berarti L2 bikin nilai minus).
        # Target: L2 = Putar Kiri (+), R2 = Putar Kanan (-)
        
        # Rumus Baru: (L2 - R2)
        # Jika L2 tekan (1), R2 lepas (0) -> Hasil +1 (Putar Kiri/CCW)
        # Jika R2 tekan (1), L2 lepas (0) -> Hasil -1 (Putar Kanan/CW)
        
        self.vel_z = (l2_val - r2_val) * rot_scale

    def update_robot(self):
        current_time = self.get_clock().now().to_msg()
        
        # 1. Update Posisi & Rotasi Global (ODOMETRY)
        # Posisi di Map tetap ditambah sesuai input Joystick (karena ini Headless Mode)
        # Joystick Atas = Robot Geser ke Atas di Map (tak peduli hadap mana)
        self.x += self.vel_x
        self.y += self.vel_y
        self.th += self.vel_z 
        
        # 2. Broadcast TF (Agar Visual Robot Bergerak di Map)
        t = TransformStamped()
        t.header.stamp = current_time
        t.header.frame_id = 'map'
        t.child_frame_id = 'base_link'
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.translation.z = 0.0
        
        q = get_quaternion_from_euler(0, 0, self.th)
        t.transform.rotation.x = q[0]
        t.transform.rotation.y = q[1]
        t.transform.rotation.z = q[2]
        t.transform.rotation.w = q[3]
        
        self.tf_broadcaster.sendTransform(t)
        
        # 3. KONVERSI GLOBAL KE LOKAL (HEADLESS MODE)
        # Kita butuh kecepatan relatif terhadap badan robot untuk menggerakkan roda.
        # Rumus Matriks Rotasi 2D:
        # local_x = vel_x * cos(th) + vel_y * sin(th)
        # local_y = -vel_x * sin(th) + vel_y * cos(th)
        
        cos_th = math.cos(self.th)
        sin_th = math.sin(self.th)
        
        # Kecepatan Lokal (Relatif terhadap Hidung Robot)
        local_x = (self.vel_x * cos_th) + (self.vel_y * sin_th)
        local_y = (-self.vel_x * sin_th) + (self.vel_y * cos_th)
        
        # 4. KINEMATIKA RODA (Gunakan local_x & local_y)
        w_scale = 5.0 
        
        # Masukkan local_x/y ke rumus roda yang sudah FIX kemarin
        # (Rotasi vel_z tetap langsung dimasukkan)
        
        base_w1 = local_x - local_y 
        base_w2 = local_x + local_y
        base_w3 = local_y - local_x  
        base_w4 = -local_x - local_y
        
        # Tambah Rotasi (vel_z)
        v_w1 = base_w1 - self.vel_z
        v_w2 = base_w2 - self.vel_z
        v_w3 = base_w3 - self.vel_z
        v_w4 = base_w4 - self.vel_z
        
        self.wheel_positions[0] += v_w1 * w_scale
        self.wheel_positions[1] += v_w2 * w_scale
        self.wheel_positions[2] += v_w3 * w_scale
        self.wheel_positions[3] += v_w4 * w_scale

        joint_msg = JointState()
        joint_msg.header.stamp = current_time
        joint_msg.name = ['joint_wheel_1', 'joint_wheel_2', 'joint_wheel_3', 'joint_wheel_4']
        joint_msg.position = self.wheel_positions
        
        self.joint_pub.publish(joint_msg)

def main(args=None):
    rclpy.init(args=args)
    node = RvizPublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()