from app.core import log
from app.service.mqtt.mqtt_common import host, port, connect_mqtt

topic = "530-citizen-test/mqtt-732435"


class MQTTSubscriber:
    def __init__(self):
        self.client = connect_mqtt(host, port)
        self.client.subscribe(topic)

    def subscribe(self):
        log.i(f"MQTT Subscribed to `{topic}` topic")
        self.client.subscribe(topic)
        self.client.loop_forever()

    def close(self):
        self.client.disconnect()
        log.i("MQTT Disconnected")


if __name__ == "__main__":
    mqtt = MQTTSubscriber()
    try:
        mqtt.subscribe()
    except KeyboardInterrupt:
        mqtt.close()
        log.i('!!FINISH!!')
