import asyncio
import json 
import queue
import threading

import websockets

class GameSocket:
    def __init__(self, game_id, token):
        self.game_id = game_id
        self.token = token
        self.queue = queue.Queue()
        self.ws = None
        self.loop = None
        
    def connect(self):
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        
    def run(self):
        asyncio.run(self.listen())
        
    async def listen(self):
        self.loop = asyncio.get_running_loop()
        url = f"ws://127.0.0.1:8000/ws/game/{self.game_id}?token={self.token}"
        try:
            async with websockets.connect(url) as ws:
                self.ws = ws
                while True:
                    raw = await ws.recv()
                    self.queue.put(json.loads(raw))
        except Exception:
            self.queue.put({"type": "closed"})
    
    def send(self, data):
        if self.ws is None or self.loop is None:
            return
        asyncio.run_coroutine_threadsafe(self.ws.send(json.dumps(data)), self.loop)
        
    def close(self):
        if self.ws is not None and self.loop is not None:
            asyncio.run_coroutine_threadsafe(self.ws.close(), self.loop)
        self.ws = None
        