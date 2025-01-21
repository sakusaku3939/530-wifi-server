import paho.mqtt.client as mqtt

from app.core import log
from app.repository import schemas
from app.repository.database import get_db
from app.service.wifi_location.wifi_location_service import WiFiLocationService

host = "broker.emqx.io"
port = 1883


def on_connect(client, userdata, flags, reason_code, properties):
    """
    接続時のコールバック関数
    """
    if reason_code == 0:
        log.i("Connected to MQTT Broker!")
    else:
        log.i(f"Failed to connect, return code {reason_code}\n")


def on_message(client, userdata, msg):
    """
    サブスクライブ時のコールバック関数
    """
    message = msg.payload.decode()
    log.i(f"Received `{message}` from `{msg.topic}` topic")


def connect_mqtt(host: str, port: int):
    """
    ブローカーへの接続
    """
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    # コールバック関数を登録
    client.on_connect = on_connect
    client.on_message = on_message

    # ブローカーに接続
    client.connect(host, port, 60)
    return client
