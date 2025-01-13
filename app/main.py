from fastapi import FastAPI, Depends, HTTPException
from contextlib import asynccontextmanager
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from helper import log
from db import model, schemas, database


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.i("on_startup")
    with database.engine.connect():
        model.Base.metadata.create_all(bind=database.engine)
    yield
    log.i("on_shutdown")


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def root():
    return {"message": "Hello World"}


def lifespan(app: FastAPI):
    with database.engine.connect():
        model.Base.metadata.create_all(bind=database.engine)
    yield


@app.post("/wifi-locations/", response_model=schemas.WiFiLocation)
def create_or_update_wifi_location(data: schemas.WiFiLocationCreate, db_session: Session = Depends(database.get_db)):
    try:
        with db_session.begin():  # トランザクション開始
            # 既存エントリを検索
            existing_location = db_session.query(model.WiFiLocation).filter(
                model.WiFiLocation.hashed_bssid == data.hashed_bssid
            ).with_for_update().first()  # ロックを取得

            if existing_location:
                # 新しい RSSI が高い場合のみ更新
                if data.rssi > existing_location.rssi:
                    existing_location.latitude = data.latitude
                    existing_location.longitude = data.longitude
                    existing_location.rssi = data.rssi
                return existing_location

            # 新規作成
            new_location = model.WiFiLocation(
                hashed_bssid=data.hashed_bssid,
                latitude=data.latitude,
                longitude=data.longitude,
                rssi=data.rssi
            )
            db_session.add(new_location)
            log.i(f"Database: Added new WiFi location: {new_location}")
            return new_location
    except IntegrityError:
        db_session.rollback()
        raise HTTPException(status_code=400, detail="Transaction failed due to integrity error")


@app.get("/wifi-locations/", response_model=list[schemas.WiFiLocation])
def get_wifi_locations(db_session: Session = Depends(database.get_db)):
    return db_session.query(model.WiFiLocation).all()
