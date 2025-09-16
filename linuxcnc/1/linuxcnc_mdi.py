# # # #!/usr/bin/env python3
# # # import linuxcnc
# # # import time

# # # # 创建 LinuxCNC 控制和状态对象
# # # cnc = linuxcnc.command()
# # # stat = linuxcnc.stat()

# # # # -----------------------------
# # # # 1️⃣ 检查急停与使能状态
# # # # -----------------------------
# # # stat.poll()
# # # if stat.estop:
# # #     print("⚠️ 机床急停中，解除急停...")
# # #     cnc.state(linuxcnc.STATE_ESTOP_RESET)
# # #     time.sleep(0.5)

# # # if not stat.enabled:
# # #     print("⚡ 使能机床...")
# # #     cnc.state(linuxcnc.STATE_ON)
# # #     time.sleep(0.5)

# # # # -----------------------------
# # # # 2️⃣ 归零所有轴
# # # # -----------------------------
# # # for axis in range(3):  # X,Y,Z
# # #     stat.poll()
# # #     if not stat.homed[axis]:
# # #         print(f"🏁 开始归零轴 {axis}...")
# # #         cnc.home(axis)
# # #         time.sleep(2)
# # #         stat.poll()
# # #         print(f"✅ 轴 {axis} 已归零")

# # # # -----------------------------
# # # # 3️⃣ 使用 Manual 模式 + Jog 移动
# # # # -----------------------------
# # # print("🔄 切换到 Manual 模式...")
# # # cnc.mode(linuxcnc.MODE_MANUAL)
# # # time.sleep(0.2)

# # # # 定义移动函数
# # # def jog_axis(axis, distance_mm, speed_mm_per_min=100):
# # #     print(f"▶️ Jog 轴 {axis}, 移动 {distance_mm}mm, 速度 {speed_mm_per_min}")
# # #     cnc.jog(linuxcnc.JOG_INCREMENT, axis, speed_mm_per_min, distance_mm, False)
# # #     time.sleep(1)
# # #     stat.poll()
# # #     print(f"当前位置: {stat.actual_position[:3]}")  # 只显示 XYZ

# # # # 举例移动 X/Y/Z
# # # jog_axis(0, 50)  # X+50mm
# # # jog_axis(1, 30)  # Y+30mm
# # # jog_axis(2, 20)  # Z+20mm

# # # # -----------------------------
# # # # 4️⃣ 使用 MDI 模式执行 G-code
# # # # -----------------------------
# # # print("🔄 切换到 MDI 模式...")
# # # cnc.mode(linuxcnc.MODE_MDI)
# # # time.sleep(0.2)

# # # mdi_commands = [
# # #     "G91",         # 相对坐标
# # #     "G0 X-20 Y-10 Z-5"  # X/Y/Z 轴回退
# # # ]

# # # for cmd in mdi_commands:
# # #     print(f"▶️ MDI 执行: {cmd}")
# # #     cnc.mdi(cmd)
# # #     time.sleep(1)
# # #     stat.poll()
# # #     print(f"当前位置: {stat.actual_position[:3]}")

# # # # -----------------------------
# # # # 5️⃣ 循环 jog 示例
# # # # -----------------------------
# # # print("🔄 循环 jog X 轴 +10mm 3 次")
# # # for i in range(3):
# # #     jog_axis(0, 10)
# # #     time.sleep(0.5)

# # # print("🎉 脚本执行完成！")







# # #!/usr/bin/env python3
# # import linuxcnc
# # import time

# # cnc = linuxcnc.command()
# # stat = linuxcnc.stat()

# # # -----------------------------
# # # 1️⃣ 解除急停并使能
# # stat.poll()
# # if stat.estop:
# #     print("⚠️ 解除急停...")
# #     cnc.state(linuxcnc.STATE_ESTOP_RESET)
# #     time.sleep(0.5)
# # if not stat.enabled:
# #     print("⚡ 使能机床...")
# #     cnc.state(linuxcnc.STATE_ON)
# #     time.sleep(0.5)

# # # -----------------------------
# # # 2️⃣ 归零所有轴
# # for axis in range(3):
# #     stat.poll()
# #     if not stat.homed[axis]:
# #         print(f"🏁 归零轴 {axis}...")
# #         cnc.home(axis)
# #         time.sleep(2)
# #         stat.poll()
# #         print(f"✅ 轴 {axis} 已归零")

# # # -----------------------------
# # # 3️⃣ 使用 MDI 模式执行移动
# # print("🔄 切换到 MDI 模式...")
# # cnc.mode(linuxcnc.MODE_MDI)
# # time.sleep(0.2)

# # def mdi_move(x=0, y=0, z=0, feed=100):
# #     cmd = f"G91 G0 X{x} Y{y} Z{z} F{feed}"
# #     print(f"▶️ 执行 MDI: {cmd}")
# #     cnc.mdi(cmd)
# #     time.sleep(1)
# #     stat.poll()
# #     print(f"当前位置: {stat.actual_position[:3]}")

# # # 示例移动
# # mdi_move(x=50)   # X+50mm
# # mdi_move(y=30)   # Y+30mm
# # mdi_move(z=20)   # Z+20mm

# # # 循环移动 X 轴 +10mm 三次
# # for i in range(3):
# #     mdi_move(x=10)
# #     time.sleep(0.5)

# # print("🎉 脚本执行完成！")



# #!/usr/bin/env python3
# import linuxcnc
# import time

# # 创建 LinuxCNC 控制和状态对象
# cnc = linuxcnc.command()
# stat = linuxcnc.stat()

# # -----------------------------
# # 1️⃣ 解除急停并使能
# stat.poll()
# if stat.estop:
#     print("⚠️ 解除急停...")
#     cnc.state(linuxcnc.STATE_ESTOP_RESET)
#     time.sleep(0.5)
# if not stat.enabled:
#     print("⚡ 使能机床...")
#     cnc.state(linuxcnc.STATE_ON)
#     time.sleep(0.5)

# # -----------------------------
# # 2️⃣ 归零所有轴
# for axis in range(3):
#     stat.poll()
#     if not stat.homed[axis]:
#         print(f"🏁 归零轴 {axis}...")
#         cnc.home(axis)
#         time.sleep(2)
#         stat.poll()
#         print(f"✅ 轴 {axis} 已归零")

# # -----------------------------
# # 3️⃣ 切换到 MDI 模式
# print("🔄 切换到 MDI 模式...")
# cnc.mode(linuxcnc.MODE_MDI)
# time.sleep(0.2)

# # -----------------------------
# # 4️⃣ 定义 MDI 移动函数
# def mdi_move_rel(x=0, y=0, z=0, feed=100):
#     """相对移动 (G91)"""
#     cmd = f"G91 G0 X{x} Y{y} Z{z} F{feed}"
#     print(f"▶️ 执行 MDI: {cmd}")
#     cnc.mdi(cmd)
#     time.sleep(1)
#     stat.poll()
#     print(f"当前位置: {stat.actual_position[:3]}")

# # -----------------------------
# # 5️⃣ 循环移动
# for i in range(3):
#     print(f"🔄 第 {i+1} 次循环")

#     # 第一步移动
#     mdi_move_rel(x=50, y=100, z=-50, feed=200)

#     # 第二步移动
#     mdi_move_rel(x=-50, y=-100, z=50, feed=200)

# print("🎉 脚本执行完成！")




#!/usr/bin/env python3
import linuxcnc
import time

# 创建 LinuxCNC 控制和状态对象
cnc = linuxcnc.command()
stat = linuxcnc.stat()

# -----------------------------
# 1️⃣ 解除急停并使能
stat.poll()
if stat.estop:
    print("⚠️ 解除急停...")
    cnc.state(linuxcnc.STATE_ESTOP_RESET)
    time.sleep(0.5)
if not stat.enabled:
    print("⚡ 使能机床...")
    cnc.state(linuxcnc.STATE_ON)
    time.sleep(0.5)

# -----------------------------
# 2️⃣ 归零所有轴
for axis in range(3):
    stat.poll()
    if not stat.homed[axis]:
        print(f"🏁 归零轴 {axis}...")
        cnc.home(axis)
        time.sleep(2)
        stat.poll()
        print(f"✅ 轴 {axis} 已归零")

# -----------------------------
# 3️⃣ 启动主轴
print("🔄 启动主轴 300 rpm 顺时针旋转...")
cnc.mode(linuxcnc.MODE_MDI)
time.sleep(0.2)
cnc.mdi("M3 S300")  # M3 顺时针，S300 rpm
time.sleep(1)

# -----------------------------
# 4️⃣ 定义 MDI 相对移动函数
def mdi_move_rel(x=0, y=0, z=0, feed=100):
    """相对移动 (G91)"""
    cmd = f"G91 G0 X{x} Y{y} Z{z} F{feed}"
    print(f"▶️ 执行 MDI: {cmd}")
    cnc.mdi(cmd)
    time.sleep(1)
    stat.poll()
    print(f"当前位置: {stat.actual_position[:3]}")

# -----------------------------
# 5️⃣ 循环移动 X/Y/Z
for i in range(3):
    print(f"🔄 第 {i+1} 次循环")

    # 第一步移动
    mdi_move_rel(x=50, y=100, z=-50, feed=200)

    # 第二步移动
    mdi_move_rel(x=-50, y=-100, z=50, feed=200)

# -----------------------------
# 6️⃣ 停止主轴
print("🛑 停止主轴...")
cnc.mdi("M5")  # 停止主轴
time.sleep(1)

print("🎉 脚本执行完成！")
