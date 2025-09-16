#!/usr/bin/env python3
import asyncio
import websockets
import json
import linuxcnc
import time
import logging
from typing import Set, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import signal
import threading
import os

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('linuxcnc_websocket.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("LinuxCNC_WebSocket")

class MachineState(Enum):
    UNKNOWN = 0
    ESTOP = 1
    ESTOP_RESET = 2
    OFF = 3
    ON = 4

class MachineMode(Enum):
    UNKNOWN = 0
    MANUAL = 1
    AUTO = 2
    MDI = 3

@dataclass
class ClientInfo:
    websocket: Any
    last_heartbeat: float
    connected_at: float

class LinuxCNCServer:
    def __init__(self):
        self.cnc = linuxcnc.command()
        self.stat = linuxcnc.stat()
        self.clients: Dict[Any, ClientInfo] = {}
        self.lock = threading.RLock()
        self.is_running = True
        self.last_status = None
        self.status_cache_time = 0
        self.status_cache_interval = 0.1
        
        # 检测LinuxCNC版本和可用属性
        self._detect_attributes()
        
        # 命令执行锁
        self.command_lock = threading.Lock()
        
        # 初始化状态
        self.initialize_machine()
        
        # 启动状态监控线程
        self.status_thread = threading.Thread(target=self._status_monitor, daemon=True)
        self.status_thread.start()

    def _detect_attributes(self):
        """检测可用的LinuxCNC属性"""
        self.available_attributes = {
            'spindle_speed': hasattr(self.stat, 'spindle_speed'),
            'spindle_direction': hasattr(self.stat, 'spindle_direction'),
            'current_vel': hasattr(self.stat, 'current_vel'),
            'feedrate': hasattr(self.stat, 'feedrate'),
            'tool_in_spindle': hasattr(self.stat, 'tool_in_spindle'),
            'tool_offset': hasattr(self.stat, 'tool_offset'),
            'joint_actual_position': hasattr(self.stat, 'joint_actual_position'),
            'joint_homed': hasattr(self.stat, 'joint_homed'),
            'current_line': hasattr(self.stat, 'current_line'),
            'file': hasattr(self.stat, 'file'),
            # 禁用有问题的 gcodes 属性
            'gcodes': False
        }
        
        logger.info(f"检测到的可用属性: {self.available_attributes}")

    def _get_safe_attribute(self, attr_name, default_value=None):
        """安全获取属性值"""
        try:
            if self.available_attributes.get(attr_name, False):
                value = getattr(self.stat, attr_name)
                # 处理不同类型的属性
                if attr_name in ['spindle_speed', 'current_vel', 'feedrate']:
                    return float(value) if value is not None else default_value
                elif attr_name in ['spindle_direction', 'tool_in_spindle', 'current_line']:
                    return int(value) if value is not None else default_value
                elif attr_name in ['tool_offset', 'joint_actual_position']:
                    return [float(x) for x in value] if value is not None else default_value
                elif attr_name in ['joint_homed']:
                    return [bool(x) for x in value] if value is not None else default_value
                elif attr_name == 'file':
                    return str(value) if value is not None else default_value
                else:
                    return value
            return default_value
        except Exception as e:
            logger.warning(f"获取属性 {attr_name} 失败: {e}")
            return default_value

    def _status_monitor(self):
        """后台状态监控线程"""
        while self.is_running:
            try:
                with self.lock:
                    self.stat.poll()
                    current_time = time.time()
                    
                    if current_time - self.status_cache_time >= self.status_cache_interval:
                        self.last_status = self._get_status_data()
                        self.status_cache_time = current_time
                
                time.sleep(0.05)
            except Exception as e:
                logger.error(f"状态监控线程错误: {e}")
                time.sleep(1)

    def _get_status_data(self) -> Dict[str, Any]:
        """获取状态数据"""
        try:
            state_map = {
                0: MachineState.UNKNOWN.name,
                1: MachineState.ESTOP.name,
                2: MachineState.ESTOP_RESET.name,
                3: MachineState.OFF.name,
                4: MachineState.ON.name
            }
            
            mode_map = {
                0: MachineMode.UNKNOWN.name,
                1: MachineMode.MANUAL.name,
                2: MachineMode.AUTO.name,
                3: MachineMode.MDI.name
            }
            
            status_data = {
                'type': 'status',
                'position': [float(x) for x in self.stat.actual_position[:6]],
                'state': state_map.get(self.stat.task_state, MachineState.UNKNOWN.name),
                'state_code': self.stat.task_state,
                'enabled': bool(self.stat.enabled),
                'estop': bool(self.stat.estop),
                'homed': [bool(x) for x in self.stat.homed],
                'mode': mode_map.get(self.stat.task_mode, MachineMode.UNKNOWN.name),
                'mode_code': self.stat.task_mode,
                'timestamp': time.time(),
                'available_attributes': self.available_attributes
            }
            
            # 安全添加可选属性
            optional_attributes = {
                'velocity': ('current_vel', 0.0),
                'feedrate': ('feedrate', 0.0),
                'spindle_speed': ('spindle_speed', 0.0),
                'spindle_direction': ('spindle_direction', 0),
                'line_number': ('current_line', 0),
                'program_name': ('file', ""),
                'tool_number': ('tool_in_spindle', 0),
                'tool_offset': ('tool_offset', []),
                'joint_position': ('joint_actual_position', []),
                'joint_homed': ('joint_homed', [])
            }
            
            for key, (attr_name, default_value) in optional_attributes.items():
                status_data[key] = self._get_safe_attribute(attr_name, default_value)
            
            return status_data
            
        except Exception as e:
            logger.error(f"获取状态数据失败: {e}")
            return {
                'status': 'error', 
                'message': str(e),
                'timestamp': time.time()
            }

    def initialize_machine(self):
        """初始化机床状态"""
        try:
            with self.lock:
                self.stat.poll()
                
                if self.stat.estop:
                    logger.info("⚠️ 解除急停...")
                    self.cnc.state(linuxcnc.STATE_ESTOP_RESET)
                    time.sleep(1.0)
                
                self.stat.poll()
                if not self.stat.enabled:
                    logger.info("⚡ 使能机床...")
                    self.cnc.state(linuxcnc.STATE_ON)
                    time.sleep(1.0)
                    
            logger.info("✅ 机床初始化完成")
        except Exception as e:
            logger.error(f"❌ 机床初始化失败: {e}")

    async def register_client(self, websocket):
        """注册客户端"""
        with self.lock:
            client_info = ClientInfo(
                websocket=websocket,
                last_heartbeat=time.time(),
                connected_at=time.time()
            )
            self.clients[websocket] = client_info
            logger.info(f"新客户端连接，当前客户端数: {len(self.clients)}")

    async def unregister_client(self, websocket):
        """注销客户端"""
        with self.lock:
            if websocket in self.clients:
                del self.clients[websocket]
                logger.info(f"客户端断开，剩余客户端数: {len(self.clients)}")

    async def broadcast_status(self):
        """广播状态给所有客户端"""
        if not self.last_status:
            return
            
        disconnected_clients = []
        with self.lock:
            clients_copy = list(self.clients.items())
        
        for websocket, client_info in clients_copy:
            try:
                if time.time() - client_info.last_heartbeat > 30:
                    logger.warning(f"客户端心跳超时: {websocket.remote_address}")
                    disconnected_clients.append(websocket)
                    continue
                    
                await websocket.send(json.dumps(self.last_status))
            except (websockets.exceptions.ConnectionClosed, ConnectionResetError):
                disconnected_clients.append(websocket)
            except Exception as e:
                logger.error(f"广播状态失败: {e}")
                disconnected_clients.append(websocket)
        
        for websocket in disconnected_clients:
            await self.unregister_client(websocket)

    async def handle_heartbeat(self, websocket, data):
        """处理心跳"""
        with self.lock:
            if websocket in self.clients:
                self.clients[websocket].last_heartbeat = time.time()
        return {'status': 'success', 'message': 'pong', 'timestamp': time.time()}

    async def handle_estop(self, data):
        """处理急停命令"""
        try:
            with self.command_lock:
                if data.get('action') == 'reset':
                    self.cnc.state(linuxcnc.STATE_ESTOP_RESET)
                    time.sleep(0.5)
                    return {'status': 'success', 'message': '急停已解除'}
                else:
                    self.cnc.state(linuxcnc.STATE_ESTOP)
                    time.sleep(0.5)
                    return {'status': 'success', 'message': '急停已触发'}
        except Exception as e:
            logger.error(f"处理急停命令失败: {e}")
            return {'status': 'error', 'message': str(e)}

    async def handle_power(self, data):
        """处理电源使能命令"""
        try:
            with self.command_lock:
                if data.get('action') == 'on':
                    self.cnc.state(linuxcnc.STATE_ON)
                    time.sleep(0.5)
                    return {'status': 'success', 'message': '机床已使能'}
                else:
                    self.cnc.state(linuxcnc.STATE_OFF)
                    time.sleep(0.5)
                    return {'status': 'success', 'message': '机床已关闭'}
        except Exception as e:
            logger.error(f"处理电源命令失败: {e}")
            return {'status': 'error', 'message': str(e)}

    async def handle_home(self, data):
        """处理归零命令"""
        try:
            with self.command_lock:
                axis = data.get('axis', -1)
                
                if axis == -1:
                    for axis_idx in range(9):
                        self.stat.poll()
                        if not self.stat.homed[axis_idx]:
                            self.cnc.home(axis_idx)
                            time.sleep(2)
                    return {'status': 'success', 'message': '所有轴已归零'}
                else:
                    if 0 <= axis < 9:
                        self.cnc.home(axis)
                        time.sleep(2)
                        return {'status': 'success', 'message': f'轴 {axis} 已归零'}
                    else:
                        return {'status': 'error', 'message': '无效的轴编号'}
        except Exception as e:
            logger.error(f"处理归零命令失败: {e}")
            return {'status': 'error', 'message': str(e)}

    async def handle_mode(self, data):
        """处理模式切换命令"""
        try:
            with self.command_lock:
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
            logger.error(f"处理模式切换失败: {e}")
            return {'status': 'error', 'message': str(e)}

    async def handle_mdi(self, data):
        """处理MDI命令"""
        try:
            with self.command_lock:
                command = data.get('command', '').strip()
                if not command:
                    return {'status': 'error', 'message': '空的MDI命令'}
                
                self.stat.poll()
                if not self.stat.enabled:
                    return {'status': 'error', 'message': '机床未使能'}
                
                if self.stat.estop:
                    return {'status': 'error', 'message': '急停状态中'}
                
                self.cnc.mode(linuxcnc.MODE_MDI)
                time.sleep(0.1)
                self.cnc.mdi(command)
                
                # 等待命令执行完成
                timeout = 10.0
                start_time = time.time()
                while time.time() - start_time < timeout:
                    self.stat.poll()
                    if hasattr(self.stat, 'interp_state') and self.stat.interp_state == linuxcnc.INTERP_IDLE:
                        break
                    time.sleep(0.1)
                
                return {'status': 'success', 'command': command}
                
        except Exception as e:
            logger.error(f"执行MDI命令失败: {e}")
            return {'status': 'error', 'message': str(e)}

    async def handle_shutdown(self, data):
        """处理关闭服务器命令"""
        try:
            # 可选的安全检查
            if data.get('password') == 'linuxcnc123':  # 修改为您想要的密码
                logger.info("收到关闭服务器命令")
                asyncio.create_task(self.shutdown())
                return {'status': 'success', 'message': '服务器正在关闭'}
            else:
                return {'status': 'error', 'message': '权限不足'}
        except Exception as e:
            logger.error(f"处理关闭命令失败: {e}")
            return {'status': 'error', 'message': str(e)}

    async def handle_command(self, websocket, data):
        """处理客户端命令"""
        try:
            command_type = data.get('type')
            command_id = data.get('id', 'unknown')
            
            logger.info(f"收到命令: {command_type}, ID: {command_id}")
            
            if command_type == 'heartbeat':
                return await self.handle_heartbeat(websocket, data)
            elif command_type == 'command':
                return await self.handle_mdi(data)
            elif command_type == 'status':
                return self.last_status or self._get_status_data()
            elif command_type == 'estop':
                return await self.handle_estop(data)
            elif command_type == 'power':
                return await self.handle_power(data)
            elif command_type == 'home':
                return await self.handle_home(data)
            elif command_type == 'mode':
                return await self.handle_mode(data)
            elif command_type == 'shutdown':
                return await self.handle_shutdown(data)
            else:
                return {'status': 'error', 'message': '未知的命令类型', 'id': command_id}
                
        except Exception as e:
            logger.error(f"处理命令失败: {e}")
            return {'status': 'error', 'message': str(e), 'id': data.get('id', 'unknown')}

    async def handle_client(self, websocket, path):
        """处理客户端连接"""
        await self.register_client(websocket)
        
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    response = await self.handle_command(websocket, data)
                    
                    if response:
                        response['id'] = data.get('id', 'unknown')
                        await websocket.send(json.dumps(response))
                        
                except json.JSONDecodeError:
                    error_msg = {'status': 'error', 'message': '无效的JSON格式', 'id': 'unknown'}
                    await websocket.send(json.dumps(error_msg))
                except Exception as e:
                    logger.error(f"处理消息失败: {e}")
                    error_msg = {'status': 'error', 'message': str(e), 'id': data.get('id', 'unknown') if 'data' in locals() else 'unknown'}
                    await websocket.send(json.dumps(error_msg))
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("客户端连接已正常关闭")
        except Exception as e:
            logger.error(f"客户端处理异常: {e}")
        finally:
            await self.unregister_client(websocket)

    async def broadcast_worker(self):
        """状态广播工作线程"""
        while self.is_running:
            try:
                await self.broadcast_status()
                await asyncio.sleep(0.1)
            except Exception as e:
                logger.error(f"广播工作线程错误: {e}")
                await asyncio.sleep(1)

    async def shutdown(self):
        """关闭服务器"""
        self.is_running = False
        logger.info("正在关闭服务器...")
        
        # 断开所有客户端连接
        disconnected_clients = []
        with self.lock:
            clients_copy = list(self.clients.items())
        
        for websocket, client_info in clients_copy:
            try:
                await websocket.close()
                disconnected_clients.append(websocket)
            except Exception as e:
                logger.error(f"关闭客户端连接失败: {e}")
        
        # 清理客户端列表
        for websocket in disconnected_clients:
            await self.unregister_client(websocket)
        
        logger.info("服务器已关闭")
        # 确保进程退出
        os._exit(0)

async def main():
    server = LinuxCNCServer()
    
    # 设置信号处理
    loop = asyncio.get_running_loop()
    for sig in [signal.SIGINT, signal.SIGTERM]:
        loop.add_signal_handler(sig, lambda: asyncio.create_task(server.shutdown()))
    
    # 启动WebSocket服务器
    start_server = websockets.serve(
        server.handle_client, 
        "0.0.0.0", 
        8765,
        ping_interval=20,
        ping_timeout=40,
        close_timeout=10,
        max_size=10 * 1024 * 1024
    )
    
    broadcast_task = asyncio.create_task(server.broadcast_worker())
    
    try:
        async with start_server:
            logger.info("WebSocket服务器已启动在 0.0.0.0:8765")
            logger.info("等待客户端连接...")
            await asyncio.Future()
    except asyncio.CancelledError:
        logger.info("服务器任务被取消")
    finally:
        broadcast_task.cancel()
        try:
            await broadcast_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("服务器被用户中断")
        os._exit(0)
    except Exception as e:
        logger.error(f"服务器启动失败: {e}")
        os._exit(1)