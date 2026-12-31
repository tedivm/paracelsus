from sqlalchemy import Column, Enum, Integer, MetaData, Table

metadata = MetaData()

posts = Table(
    "posts",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("status", Enum("draft", "review", "published", "archived", name="post_status"), nullable=False),
)
