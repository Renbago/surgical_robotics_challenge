#!/usr/bin/env python3
"""
Multi-Robot CRTK Data Recorder
Records data from multiple robots simultaneously (PSM1, PSM2, ECM)

Usage Examples:
    # Record all robots
    python3 record_data.py --output full_scene --format json
    
    # Record only PSMs
    python3 record_data.py --robots psm1 psm2 --output psm_only
    
    # Record ECM and PSM1
    python3 record_data.py --robots ecm psm1 --output cam_and_psm1
    
    # Press Ctrl+C to stop and save

Robot Types:
    - psm1: Patient Side Manipulator 1 (right surgical arm)
    - psm2: Patient Side Manipulator 2 (left surgical arm)
    - ecm:  Endoscopic Camera Manipulator (camera)

Author: Surgical Robotics Challenge
"""


from geometry_msgs.msg import PoseStamped
from sensor_msgs.msg import JointState
import rospy
import json
import signal
import sys
from datetime import datetime


class MultiRobotRecorder:
    def __init__(self, robot_names=None, output_file="recording", file_format="json"):
        if robot_names is None:
            robot_names = ['psm1', 'psm2', 'ecm']

        self.robot_names = robot_names
        self.output_file = output_file
        self.file_format = file_format
        self.recording = False
        self.start_time = None

        # Data storage
        self.data = {}
        for robot in robot_names:
            self.data[robot] = {
                'measured_js': [],
                'measured_cp': []
            }

        # Setup subscribers
        namespace = "/CRTK/"
        for robot in robot_names:
            rospy.Subscriber(
                namespace + robot + "/measured_js",
                JointState,
                lambda msg, r=robot: self.measured_js_cb(msg, r),
                queue_size=1
            )
            rospy.Subscriber(
                namespace + robot + "/measured_cp",
                PoseStamped,
                lambda msg, r=robot: self.measured_cp_cb(msg, r),
                queue_size=1
            )

        print(f"\nRecording {len(robot_names)} robots: {', '.join(robot_names)}")

    def measured_js_cb(self, msg, robot_name):
        if not self.recording:
            return

        timestamp = (rospy.Time.now() - self.start_time).to_sec()
        self.data[robot_name]['measured_js'].append({
            'time': round(timestamp, 4),
            'positions': [round(p, 6) for p in msg.position],
            'velocities': [round(v, 6) for v in msg.velocity] if msg.velocity else [],
            'efforts': [round(e, 6) for e in msg.effort] if msg.effort else []
        })

    def measured_cp_cb(self, msg, robot_name):
        if not self.recording:
            return

        timestamp = (rospy.Time.now() - self.start_time).to_sec()
        self.data[robot_name]['measured_cp'].append({
            'time': round(timestamp, 4),
            'position': {
                'x': round(msg.pose.position.x, 6),
                'y': round(msg.pose.position.y, 6),
                'z': round(msg.pose.position.z, 6)
            },
            'orientation': {
                'x': round(msg.pose.orientation.x, 6),
                'y': round(msg.pose.orientation.y, 6),
                'z': round(msg.pose.orientation.z, 6),
                'w': round(msg.pose.orientation.w, 6)
            }
        })

    def start_recording(self):
        self.recording = True
        self.start_time = rospy.Time.now()
        print(f"\n{'='*60}")
        print(f"Recording Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Output: {self.output_file}.{self.file_format}")
        print(f"Press Ctrl+C to stop")
        print(f"{'='*60}\n")

    def stop_recording(self):
        self.recording = False

        print(f"\n{'='*60}")
        print(f"Recording Stopped")
        print(f"{'='*60}")

        total = 0
        for robot, robot_data in self.data.items():
            robot_total = sum(len(v) for v in robot_data.values())
            total += robot_total
            print(f"{robot.upper()}: {robot_total} messages")

        print(f"Total: {total} messages")

        if total > 0:
            self.save()
        else:
            print("\nNo data recorded!")

        print(f"{'='*60}\n")

    def save(self):
        output = {
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'robots': self.robot_names
            },
            'data': self.data
        }

        filepath = f"{self.output_file}.{self.file_format}"

        if self.file_format == 'json':
            with open(filepath, 'w') as f:
                json.dump(output, f, indent=2)
        else:  # txt
            with open(filepath, 'w') as f:
                f.write(f"Multi-Robot Recording\n")
                f.write(f"{'='*60}\n")
                f.write(f"Timestamp: {output['metadata']['timestamp']}\n")
                f.write(f"Robots: {', '.join(output['metadata']['robots'])}\n\n")

                for robot, robot_data in self.data.items():
                    f.write(f"\n{robot.upper()}\n{'='*60}\n")
                    for topic, records in robot_data.items():
                        f.write(f"\n{topic} ({len(records)} messages):\n")
                        for record in records[:50]:
                            f.write(f"{record}\n")
                        if len(records) > 50:
                            f.write(f"... +{len(records) - 50} more\n")


# Global recorder for signal handler
recorder = None

def signal_handler(sig, frame):
    global recorder
    print("\n\nCtrl+C detected!")
    if recorder:
        recorder.stop_recording()
    sys.exit(0)


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description='Record multiple robots',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
%(prog)s --output full_scene
%(prog)s --robots psm1 psm2 --output psm_only
%(prog)s --robots ecm --output camera
        """
    )
    parser.add_argument('--robots', nargs='+',
                        choices=['psm1', 'psm2', 'ecm'],
                        default=['psm1', 'psm2', 'ecm'],
                        help='Robots to record (default: all)')
    parser.add_argument('--output', default='recording',
                        help='Output filename')
    parser.add_argument('--format', choices=['json', 'txt'], default='json',
                        help='Format (default: json)')

    args = parser.parse_args()

    global recorder
    rospy.init_node("multi_robot_recorder", anonymous=True)
    recorder = MultiRobotRecorder(args.robots, args.output, args.format)

    # Register signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)

    print("Starting in 2 seconds...")
    rospy.sleep(2.0)
    recorder.start_recording()

    # Keep running
    rospy.spin()


if __name__ == '__main__':
    main()
