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

    def get_wifi_location_by_bssid(self, hashed_bssid: str):
        """hashed_bssid に対応する WiFiLocation データを取得"""
        location = self.db.query(models.WiFiLocation).filter(
            models.WiFiLocation.hashed_bssid == hashed_bssid
        ).first()
        return WiFiLocation.model_validate(location) if location else None

    def update_wifi_locations(self, data_list: list[schemas.WiFiLocationCreate]):
        """
        複数の WiFiLocation データを作成または更新
        """
        try:
            updated_locations = []

            with self.db.begin():  # トランザクション開始
                for data in data_list:
                    existing_location = self.db.query(models.WiFiLocation).filter(
                        models.WiFiLocation.hashed_bssid == data.hashed_bssid
                    ).with_for_update().first()

                    if existing_location:
                        existing_location.latitude = data.latitude
                        existing_location.longitude = data.longitude
                        log.i(f"Database: Updated WiFi location: {existing_location}")
                        self.db.flush()

                        updated_locations.append(WiFiLocation.model_validate(existing_location))
                    else:
                        new_location = models.WiFiLocation(
                            hashed_bssid=data.hashed_bssid,
                            latitude=data.latitude,
                            longitude=data.longitude,
                        )
                        self.db.add(new_location)
                        self.db.flush()
                        log.i(f"Database: Added new WiFi location: {new_location}")

                        updated_locations.append(WiFiLocation.model_validate(new_location))

            return updated_locations  # 成功した全ての更新/追加されたデータを返す

        except IntegrityError:
            self.db.rollback()
            log.e("Database: IntegrityError occurred. Rolled back transaction.")
            return None

    def reset_table(self):
        """WiFiLocation テーブルを削除して再作成"""
        models.WiFiLocation.__table__.drop(self.db.bind)
        log.i("Database: Dropped WiFiLocation table")
        self.db.commit()
        models.Base.metadata.create_all(bind=self.db.bind)
        log.i("Database: Created WiFiLocation table")
        self.db.commit()
