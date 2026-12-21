from example.base import Base
from sqlalchemy import Column, Integer, String


class GlobAlpha(Base):
    __tablename__ = "glob_alpha"

    id = Column(Integer, primary_key=True)
    name = Column(String(100))
