#!/usr/bin/env python3
import linuxcnc
import time

# 创建控制对象和状态对象
cnc = linuxcnc.command()
stat = linuxcnc.stat()

# 解除急停并使能
stat.poll()
if stat.estop:
    print("⚠️ 急停中，正在解除...")
    cnc.state(linuxcnc.STATE_ESTOP_RESET)
    time.sleep(0.5)

stat.poll()
if not stat.enabled:
    print("⚙️ 机床未使能，正在使能...")
    cnc.state(linuxcnc.STATE_ON)
    time.sleep(0.5)

# 归零所有轴
print("🏁 开始归零所有轴...")
for axis in range(3):
    cnc.home(axis)
    while True:
        stat.poll()
        if stat.homed[axis]:
            print(f"✅ 轴 {axis} 已归零")
            break
        time.sleep(0.1)

# 切换到手动模式
cnc.mode(linuxcnc.MODE_MANUAL)
time.sleep(0.2)

# Jog X 轴
x_delta = 50
jog_speed = 100
print(f"▶️ 移动 X 轴 +{x_delta}mm")
cnc.jog(linuxcnc.JOG_INCREMENT, 0, jog_speed, x_delta, True)  # 注意最后的 True
time.sleep(1)
stat.poll()
print(f"当前位置: {stat.actual_position}")

# 循环 jog
for i in range(3):
    print(f"🔄 循环移动 X 轴 +20mm")
    cnc.jog(linuxcnc.JOG_INCREMENT, 0, jog_speed, 20, True)
    time.sleep(1)
    stat.poll()
    print(f"当前位置: {stat.actual_position}")

print("🎉 脚本执行完成！")
