from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from app.core import log
from app.repository import models, schemas, database
from app.repository.database import get_db
from app.service.mqtt.subscriber import MQTTSubscriber
from app.service.wifi_location.wifi_location_service import WiFiLocationService


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.i("on_startup")
    with database.engine.connect():
        models.Base.metadata.create_all(bind=database.engine)

    # MQTTサブスクライブ開始
    mqtt = MQTTSubscriber()
    mqtt.subscribe()

    yield
    log.i("on_shutdown")
    mqtt.close()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.post("/wifi-locations/", response_model=schemas.WiFiLocation)
def create_or_update_wifi_location():
    data = schemas.WiFiLocationCreate(
        hashed_bssid="hashed_bssid_example",
        latitude=35.6895,
        longitude=139.6917,
        rssi=-50
    )

    db = next(get_db())
    wifi_service = WiFiLocationService(db)
    updated_location = wifi_service.update_wifi_location(data)

    if updated_location:
        return updated_location
    else:
        return HTTPException(status_code=500, detail="Failed to update WiFi location")


@app.get("/wifi-locations/", response_model=list[schemas.WiFiLocation])
def get_wifi_locations():
    db = next(get_db())
    wifi_service = WiFiLocationService(db)
    return wifi_service.get_all_wifi_locations()
