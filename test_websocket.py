import websocket
import json

def on_message(ws, message):
    data = json.loads(message)
    stage = data.get("stage")
    msg = data.get("message")
    print(f"[{stage}] {msg}")
    if stage == "complete":
        print(f"\nTotal reports received: {len(data.get('reports', []))}")
        ws.close()
    elif stage == "error":
        ws.close()

def on_error(ws, error):
    print(f"Error: {error}")

def on_close(ws, close_status_code, close_msg):
    print("Connection closed.")

def on_open(ws):
    print("Connected to WebSocket server.")

if __name__ == "__main__":
    ws = websocket.WebSocketApp(
        "ws://127.0.0.1:8000/ws/analyze",
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    ws.run_forever()