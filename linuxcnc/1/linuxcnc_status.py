#!/usr/bin/env python3
import linuxcnc
import time

# 创建 LinuxCNC 控制和状态对象
cnc = linuxcnc.command()
stat = linuxcnc.stat()

print("🔧 启动机床状态监控，按 Ctrl+C 退出\n")

try:
    while True:
        stat.poll()  # 更新状态

        estop_status = "触发" if stat.estop else "解除"
        enabled_status = "已使能" if stat.enabled else "未使能"
        homed_status = ["已归零" if h else "未归零" for h in stat.homed[:3]]
        position = stat.actual_position[:3]

        print(f"急停: {estop_status} | 使能: {enabled_status} | 归零状态: {homed_status} | 当前位置 X,Y,Z: {position}", end="\r")

        # 如果机床未使能或未归零，提示原因
        if stat.estop:
            print("⚠️ 机床急停触发，请解除急停！                 ", end="\r")
        elif not stat.enabled:
            print("⚠️ 机床未使能，请在面板或 GUI 上按 Enable！", end="\r")
        elif not all(stat.homed[:3]):
            print("⚠️ 有轴未归零，请先 Home 轴！                 ", end="\r")

        time.sleep(0.5)

except KeyboardInterrupt:
    print("\n🛑 状态监控结束")
