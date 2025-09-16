#!/usr/bin/env python3
import asyncio
import websockets
import json
import time
import threading
from datetime import datetime

class LinuxCNCClient:
    def __init__(self, uri="ws://localhost:8765"):
        self.uri = uri
        self.websocket = None
        self.connected = False
        self.last_status = None
        
    async def connect(self):
        """连接到WebSocket服务器"""
        try:
            self.websocket = await websockets.connect(self.uri)
            self.connected = True
            print(f"成功连接到服务器 {self.uri}")
            return True
        except Exception as e:
            print(f"连接失败: {e}")
            return False
            
    async def disconnect(self):
        """断开与服务器的连接"""
        if self.websocket:
            await self.websocket.close()
            self.connected = False
            print("已断开与服务器的连接")
            
    async def send_command(self, command):
        """发送命令到LinuxCNC"""
        if not self.connected:
            print("未连接到服务器")
            return False
            
        try:
            message = {
                'type': 'command',
                'command': command
            }
            await self.websocket.send(json.dumps(message))
            
            # 等待响应
            response = await self.websocket.recv()
            result = json.loads(response)
            
            if result.get('status') == 'success':
                print(f"命令执行成功: {command}")
                return True
            else:
                print(f"命令执行失败: {result.get('message', '未知错误')}")
                return False
                
        except Exception as e:
            print(f"发送命令时出错: {e}")
            return False
            
    async def get_status(self):
        """获取LinuxCNC状态"""
        if not self.connected:
            print("未连接到服务器")
            return None
            
        try:
            message = {
                'type': 'status'
            }
            await self.websocket.send(json.dumps(message))
            
            # 等待响应
            response = await self.websocket.recv()
            self.last_status = json.loads(response)
            
            return self.last_status
            
        except Exception as e:
            print(f"获取状态时出错: {e}")
            return None
            
    def display_status(self, status):
        """格式化显示状态信息"""
        if not status:
            return
            
        print("\n" + "="*50)
        print(f"状态更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*50)
        
        # 解析状态
        state_map = {
            0: "未知状态",
            1: "ESTOP",
            2: "ESTOP_RESET",
            3: "关闭",
            4: "开启"
        }
        
        state = state_map.get(status.get('state', 0), "未知状态")
        enabled = "是" if status.get('enabled', False) else "否"
        
        positions = status.get('position', [0, 0, 0])
        homed = status.get('homed', [False, False, False])
        
        print(f"状态: {state}")
        print(f"使能: {enabled}")
        print(f"位置: X={positions[0]:.3f}, Y={positions[1]:.3f}, Z={positions[2]:.3f}")
        print(f"回零状态: X={'是' if homed[0] else '否'}, Y={'是' if homed[1] else '否'}, Z={'是' if homed[2] else '否'}")
        print("="*50 + "\n")

async def interactive_client():
    """交互式客户端"""
    client = LinuxCNCClient()
    
    # 连接到服务器
    if not await client.connect():
        return
        
    try:
        while True:
            print("\n请选择操作:")
            print("1. 发送G代码命令")
            print("2. 获取状态")
            print("3. 自动状态监控")
            print("4. 退出")
            
            choice = input("请输入选项 (1-4): ").strip()
            
            if choice == '1':
                command = input("请输入G代码命令: ").strip()
                if command:
                    await client.send_command(command)
                else:
                    print("命令不能为空")
                    
            elif choice == '2':
                status = await client.get_status()
                client.display_status(status)
                
            elif choice == '3':
                interval = input("请输入状态更新间隔(秒，默认2秒): ").strip()
                try:
                    interval = float(interval) if interval else 2.0  # 默认2秒
                    print("开始自动状态监控，按Ctrl+C停止...")
                    while True:
                        status = await client.get_status()
                        client.display_status(status)
                        await asyncio.sleep(interval)
                except asyncio.CancelledError:
                    print("\n停止自动状态监控")
                except ValueError:
                    print("请输入有效的数字")
                except KeyboardInterrupt:
                    print("\n停止自动状态监控")
                    
            elif choice == '4':
                print("退出客户端")
                break
                
            else:
                print("无效选项，请重新选择")
                
    except KeyboardInterrupt:
        print("\n用户中断操作")
    finally:
        await client.disconnect()

async def demo_client():
    """演示客户端，自动执行一系列命令"""
    client = LinuxCNCClient()
    
    # 连接到服务器
    if not await client.connect():
        return
        
    try:
        print("开始演示...")
        
        # 获取初始状态
        print("\n获取初始状态:")
        status = await client.get_status()
        client.display_status(status)
        
        await asyncio.sleep(1)
        
        # 发送一些简单的G代码命令
        commands = [
            "G0 X10 Y10 Z5",
            "G1 X20 Y20 Z0 F100",
            "G0 X0 Y0 Z10"
        ]
        
        for cmd in commands:
            print(f"\n发送命令: {cmd}")
            success = await client.send_command(cmd)
            if not success:
                print("命令执行失败，停止演示")
                break
                
            # 获取命令执行后的状态
            status = await client.get_status()
            client.display_status(status)
            await asyncio.sleep(2)
            
        print("演示完成")
        
    except Exception as e:
        print(f"演示过程中出错: {e}")
    finally:
        await client.disconnect()

if __name__ == "__main__":
    print("LinuxCNC WebSocket 客户端测试工具")
    print("=" * 40)
    
    while True:
        print("\n请选择模式:")
        print("1. 交互式模式")
        print("2. 演示模式")
        print("3. 退出")
        
        choice = input("请输入选项 (1-3): ").strip()
        
        if choice == '1':
            asyncio.run(interactive_client())
        elif choice == '2':
            asyncio.run(demo_client())
        elif choice == '3':
            print("再见!")
            break
        else:
            print("无效选项，请重新选择")