from mqtt import host, port, connect_mqtt

topic = "530-citizen-test/mqtt-732435"


def run():
    client = connect_mqtt(host, port)
    client.subscribe(topic)
    client.loop_forever()


if __name__ == "__main__":
    run()