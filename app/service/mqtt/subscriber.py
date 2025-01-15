from mqtt_common import host, port, connect_mqtt

topic = "530-citizen-test/mqtt-732435"


def run():
    client = connect_mqtt(host, port)
    try:
        client.subscribe(topic)
        client.loop_forever()
    except KeyboardInterrupt:
        client.disconnect()
        print('!!FINISH!!')


if __name__ == "__main__":
    run()
