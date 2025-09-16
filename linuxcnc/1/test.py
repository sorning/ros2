# #!/usr/bin/env python3
# import linuxcnc
# import time

# # 1️⃣ 创建 LinuxCNC 控制和状态对象
# cnc = linuxcnc.command()  # 发送指令
# stat = linuxcnc.stat()    # 读取状态

# # 2️⃣ 设置为手动模式
# cnc.mode(linuxcnc.MODE_MANUAL)
# time.sleep(0.1)

# # 3️⃣ 获取当前 XYZ 位置
# stat.poll()
# print(f"当前位置 X,Y,Z: {stat.actual_position}")

# # 4️⃣ 设置 X 轴目标位置（单位 mm）
# x_delta = 100  # 移动距离 (int)
# jog_rate = 1000  # 速度 (int)
# print(f"移动 X 轴 +{x_delta}mm")
# cnc.jog(linuxcnc.JOG_INCREMENT, 0, jog_rate, x_delta, False)  # 最后一个参数 False 表示非世界坐标

# # 6️⃣ 可循环移动
# for i in range(30):
#     print(f"循环移动 X 轴 +50mm")
#     cnc.jog(linuxcnc.JOG_INCREMENT, 0, jog_rate, 50, False)
#     time.sleep(2)
#     stat.poll()
#     print(f"位置: {stat.actual_position}")



#!/usr/bin/env python3
import linuxcnc
import time

# 创建 LinuxCNC 控制和状态对象
cnc = linuxcnc.command()
stat = linuxcnc.stat()

# 解除急停并使能
cnc.state(linuxcnc.STATE_ESTOP_RESET)
time.sleep(0.2)
cnc.state(linuxcnc.STATE_ON)
time.sleep(0.2)

# 切换到 Joint 模式（通常为 1）
cnc.mode(1)
time.sleep(0.2)

# 归零所有轴
for axis in range(3):
    cnc.home(axis)
    time.sleep(2)

# 检查状态
stat.poll()
print("E-Stop:", stat.estop)
print("Enabled:", stat.enabled)
print("Homed:", stat.homed)
print(f"当前位置 X,Y,Z: {stat.actual_position}")

# 切换回 Manual 模式（通常为 2）
cnc.mode(2)
time.sleep(0.1)

# jog X 轴
x_delta = 100
jog_rate = 100
print(f"移动 X 轴 +{x_delta}mm")
cnc.jog(linuxcnc.JOG_INCREMENT, 0, jog_rate, x_delta, False)
time.sleep(2)
stat.poll()
print(f"运动后位置 X,Y,Z: {stat.actual_position}")

# 循环 jog
for i in range(5):
    print(f"循环移动 X 轴 +50mm")
    cnc.jog(linuxcnc.JOG_INCREMENT, 0, jog_rate, 50, False)
    time.sleep(2)
    stat.poll()
    print(f"位置: {stat.actual_position}")