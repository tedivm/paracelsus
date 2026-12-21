from sqlalchemy import ForeignKey, Integer, MetaData
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

metadata_obj = MetaData(schema="MySchema")


class Base(DeclarativeBase):
    metadata = metadata_obj


class Foo(Base):
    __tablename__ = "foo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)


class Bar(Base):
    __tablename__ = "bar"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    foo_id: Mapped[int] = mapped_column(Integer, ForeignKey("foo.id"), nullable=False)
