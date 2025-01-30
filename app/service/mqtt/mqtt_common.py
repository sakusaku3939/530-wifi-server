import paho.mqtt.client as mqtt

from app.core import log
from app.core.constants import COLLECTION_ID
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

    # (latitude, longitude, hashed_bssid, hashed_bssid, ...) の形式のメッセージを受け取る
    split_message = message.split(",")
    latitude = float(split_message[0])
    longitude = float(split_message[1])
    data = []

    for i in range(2, len(split_message)):
        hashed_bssid = split_message[i]

        data.append(schemas.WiFiLocationCreate(
            hashed_bssid=hashed_bssid,
            latitude=latitude,
            longitude=longitude,
            collection_id=COLLECTION_ID
        ))

    # データベースの更新
    db = next(get_db())
    wifi_service = WiFiLocationService(db)
    updated_location = wifi_service.update_wifi_locations(data)

    if updated_location:
        return updated_location
    else:
        log.e("Failed to DB update WiFi location")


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
