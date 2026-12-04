import math

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState
from nav_msgs.msg import Odometry
from std_msgs.msg import Bool


class FakeRobot(Node):
    def __init__(self):
        super().__init__('fake_robot')

        # --- Paramètres ---
        self.declare_parameter('discharge_rate', 1.0)    # % perdu par seconde
        self.declare_parameter('initial_level', 100.0)   # % au démarrage

        # --- Batterie : 1 Hz ---
        self.level = self.get_parameter('initial_level').value
        self.battery_pub = self.create_publisher(BatteryState, '/robot/battery', 10)
        self.battery_timer = self.create_timer(1.0, self.publish_battery)

        # --- Odométrie : 10 Hz ---
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0          # cap en radians
        self.v = 0.5              # vitesse d'avance (m/s)
        self.omega = 0.2          # vitesse de rotation (rad/s)
        self.odom_dt = 0.1
        self.odom_pub = self.create_publisher(Odometry, '/robot/odom', 10)
        self.odom_timer = self.create_timer(self.odom_dt, self.publish_odom)

        # --- Commande d'arrêt reçue depuis la page ---
        self.stopped = False
        self.stop_sub = self.create_subscription(Bool, '/robot/stop', self.stop_callback, 10)

        self.get_logger().info('fake_robot démarré : /robot/battery (1 Hz), /robot/odom (10 Hz), écoute /robot/stop')

    # ---------- Batterie ----------
    def publish_battery(self):
        msg = BatteryState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'battery'
        msg.percentage = self.level / 100.0             # ROS attend 0.0–1.0
        msg.voltage = 10.5 + 2.1 * (self.level / 100)   # batterie 3S : 10,5 V à 12,6 V
        msg.present = True
        msg.power_supply_status = BatteryState.POWER_SUPPLY_STATUS_DISCHARGING
        msg.power_supply_technology = BatteryState.POWER_SUPPLY_TECHNOLOGY_LIPO

        self.battery_pub.publish(msg)
        self.get_logger().info(f'Batterie : {self.level:.1f} %  ({msg.voltage:.2f} V)')

        self.level -= self.get_parameter('discharge_rate').value
        if self.level <= 0.0:
            self.get_logger().warn('Batterie vide : on simule une recharge complète')
            self.level = 100.0

    # ---------- Odométrie ----------
    def publish_odom(self):
        # À l'arrêt, les vitesses sont nulles
        v = 0.0 if self.stopped else self.v
        omega = 0.0 if self.stopped else self.omega

        # Intégration du mouvement
        self.x += v * math.cos(self.theta) * self.odom_dt
        self.y += v * math.sin(self.theta) * self.odom_dt
        self.theta += omega * self.odom_dt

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

        # Vitesse réelle (0 à l'arrêt), exprimée dans le repère du robot
        msg.twist.twist.linear.x = v
        msg.twist.twist.angular.z = omega

        self.odom_pub.publish(msg)

    # ---------- Commande d'arrêt ----------
    def stop_callback(self, msg):
        if msg.data and not self.stopped:
            self.get_logger().warn("ARRÊT demandé : le robot s'immobilise")
        elif not msg.data and self.stopped:
            self.get_logger().info('REPRISE demandée : le robot repart')
        self.stopped = msg.data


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