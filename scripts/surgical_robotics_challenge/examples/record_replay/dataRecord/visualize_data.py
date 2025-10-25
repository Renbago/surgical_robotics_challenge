#!/usr/bin/env python3
"""
Usage:
    python3 visualize_data.py recording.json --all
    python3 visualize_data.py recording.json --all --show
    python3 visualize_data.py recording.json --robot psm1
    python3 visualize_data.py recording.json --joints
    python3 visualize_data.py recording.json --cartesian
"""  
import json
import argparse
import sys

# Parse args first to decide backend
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--show', action='store_true')
args, remaining = parser.parse_known_args()

# Set backend based on --show flag
import matplotlib
if not args.show:
    matplotlib.use('Agg')  # Non-interactive (fast)
# else: use default interactive backend

import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import numpy as np


def print_statistics(data):
    """Print recording statistics"""
    print(f"\n{'='*60}")
    print(f"Recording Statistics")
    print(f"{'='*60}")
    print(f"Timestamp: {data['metadata']['timestamp']}")
    print(f"Robots: {', '.join(data['metadata']['robots'])}")
    print(f"\nMessage Counts:")

    total = 0
    for robot, robot_data in data['data'].items():
        robot_total = sum(len(v) for v in robot_data.values())
        total += robot_total
        print(f"\n  {robot.upper()}:")
        for topic, msgs in robot_data.items():
            print(f"    {topic}: {len(msgs)} messages")

    print(f"\nTotal Messages: {total}")
    print(f"{'='*60}\n")


def plot_all_in_one(data, show_plot=False):
    """Plot everything in a single comprehensive figure"""

    robots = list(data['data'].keys())
    num_robots = len(robots)

    print("Generating plots...")

    # Create large figure
    fig = plt.figure(figsize=(20, 5*num_robots))
    fig.suptitle("Multi-Robot Data Visualization", fontsize=16, y=0.995)

    colors = {'psm1': 'blue', 'psm2': 'red', 'ecm': 'green'}
    joint_colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']

    for idx, robot in enumerate(robots):
        robot_data = data['data'][robot]
        color = colors.get(robot, 'black')

        print(f"  Processing {robot.upper()}...")

        # Joint positions
        measured_js = robot_data['measured_js']
        if measured_js:
            ax_joints = plt.subplot(num_robots, 4, idx*4 + 1)
            times = [d['time'] for d in measured_js]
            positions = np.array([d['positions'] for d in measured_js])

            for i in range(min(6, positions.shape[1])):
                ax_joints.plot(times, positions[:, i],
                            color=joint_colors[i % len(joint_colors)],
                            linewidth=2, alpha=0.8, label=f'J{i+1}')

            ax_joints.set_title(f'{robot.upper()} - Joints', fontweight='bold', fontsize=10)
            ax_joints.set_xlabel('Time (s)')
            ax_joints.set_ylabel('Position')
            ax_joints.legend(loc='best', fontsize=8, ncol=2)
            ax_joints.grid(True, alpha=0.3)

        # Cartesian data
        measured_cp = robot_data['measured_cp']
        if measured_cp:
            pos_x = [d['position']['x'] for d in measured_cp]
            pos_y = [d['position']['y'] for d in measured_cp]
            pos_z = [d['position']['z'] for d in measured_cp]

            # 3D trajectory
            ax_3d = plt.subplot(num_robots, 4, idx*4 + 2, projection='3d')
            ax_3d.plot(pos_x, pos_y, pos_z, color=color, linewidth=2)
            ax_3d.scatter(pos_x[0], pos_y[0], pos_z[0], c='green', s=100, marker='o')
            ax_3d.scatter(pos_x[-1], pos_y[-1], pos_z[-1], c='red', s=100, marker='x')
            ax_3d.set_title(f'{robot.upper()} - 3D', fontweight='bold', fontsize=10)
            ax_3d.set_xlabel('X', fontsize=8)
            ax_3d.set_ylabel('Y', fontsize=8)
            ax_3d.set_zlabel('Z', fontsize=8)

            # XY plane
            ax_xy = plt.subplot(num_robots, 4, idx*4 + 3)
            ax_xy.plot(pos_x, pos_y, color=color, linewidth=2)
            ax_xy.scatter(pos_x[0], pos_y[0], c='green', s=80, marker='o', label='Start')
            ax_xy.scatter(pos_x[-1], pos_y[-1], c='red', s=80, marker='x', label='End')
            ax_xy.set_title(f'{robot.upper()} - XY Plane', fontweight='bold', fontsize=10)
            ax_xy.set_xlabel('X (m)')
            ax_xy.set_ylabel('Y (m)')
            ax_xy.grid(True, alpha=0.3)
            ax_xy.axis('equal')
            ax_xy.legend(fontsize=8)

            # XZ plane
            ax_xz = plt.subplot(num_robots, 4, idx*4 + 4)
            ax_xz.plot(pos_x, pos_z, color=color, linewidth=2)
            ax_xz.scatter(pos_x[0], pos_z[0], c='green', s=80, marker='o')
            ax_xz.scatter(pos_x[-1], pos_z[-1], c='red', s=80, marker='x')
            ax_xz.set_title(f'{robot.upper()} - XZ Plane', fontweight='bold', fontsize=10)
            ax_xz.set_xlabel('X (m)')
            ax_xz.set_ylabel('Z (m)')
            ax_xz.grid(True, alpha=0.3)
            ax_xz.axis('equal')

    plt.tight_layout()

    filename = 'all_robots_comprehensive.png'
    print(f"\nSaving to {filename}...")
    plt.savefig(filename, dpi=150, bbox_inches='tight')
    print(f"✓ Saved: {filename}")

    if show_plot:
        print("\nOpening interactive window...")
        print("  (Close window to continue)")
        plt.show()

    plt.close()


def plot_comparison_3d(data, show_plot=False):
    """Plot all robots in same 3D space"""
    print("Generating 3D comparison...")

    fig = plt.figure(figsize=(14, 10))
    ax = fig.add_subplot(111, projection='3d')

    colors = {'psm1': 'blue', 'psm2': 'red', 'ecm': 'green'}

    for robot, robot_data in data['data'].items():
        measured_cp = robot_data['measured_cp']
        if measured_cp:
            pos_x = [d['position']['x'] for d in measured_cp]
            pos_y = [d['position']['y'] for d in measured_cp]
            pos_z = [d['position']['z'] for d in measured_cp]

            color = colors.get(robot, 'black')
            ax.plot(pos_x, pos_y, pos_z, linewidth=3, color=color, label=robot.upper())
            ax.scatter(pos_x[0], pos_y[0], pos_z[0], c=color, s=150, alpha=0.5, marker='o')
            ax.scatter(pos_x[-1], pos_y[-1], pos_z[-1], c=color, s=150, marker='x')

    ax.set_xlabel('X (m)', fontsize=12)
    ax.set_ylabel('Y (m)', fontsize=12)
    ax.set_zlabel('Z (m)', fontsize=12)
    ax.set_title('All Robots - 3D Trajectories Comparison', fontsize=16)
    ax.legend(fontsize=12)

    plt.tight_layout()

    filename = 'all_robots_comparison_3d.png'
    plt.savefig(filename, dpi=150)
    print(f"✓ Saved: {filename}")

    if show_plot:
        print("\nOpening interactive window...")
        plt.show()

    plt.close()


def main():
    parser = argparse.ArgumentParser(
        description='Multi-robot data visualizer',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
%(prog)s recording.json --all              # Save to PNG (fast)
%(prog)s recording.json --all --show       # Save + display window
%(prog)s recording.json --compare          # 3D comparison

Docker Usage:
Without --show: Fast PNG generation
With --show: Requires X11 forwarding (slower)
        """
    )
    parser.add_argument('file', help='JSON file to visualize')
    parser.add_argument('--all', action='store_true',
                        help='Generate comprehensive view')
    parser.add_argument('--compare', action='store_true',
                        help='Generate 3D comparison')
    parser.add_argument('--show', action='store_true',
                        help='Display plots interactively')

    args = parser.parse_args()

    # Load data
    print(f"Loading {args.file}...")
    with open(args.file, 'r') as f:
        data = json.load(f)

    print_statistics(data)

    if args.all:
        plot_all_in_one(data, show_plot=args.show)
    elif args.compare:
        plot_comparison_3d(data, show_plot=args.show)
    else:
        print("\nUsage:")
        print("  --all      : Generate all plots")
        print("  --compare  : Generate 3D comparison")
        print("  --show     : Display interactively")
        print("\nExample: python3 visualize_multi_robot.py recording.json --all")


if __name__ == '__main__':
    main()
