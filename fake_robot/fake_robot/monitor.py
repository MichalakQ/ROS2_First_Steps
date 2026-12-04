import rclpy
from rclpy.node import Node
from sensor_msgs.msg import BatteryState


# 1) Une classe qui hérite de Node
class Monitor(Node):
    def __init__(self):
        super().__init__('monitor')

        # 2) create_subscription : type du message, topic, callback, taille de file
        self.subscription = self.create_subscription(
            BatteryState,
            '/robot/battery',
            self.battery_callback,
            10
        )

        self.get_logger().info('monitor démarré : écoute de /robot/battery')

    # 3) La fonction callback, appelée à chaque message reçu
    def battery_callback(self, msg):
        percentage = msg.percentage * 100.0   # BatteryState donne une valeur entre 0.0 et 1.0

        if percentage < 20.0:
            self.get_logger().warn(f'Batterie faible : {percentage:.1f} %')
        else:
            self.get_logger().info(f'Batterie : {percentage:.1f} %')


def main(args=None):
    rclpy.init(args=args)
    node = Monitor()
    try:
        # 4) rclpy.spin : garde le nœud en vie et déclenche le callback
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
