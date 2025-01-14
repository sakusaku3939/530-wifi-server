from pydantic import BaseModel, ConfigDict


class WiFiLocationBase(BaseModel):
    hashed_bssid: str
    latitude: float
    longitude: float
    rssi: int

    model_config = ConfigDict(from_attributes=True)


class WiFiLocationCreate(WiFiLocationBase):
    """新規作成用のスキーマ"""
    pass


class WiFiLocation(WiFiLocationBase):
    """データベースから取得するためのスキーマ"""
    id: int
