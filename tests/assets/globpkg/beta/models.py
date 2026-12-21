from example.base import Base
from sqlalchemy import Column, Integer, String


class GlobBeta(Base):
    __tablename__ = "glob_beta"

    id = Column(Integer, primary_key=True)
    name = Column(String(100))
