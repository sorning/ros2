# import linuxcnc
# import time

# cnc = linuxcnc.command()
# stat = linuxcnc.stat()

# # 解除急停并尝试使能
# cnc.state(linuxcnc.STATE_ESTOP_RESET)
# time.sleep(0.2)
# cnc.state(linuxcnc.STATE_ON)
# time.sleep(0.2)

# stat.poll()
# if not stat.enabled:
#     raise RuntimeError("⚠️ 机床未使能，请先在面板/GUI上按 Enable 并确保伺服上电！")

# # 切换模式
# cnc.mode(linuxcnc.MODE_MANUAL)
# time.sleep(0.2)

# # 检查归零状态
# for axis in range(3):
#     if not stat.homed[axis]:
#         raise RuntimeError(f"⚠️ 轴 {axis} 未归零，请先 Home")

# # jog X 轴
# x_delta = 50
# cnc.jog(linuxcnc.JOG_INCREMENT, 0, 50, x_delta, False)



#!/usr/bin/env python3
import linuxcnc
import time
import sys

# ==========================
# 安全配置
# ==========================
JOG_DELTA = 10      # 每次 jog 距离 (mm)
JOG_RATE  = 50      # jog 速度 (mm/min)
LOOP_TIMES = 5      # 循环 jog 次数
AXIS_COUNT = 3      # 控制的轴数量 (X,Y,Z)

# ==========================
# 创建控制和状态对象
# ==========================
cnc = linuxcnc.command()
stat = linuxcnc.stat()

# ==========================
# 检查急停和使能状态
# ==========================
stat.poll()
if stat.estop:
    print("⚠️ 机床急停已触发，请解除急停！")
    sys.exit(1)

# 尝试软件使能
cnc.state(linuxcnc.STATE_ESTOP_RESET)
time.sleep(0.2)
cnc.state(linuxcnc.STATE_ON)
time.sleep(0.2)
stat.poll()
if not stat.enabled:
    print("⚠️ 机床未使能，请确认驱动上电并按 Enable！")
    sys.exit(1)

print("✅ 机床已使能，可以安全 jog")

# ==========================
# 检查归零状态
# ==========================
for axis in range(AXIS_COUNT):
    if not stat.homed[axis]:
        print(f"⚠️ 轴 {axis} 未归零，请先 Home")
        sys.exit(1)

print("✅ 所有轴已归零")

# ==========================
# 切换手动模式
# ==========================
cnc.mode(linuxcnc.MODE_MANUAL)
time.sleep(0.2)

# ==========================
# 打印当前位置
# ==========================
stat.poll()
print("当前位置 X,Y,Z:", stat.actual_position[:AXIS_COUNT])

# ==========================
# jog X 轴示例
# ==========================
for i in range(LOOP_TIMES):
    print(f"循环 {i+1}: 移动 X 轴 +{JOG_DELTA} mm")
    cnc.jog(linuxcnc.JOG_INCREMENT, 0, JOG_RATE, JOG_DELTA, False)
    time.sleep(2)  # 等待运动完成
    stat.poll()
    print(f"当前位置 X,Y,Z: {stat.actual_position[:AXIS_COUNT]}")

print("✅ 循环 jog 完成")
