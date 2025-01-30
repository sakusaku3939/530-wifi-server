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
        locations = self.db.query(models.WiFiLocation).order_by(models.WiFiLocation.collection_id.asc()).all()
        return [WiFiLocation.model_validate(location) for location in locations]

    def get_all_wifi_locations_by_collection_id(self, collection_id: int):
        """指定された collection_id に対忋する全ての WiFiLocation データを取得"""
        locations = self.db.query(models.WiFiLocation).filter(
            models.WiFiLocation.collection_id == collection_id
        ).all()
        return [WiFiLocation.model_validate(location) for location in locations]

    def get_wifi_location_by_bssid(self, hashed_bssid: str):
        """hashed_bssid に対応する WiFiLocation データを取得"""
        max_collection_id = self.db.query(
            models.WiFiLocation.collection_id
        ).order_by(models.WiFiLocation.collection_id.desc()).limit(1).scalar()

        if max_collection_id is None:
            return []

        # hashed_bssid に該当するすべての WiFiLocation データを取得
        locations = self.db.query(models.WiFiLocation).filter(
            models.WiFiLocation.hashed_bssid == hashed_bssid
        ).all()

        # すべてのcollection_idに対して取得し、存在しない場合はNoneを返す
        results = []
        for i in range(0, max_collection_id + 1):
            location = next((loc for loc in locations if loc.collection_id == i), None)
            if location:
                results.append((WiFiLocation.model_validate(location), i))
            else:
                results.append((None, i))

        return results

    def update_wifi_locations(self, data_list: list[schemas.WiFiLocationCreate]):
        """
        複数の WiFiLocation データを作成または更新
        """
        try:
            updated_locations = []

            with self.db.begin():  # トランザクション開始
                for data in data_list:
                    existing_location = self.db.query(models.WiFiLocation).filter(
                        models.WiFiLocation.collection_id == data.collection_id,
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
                            collection_id=data.collection_id,
                        )
                        try:
                            self.db.add(new_location)
                            self.db.flush()
                            self.db.refresh(new_location)
                            log.i(f"Database: Added new WiFi location: {new_location}")
                            updated_locations.append(WiFiLocation.model_validate(new_location))
                        except IntegrityError as e:
                            self.db.rollback()
                            log.e(f"Database: IntegrityError occurred while adding new location. Error: {str(e)}")
                            raise e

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

    def delete_wifi_locations_by_collection_id(self, collection_id: int):
        """指定された collection_id に対応する WiFiLocation データを削除"""
        with self.db.begin():
            self.db.query(models.WiFiLocation).filter(
                models.WiFiLocation.collection_id == collection_id
            ).delete()
            log.i(f"Database: Deleted WiFi locations with collection_id {collection_id}")
            self.db.commit()
            return True
