# #!/usr/bin/env python3
# import linuxcnc
# import time

# # 创建 LinuxCNC 控制和状态对象
# cnc = linuxcnc.command()
# stat = linuxcnc.stat()

# # 1️⃣ 解除急停并使能
# print("🔧 检查机床状态...")
# stat.poll()
# if stat.estop:
#     print("⚠️ 机床急停中，解除急停...")
#     cnc.state(linuxcnc.STATE_ESTOP_RESET)
#     time.sleep(0.5)

# if not stat.enabled:
#     print("⚡ 使能机床...")
#     cnc.state(linuxcnc.STATE_ON)
#     time.sleep(0.5)

# # 2️⃣ 归零所有轴
# for axis in range(3):  # X, Y, Z
#     stat.poll()
#     if not stat.homed[axis]:
#         print(f"🏁 开始归零轴 {axis}...")
#         cnc.home(axis)
#         time.sleep(2)
#         stat.poll()
#         print(f"✅ 轴 {axis} 已归零")

# # 3️⃣ 切换到 Joint 模式 (1 = Joint)
# print("🔄 切换到 Joint 模式...")
# cnc.mode(1)  # 这里直接用 1
# time.sleep(0.2)

# # 4️⃣ 检查归零和使能状态
# stat.poll()
# if not stat.enabled or not all(stat.homed[:3]):
#     raise RuntimeError("⚠️ 请检查机床状态：急停/使能/归零")

# # 5️⃣ 移动 X 轴
# x_delta = 50  # mm
# jog_speed = 100  # mm/min
# print(f"▶️ 移动 X 轴 +{x_delta}mm")
# cnc.jog(linuxcnc.JOG_INCREMENT, 0, jog_speed, x_delta, False)
# time.sleep(2)
# stat.poll()
# print(f"当前位置: {stat.actual_position[:3]}")  # 只显示 XYZ

# # 6️⃣ 循环 jog X 轴示例
# for i in range(3):
#     print(f"🔄 循环移动 X 轴 +20mm")
#     cnc.jog(linuxcnc.JOG_INCREMENT, 0, jog_speed, 20, False)
#     time.sleep(2)
#     stat.poll()
#     print(f"当前位置: {stat.actual_position[:3]}")  # 只显示 XYZ

# print("🎉 脚本执行完成！")



#!/usr/bin/env python3
import linuxcnc
import time

# 创建 LinuxCNC 控制和状态对象
cnc = linuxcnc.command()
stat = linuxcnc.stat()

# 1️⃣ 解除急停并使能
print("🔧 检查机床状态...")
stat.poll()
if stat.estop:
    print("⚠️ 机床急停中，解除急停...")
    cnc.state(linuxcnc.STATE_ESTOP_RESET)
    time.sleep(0.5)

if not stat.enabled:
    print("⚡ 使能机床...")
    cnc.state(linuxcnc.STATE_ON)
    time.sleep(0.5)

# 2️⃣ 归零所有轴
for axis in range(3):  # X, Y, Z
    stat.poll()
    if not stat.homed[axis]:
        print(f"🏁 开始归零轴 {axis}...")
        cnc.home(axis)
        time.sleep(2)
        stat.poll()
        print(f"✅ 轴 {axis} 已归零")

# 3️⃣ 切换到 Joint 模式 (1 = Joint)
print("🔄 切换到 Joint 模式...")
cnc.mode(1)
time.sleep(0.2)

# 4️⃣ 检查归零和使能状态
stat.poll()
if not stat.enabled or not all(stat.homed[:3]):
    raise RuntimeError("⚠️ 请检查机床状态：急停/使能/归零")

# 5️⃣ 定义增量 jog 函数
def jog_axis(axis, delta_mm, speed_mm_per_min):
    """对指定轴进行增量 jog"""
    cnc.jog(linuxcnc.JOG_INCREMENT, axis, speed_mm_per_min, delta_mm, False)
    time.sleep(2)
    stat.poll()
    print(f"当前位置 XYZ: {stat.actual_position[:3]}")

# 6️⃣ 单轴移动示例
print("▶️ 移动 X 轴 +50mm")
jog_axis(0, 50, 100)

print("▶️ 移动 Y 轴 +30mm")
jog_axis(1, 30, 80)

print("▶️ 移动 Z 轴 -10mm")
jog_axis(2, -10, 50)

# 7️⃣ 循环 jog 示例（每轴 3 次）
for i in range(3):
    print(f"🔄 第 {i+1} 次循环移动 X 轴 +20mm")
    jog_axis(0, 20, 100)
    print(f"🔄 第 {i+1} 次循环移动 Y 轴 -15mm")
    jog_axis(1, -15, 80)
    print(f"🔄 第 {i+1} 次循环移动 Z 轴 +5mm")
    jog_axis(2, 5, 50)

print("🎉 XYZ 三轴 jog 脚本执行完成！")
