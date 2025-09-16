#!/usr/bin/env python3
import asyncio
import websockets
import json
import linuxcnc

class LinuxCNCServer:
    def __init__(self):
        self.cnc = linuxcnc.command()
        self.stat = linuxcnc.stat()
        self.clients = set()

    async def register(self, websocket):
        self.clients.add(websocket)
        print(f"新客户端连接，当前客户端数: {len(self.clients)}")

    async def unregister(self, websocket):
        self.clients.remove(websocket)
        print(f"客户端断开，剩余客户端数: {len(self.clients)}")

    async def handle_client(self, websocket, path):
        await self.register(websocket)
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    
                    if data['type'] == 'command':
                        self.cnc.mdi(data['command'])
                        response = {'status': 'success', 'command': data['command']}
                        await websocket.send(json.dumps(response))
                        print(f"执行命令: {data['command']}")
                    
                    elif data['type'] == 'status':
                        self.stat.poll()
                        response = {
                            'type': 'status',
                            'position': self.stat.actual_position[:3],
                            'state': self.stat.task_state,
                            'enabled': self.stat.enabled,
                            'homed': list(self.stat.homed)
                        }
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