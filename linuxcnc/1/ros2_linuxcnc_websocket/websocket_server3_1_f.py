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
        self.status_cache_interval = 0.1  # 状态缓存时间（秒）
        
        # 命令执行锁，防止并发命令执行
        self.command_lock = threading.Lock()
        
        # 初始化状态
        self.initialize_machine()
        
        # 启动状态监控线程
        self.status_thread = threading.Thread(target=self._status_monitor, daemon=True)
        self.status_thread.start()

    def _status_monitor(self):
        """后台状态监控线程"""
        while self.is_running:
            try:
                with self.lock:
                    self.stat.poll()
                    current_time = time.time()
                    
                    # 更新状态缓存
                    if current_time - self.status_cache_time >= self.status_cache_interval:
                        self.last_status = self._get_status_data()
                        self.status_cache_time = current_time
                
                time.sleep(0.05)  # 20Hz 状态更新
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
            
            return {
                'type': 'status',
                'position': [float(x) for x in self.stat.actual_position[:6]],  # 包含所有6个轴
                'state': state_map.get(self.stat.task_state, MachineState.UNKNOWN.name),
                'state_code': self.stat.task_state,
                'enabled': bool(self.stat.enabled),
                'estop': bool(self.stat.estop),
                'homed': [bool(x) for x in self.stat.homed],
                'mode': mode_map.get(self.stat.task_mode, MachineMode.UNKNOWN.name),
                'mode_code': self.stat.task_mode,
                'velocity': float(self.stat.current_vel),
                'feedrate': float(self.stat.feedrate),
                'spindle_speed': float(self.stat.spindle_speed),
                'spindle_direction': int(self.stat.spindle_direction),
                'timestamp': time.time(),
                'line_number': int(self.stat.current_line),
                'program_name': str(self.stat.file) if self.stat.file else "",
                'active_codes': {k: v for k, v in self.stat.gcodes},
                'tool_number': int(self.stat.tool_in_spindle),
                'tool_offset': [float(x) for x in self.stat.tool_offset],
                'joint_position': [float(x) for x in self.stat.joint_actual_position],
                'joint_homed': [bool(x) for x in self.stat.joint_homed]
            }
        except Exception as e:
            logger.error(f"获取状态数据失败: {e}")
            return {'status': 'error', 'message': str(e)}

    def initialize_machine(self):
        """初始化机床状态"""
        try:
            with self.lock:
                self.stat.poll()
                
                # 解除急停
                if self.stat.estop:
                    logger.info("⚠️ 解除急停...")
                    self.cnc.state(linuxcnc.STATE_ESTOP_RESET)
                    time.sleep(1.0)
                
                # 使能机床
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
        
        # 清理断开连接的客户端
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
                    for axis_idx in range(9):  # 支持最多9个轴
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
                
                # 检查机床状态
                self.stat.poll()
                if not self.stat.enabled:
                    return {'status': 'error', 'message': '机床未使能'}
                
                if self.stat.estop:
                    return {'status': 'error', 'message': '急停状态中'}
                
                # 切换到MDI模式并执行命令
                self.cnc.mode(linuxcnc.MODE_MDI)
                time.sleep(0.1)
                self.cnc.mdi(command)
                
                # 等待命令执行完成
                timeout = 10.0  # 10秒超时
                start_time = time.time()
                while time.time() - start_time < timeout:
                    self.stat.poll()
                    if self.stat.interp_state == linuxcnc.INTERP_IDLE:
                        break
                    await asyncio.sleep(0.1)
                
                return {'status': 'success', 'command': command}
                
        except Exception as e:
            logger.error(f"执行MDI命令失败: {e}")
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
                return self.last_status or await self.handle_status()
            elif command_type == 'estop':
                return await self.handle_estop(data)
            elif command_type == 'power':
                return await self.handle_power(data)
            elif command_type == 'home':
                return await self.handle_home(data)
            elif command_type == 'mode':
                return await self.handle_mode(data)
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
                await asyncio.sleep(0.1)  # 10Hz 广播
            except Exception as e:
                logger.error(f"广播工作线程错误: {e}")
                await asyncio.sleep(1)

    async def shutdown(self):
        """关闭服务器"""
        self.is_running = False
        logger.info("正在关闭服务器...")
        
        # 断开所有客户端连接
        for websocket in list(self.clients.keys()):
            try:
                await websocket.close()
            except:
                pass
        
        logger.info("服务器已关闭")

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
        max_size=10 * 1024 * 1024  # 10MB最大消息大小
    )
    
    # 启动广播任务
    broadcast_task = asyncio.create_task(server.broadcast_worker())
    
    try:
        async with start_server:
            logger.info("WebSocket服务器已启动在 0.0.0.0:8765")
            logger.info("等待客户端连接...")
            await asyncio.Future()  # 永久运行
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
    except Exception as e:
        logger.error(f"服务器启动失败: {e}")