#!/usr/bin/env python3
import asyncio
import websockets
import json
import linuxcnc
import time

class LinuxCNCServer:
    def __init__(self):
        self.cnc = linuxcnc.command()
        self.stat = linuxcnc.stat()
        self.clients = set()
        
        # 初始化状态
        self.initialize_machine()

    def initialize_machine(self):
        """初始化机床状态"""
        try:
            self.stat.poll()
            
            # 解除急停
            if self.stat.estop:
                print("⚠️ 解除急停...")
                self.cnc.state(linuxcnc.STATE_ESTOP_RESET)
                time.sleep(0.5)
            
            # 使能机床
            if not self.stat.enabled:
                print("⚡ 使能机床...")
                self.cnc.state(linuxcnc.STATE_ON)
                time.sleep(0.5)
                
            print("✅ 机床初始化完成")
        except Exception as e:
            print(f"❌ 机床初始化失败: {e}")

    async def register(self, websocket):
        self.clients.add(websocket)
        print(f"新客户端连接，当前客户端数: {len(self.clients)}")

    async def unregister(self, websocket):
        self.clients.remove(websocket)
        print(f"客户端断开，剩余客户端数: {len(self.clients)}")

    async def handle_estop(self, data):
        """处理急停命令"""
        try:
            if data.get('action') == 'reset':
                self.cnc.state(linuxcnc.STATE_ESTOP_RESET)
                return {'status': 'success', 'message': '急停已解除'}
            else:
                self.cnc.state(linuxcnc.STATE_ESTOP)
                return {'status': 'success', 'message': '急停已触发'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    async def handle_power(self, data):
        """处理电源使能命令"""
        try:
            if data.get('action') == 'on':
                self.cnc.state(linuxcnc.STATE_ON)
                return {'status': 'success', 'message': '机床已使能'}
            else:
                self.cnc.state(linuxcnc.STATE_OFF)
                return {'status': 'success', 'message': '机床已关闭'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    async def handle_home(self, data):
        """处理归零命令"""
        try:
            axis = data.get('axis', -1)  # -1 表示所有轴
            
            if axis == -1:
                # 归零所有轴
                for axis_idx in range(3):
                    self.stat.poll()
                    if not self.stat.homed[axis_idx]:
                        self.cnc.home(axis_idx)
                        time.sleep(2)
                return {'status': 'success', 'message': '所有轴已归零'}
            else:
                # 归零指定轴
                if 0 <= axis < 3:
                    self.cnc.home(axis)
                    time.sleep(2)
                    return {'status': 'success', 'message': f'轴 {axis} 已归零'}
                else:
                    return {'status': 'error', 'message': '无效的轴编号'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    async def handle_mode(self, data):
        """处理模式切换命令"""
        try:
            mode = data.get('mode')
            if mode == 'manual':
                self.cnc.mode(linuxcnc.MODE_MANUAL)
                return {'status': 'success', 'message': '已切换到手动模式'}
            elif mode == 'mdi':
                self.cnc.mode(linuxcnc.MODE_MDI)
                return {'status': 'success', 'message': '已切换到MDI模式'}
            elif mode == 'auto':
                self.cnc.mode(linuxcnc.MODE_AUTO)
                return {'status': 'success', 'message': '已切换到自动模式'}
            else:
                return {'status': 'error', 'message': '无效的模式'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    async def handle_jog(self, data):
        """处理点动命令"""
        try:
            axis = data.get('axis', 0)
            distance = data.get('distance', 0)
            speed = data.get('speed', 100)
            
            self.cnc.jog(linuxcnc.JOG_INCREMENT, axis, speed, distance, False)
            time.sleep(0.5)
            
            return {'status': 'success', 'message': f'已点动轴 {axis} 移动 {distance}mm'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    async def handle_spindle(self, data):
        """处理主轴命令"""
        try:
            action = data.get('action')
            speed = data.get('speed', 0)
            
            if action == 'start':
                self.cnc.mdi(f"M3 S{speed}")
                return {'status': 'success', 'message': f'主轴已启动，转速 {speed} RPM'}
            elif action == 'stop':
                self.cnc.mdi("M5")
                return {'status': 'success', 'message': '主轴已停止'}
            elif action == 'reverse':
                self.cnc.mdi(f"M4 S{speed}")
                return {'status': 'success', 'message': f'主轴已反转，转速 {speed} RPM'}
            else:
                return {'status': 'error', 'message': '无效的主轴操作'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    async def handle_mdi(self, data):
        """处理MDI命令"""
        try:
            command = data.get('command', '')
            if command:
                self.cnc.mode(linuxcnc.MODE_MDI)
                time.sleep(0.1)
                self.cnc.mdi(command)
                time.sleep(0.5)
                return {'status': 'success', 'command': command}
            else:
                return {'status': 'error', 'message': '空的MDI命令'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    async def handle_status(self):
        """获取状态信息"""
        try:
            self.stat.poll()
            
            # 状态映射
            state_map = {
                0: "未知状态",
                1: "ESTOP",
                2: "ESTOP_RESET",
                3: "关闭",
                4: "开启"
            }
            
            mode_map = {
                0: "未知模式",
                1: "手动模式",
                2: "自动模式",
                3: "MDI模式"
            }
            
            response = {
                'type': 'status',
                'position': self.stat.actual_position[:3],
                'state': state_map.get(self.stat.task_state, "未知状态"),
                'state_code': self.stat.task_state,
                'enabled': self.stat.enabled,
                'estop': self.stat.estop,
                'homed': list(self.stat.homed)[:3],
                'mode': mode_map.get(self.stat.task_mode, "未知模式"),
                'mode_code': self.stat.task_mode,
                'velocity': self.stat.current_vel,
                'feedrate': self.stat.feedrate,
                'spindle_speed': self.stat.spindle_speed,
                'spindle_direction': self.stat.spindle_direction,
                'timestamp': time.time()
            }
            return response
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    async def handle_client(self, websocket, path):
        await self.register(websocket)
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    response = None
                    
                    # 处理不同类型的命令
                    if data['type'] == 'command':
                        response = await self.handle_mdi(data)
                    elif data['type'] == 'status':
                        response = await self.handle_status()
                    elif data['type'] == 'estop':
                        response = await self.handle_estop(data)
                    elif data['type'] == 'power':
                        response = await self.handle_power(data)
                    elif data['type'] == 'home':
                        response = await self.handle_home(data)
                    elif data['type'] == 'mode':
                        response = await self.handle_mode(data)
                    elif data['type'] == 'jog':
                        response = await self.handle_jog(data)
                    elif data['type'] == 'spindle':
                        response = await self.handle_spindle(data)
                    else:
                        response = {'status': 'error', 'message': '未知的命令类型'}
                    
                    # 发送响应
                    if response:
                        await websocket.send(json.dumps(response))
                        
                except Exception as e:
                    error_response = {'status': 'error', 'message': str(e)}
                    await websocket.send(json.dumps(error_response))
                    
        finally:
            await self.unregister(websocket)

async def main():
    server = LinuxCNCServer()
    async with websockets.serve(server.handle_client, "0.0.0.0", 8765):
        print("WebSocket服务器已启动在 0.0.0.0:8765")
        print("等待客户端连接...")
        await asyncio.Future()  # 永久运行

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"服务端启动失败: {e}")