from example.base import Base
from sqlalchemy import Column, Integer, String


class GlobRoot(Base):
    __tablename__ = "glob_root"

    id = Column(Integer, primary_key=True)
    name = Column(String(100))
