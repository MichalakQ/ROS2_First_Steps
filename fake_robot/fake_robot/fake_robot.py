import rclpy
import math
from rclpy.node import Node
from sensor_msgs.msg import BatteryState
from nav_msgs.msg import Odometry


class FakeRobot(Node):
    def __init__(self):
        super().__init__('fake_robot')

    
        self.declare_parameter('discharge_rate', 1.0)    # % perdu par seconde
        self.declare_parameter('initial_level', 100.0)   # % au démarrage

        self.level = self.get_parameter('initial_level').value
        self.publisher = self.create_publisher(BatteryState, '/robot/battery', 10)
        self.timer = self.create_timer(1.0, self.publish_battery)  # 1 Hz

        self.get_logger().info('fake_robot démarré : publication sur /robot/battery à 1 Hz')
                # --- Navigation ---
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0          # cap en rad.
        self.v = 0.5              # vitesse d'avance (m/s)
        self.omega = 0.2          # vitesse de rotation (rad/s) dans un cercle de 2,5 m de rayon
        self.odom_dt = 0.1        # fréquence de 10 Hz

        self.odom_pub = self.create_publisher(Odometry, '/robot/odom', 10)
        self.odom_timer = self.create_timer(self.odom_dt, self.publish_odom)

    def publish_battery(self):
        msg = BatteryState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'battery'

        msg.percentage = self.level / 100.0            # ROS attend une valeur entre 0.0 et 1.0
        msg.voltage = 10.5 + 2.1 * (self.level / 100)   # batterie 3S simulée : 10,5 V à 12,6 V
        msg.present = True
        msg.power_supply_status = BatteryState.POWER_SUPPLY_STATUS_DISCHARGING
        msg.power_supply_technology = BatteryState.POWER_SUPPLY_TECHNOLOGY_LIPO

        self.publisher.publish(msg)
        self.get_logger().info(f'Batterie : {self.level:.1f} %  ({msg.voltage:.2f} V)')

        if self.level < 20.0:
            self.get_logger().warn('Batterie faible !')

        # Décharge
        self.level -= self.get_parameter('discharge_rate').value
        if self.level <= 0.0:
            self.get_logger().warn('Batterie vide : on simule une recharge complète')
            self.level = 100.0
    def publish_odom(self):
        # Intégration du mouvement
        self.x += self.v * math.cos(self.theta) * self.odom_dt
        self.y += self.v * math.sin(self.theta) * self.odom_dt
        self.theta += self.omega * self.odom_dt

        msg = Odometry()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'odom'
        msg.child_frame_id = 'base_link'

        # Position
        msg.pose.pose.position.x = self.x
        msg.pose.pose.position.y = self.y

        # Orientation : cap θ converti en quaternion (rotation autour de z)
        msg.pose.pose.orientation.z = math.sin(self.theta / 2.0)
        msg.pose.pose.orientation.w = math.cos(self.theta / 2.0)

        # Vitesse, exprimée dans le repère du robot
        msg.twist.twist.linear.x = self.v
        msg.twist.twist.angular.z = self.omega

        self.odom_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = FakeRobot()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
