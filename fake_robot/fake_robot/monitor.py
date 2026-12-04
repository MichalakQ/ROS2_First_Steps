import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState
from std_msgs.msg import String


class Monitor(Node):
    def __init__(self):
        super().__init__('monitor')

        # Subscriber : écoute la batterie
        self.subscription = self.create_subscription(
            BatteryState, '/robot/battery', self.battery_callback, 10)

        # Publisher : envoie les alertes
        self.alert_pub = self.create_publisher(String, '/robot/alert', 10)

        # État mémorisé, pour ne publier une alerte qu'au changement
        self.battery_low = False

        self.get_logger().info('monitor démarré : écoute /robot/battery, publie /robot/alert')

    def battery_callback(self, msg):
        percentage = msg.percentage * 100.0   # 0.0–1.0, converti en 0–100

        if percentage < 20.0:
            self.get_logger().warn(f'Batterie faible : {percentage:.1f} %')
        else:
            self.get_logger().info(f'Batterie : {percentage:.1f} %')

        # Passage sous 20 % : alerte
        if percentage < 20.0 and not self.battery_low:
            self.battery_low = True
            self.send_alert(f'BATTERIE FAIBLE : {percentage:.0f} %')

        # Retour au-dessus de 20 % : fin d'alerte
        elif percentage >= 20.0 and self.battery_low:
            self.battery_low = False
            self.send_alert(f'Batterie OK : {percentage:.0f} %')

    def send_alert(self, text):
        msg = String()
        msg.data = text
        self.alert_pub.publish(msg)
        self.get_logger().warn(f'Alerte publiée sur /robot/alert : {text}')


def main(args=None):
    rclpy.init(args=args)
    node = Monitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()