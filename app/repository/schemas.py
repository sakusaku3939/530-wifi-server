from pydantic import BaseModel, ConfigDict


class WiFiLocationBase(BaseModel):
    hashed_bssid: str
    latitude: float
    longitude: float

    model_config = ConfigDict(from_attributes=True)


class WiFiLocationCreate(WiFiLocationBase):
    """新規作成用のスキーマ"""
    collection_id: int
    pass


class WiFiLocation(WiFiLocationBase):
    """データベースから取得するためのスキーマ"""
    id: int
    collection_id: int
