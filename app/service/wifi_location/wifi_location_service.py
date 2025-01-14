from sqlalchemy.orm import Session
from app.core import log
from app.repository import models
from sqlalchemy.exc import IntegrityError
from app.repository import schemas
from app.repository.schemas import WiFiLocation


class WiFiLocationService:
    def __init__(self, db: Session):
        self.db = db

    def get_all_wifi_locations(self):
        """全ての WiFiLocation データを取得"""
        locations = self.db.query(models.WiFiLocation).all()
        return [WiFiLocation.model_validate(location) for location in locations]

    def update_wifi_location(self, data: schemas.WiFiLocationCreate):
        """
        WiFiLocation データを作成または更新
        """
        try:
            with self.db.begin():  # トランザクション開始
                existing_location = self.db.query(models.WiFiLocation).filter(
                    models.WiFiLocation.hashed_bssid == data.hashed_bssid
                ).with_for_update().first()

                if existing_location:
                    # 新しい RSSI が高い場合のみ更新
                    if data.rssi > existing_location.rssi:
                        existing_location.latitude = data.latitude
                        existing_location.longitude = data.longitude
                        existing_location.rssi = data.rssi
                        log.i(f"Database: Updated WiFi location: {existing_location}")
                        self.db.flush()
                        return WiFiLocation.model_validate(existing_location)
                    else:
                        log.i(
                            f"Database: RSSI is not higher. No update performed. hashed_bssid: {existing_location.hashed_bssid}")
                        return WiFiLocation.model_validate(existing_location)

                new_location = model.WiFiLocation(
                    hashed_bssid=data.hashed_bssid,
                    latitude=data.latitude,
                    longitude=data.longitude,
                    rssi=data.rssi
                )
                self.db.add(new_location)
                self.db.flush()
                log.i(f"Database: Added new WiFi location: {new_location}")
                return WiFiLocation.model_validate(new_location)

        except IntegrityError:
            self.db.rollback()
            return None

    def reset_table(self):
        """WiFiLocation テーブルを削除して再作成"""
        models.WiFiLocation.__table__.drop(self.db.bind)
        log.i("Database: Dropped WiFiLocation table")
        self.db.commit()
        models.Base.metadata.create_all(bind=self.db.bind)
        log.i("Database: Created WiFiLocation table")
        self.db.commit()
