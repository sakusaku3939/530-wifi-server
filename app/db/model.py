from sqlalchemy import Column, Integer, String, Float
from .database import Base


class WiFiLocation(Base):
    __tablename__ = "wifi_locations"

    id = Column(Integer, primary_key=True, index=True)
    hashed_bssid = Column(String, unique=True, index=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    rssi = Column(Integer, nullable=False)
