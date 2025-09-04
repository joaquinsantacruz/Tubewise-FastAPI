import logging
from fastapi import WebSocket, WebSocketDisconnect
from sqlmodel import Session
from typing import Dict, List

logger = logging.getLogger("delivery-messages")


class DeliveryConectionManager: 
    def __init__(self):
        # Diccionario para guardar conexiones activas agrupadas por task_id
        # Ejemplo: {123: [ws1, ws2], 34: [ws3]}
        self.active_connections: Dict[int, List[WebSocket]] = {}
        
        async def connect(self, websocket: WebSocket, task_id: int):
            # Acepta la conexion websocket (necesaria para que quede abierta)
            await websocket.accept()
            # Si no hay conexiones para esa tarea, inicializamos la lista
            if task_id not in self.active_connections:
                self.active_connections[task_id] = []
            # Guardamos este cliente websocket dentro de la lista de conexiones de esa tarea
            self.active_connections[task_id].append(websocket)
            logger.info(f"Client connected to task {task_id}, total: {len(self.active_connections[task_id])}")
            
        def disconnect(self, websocket: WebSocket, task_id: int):
            # Cuando un cliente se desconecta lo removemos de la lista
            if task_id in self.active_connections:
                self.active_connections[task_id].remove(websocket)
                # Si ya no queda nadie conectado a esa tarea, elimanos la key
                if not self.active_connections[task_id]:
                    del self.active_connections[task_id]
                    
        async def broadcast(self, task_id: int , message: dict):
            # Envia un mensaje (JSON) a TODOS los websockets conecteados a ese task_id
            if task_id in self.active_connections:
                for connection in self.active_connections[task_id]:
                    await connection.send_json(message)
                    

# Instancia unica del manager para manejar todas las conexiones
delivery_manager = DeliveryConectionManager()

async def websocket_delivery_endpoint(websocket: WebSocket, task_id: int, session: Session ):
    # Cuando un cliente entra al WS de una tarea,lo conectamos
    await delivery_manager.connect(websocket, task_id)
    try: 
        # Loop infinito para mantener la conexion viva
        while True:
            # Esperamos a recibir mensajes del cliente 
            # (ahora mismo no los usa, pero mantiene la conexion abierta)
            await websocket.receive_text()
    except WebSocketDisconnect:
        # Si el cliente se desconecta, lo removemos
        delivery_manager.disconnect(websocket, task_id)
        logger.info(f"Client disconnected from task {task_id}")

