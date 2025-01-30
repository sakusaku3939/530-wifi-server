import threading
from math import radians, sin, cos, sqrt, asin

from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from starlette.responses import JSONResponse

from app.core import log
from app.core.constants import COLLECTION_ID, DISTANCE_THRESHOLD
from app.repository import models, schemas, database
from app.repository.database import get_db
from app.service.mqtt.subscriber import MQTTSubscriber
from app.service.wifi_location.wifi_location_service import WiFiLocationService


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.i("on_startup")

    # テーブルを削除（テスト用）
    # db = next(get_db())
    # wifi_service = WiFiLocationService(db)
    # wifi_service.reset_table()

    # COLLECTION_ID のデータを全て削除
    # db = next(get_db())
    # wifi_service = WiFiLocationService(db)
    # wifi_service.delete_wifi_locations_by_collection_id(0)

    with database.engine.connect():
        models.Base.metadata.create_all(bind=database.engine)

    # MQTTサブスクライブ開始
    mqtt = MQTTSubscriber()
    thread = threading.Thread(target=mqtt.subscribe)
    thread.start()

    yield
    log.i("on_shutdown")
    mqtt.close()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/add-test-location", response_model=schemas.WiFiLocation)
def create_or_update_wifi_location():
    data = schemas.WiFiLocationCreate(
        hashed_bssid="hashed_bssid_example",
        latitude=35.6895,
        longitude=139.6917,
        collection_id=COLLECTION_ID,
    )

    db = next(get_db())
    wifi_service = WiFiLocationService(db)
    updated_location = wifi_service.update_wifi_locations([data])

    if updated_location:
        return updated_location[0]
    else:
        return HTTPException(status_code=500, detail="Failed to update WiFi location")


@app.get("/wifi-locations", response_model=list[schemas.WiFiLocation])
def get_wifi_locations():
    db = next(get_db())
    wifi_service = WiFiLocationService(db)
    return wifi_service.get_all_wifi_locations()


@app.get("/wifi-locations/{collection_id}", response_model=list[schemas.WiFiLocation])
def get_wifi_locations_by_collection_id(collection_id: int):
    db = next(get_db())
    wifi_service = WiFiLocationService(db)
    return wifi_service.get_all_wifi_locations_by_collection_id(collection_id)


@app.post("/validate-address", response_model=list[schemas.WiFiLocation])
def validate_address(query: schemas.WiFiLocationBase):
    db = next(get_db())
    wifi_service = WiFiLocationService(db)
    data = wifi_service.get_wifi_location_by_bssid(query.hashed_bssid)

    if not data:
        log.i("---Failed to validate address---")
        log.i(f"Collection ID is not found in DB")
        return JSONResponse({"error_code": "EW01", "error": "Data not found in DB"}, status_code=404)

    # 2点間の距離を計算して DISTANCE_THRESHOLD メートル以下であれば成功
    results = []
    for d, collection_id in data:
        if d is None:
            log.i("---Failed to validate address---")
            log.i(f"Data not found for {query.hashed_bssid} in DB")
            results.append({"is_success": False, "meters": None, "collection_id": collection_id})
            continue

        pos0 = (query.latitude, query.longitude)
        pos1 = (d.latitude, d.longitude)
        distance = haversine_distance_meter(pos0, pos1)

        if distance <= DISTANCE_THRESHOLD:
            log.i("---Success to validate address---")
            results.append({"is_success": True, "meters": distance, "collection_id": d.collection_id})
        else:
            log.i("---Failed to validate address---")
            results.append({"is_success": False, "meters": distance, "collection_id": d.collection_id})

        log.i(f"Distance between {pos0} and {pos1} is {distance}m in collection_id {d.collection_id}")

    return JSONResponse({"results": results})


def haversine_distance_meter(pos0, pos1):
    earth_radius_km = 6378.137

    # 緯度経度を取得
    lat1, lng1 = pos0
    lat2, lng2 = pos1

    # 緯度経度をラジアンに変換
    phi1, phi2 = radians(lat1), radians(lat2)
    lam1, lam2 = radians(lng1), radians(lng2)

    # ハーバーサインを計算
    delta_phi = phi2 - phi1
    delta_lambda = lam2 - lam1
    a = sin(delta_phi / 2.0) ** 2 + cos(phi1) * cos(phi2) * sin(delta_lambda / 2.0) ** 2
    c = 2 * asin(sqrt(a))
    distance_kilometer = earth_radius_km * c
    distance_meter = distance_kilometer * 1000

    return distance_meter
