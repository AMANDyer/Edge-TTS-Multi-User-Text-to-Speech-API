from sqlalchemy import Column, Integer, String, BigInteger, DateTime, ForeignKey, func
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from app.config import settings

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    api_key = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(180), nullable=True)
    monthly_limit_chars = Column(BigInteger, default=settings.DEFAULT_MONTHLY_CHAR_LIMIT)
    created_at = Column(DateTime, server_default=func.current_timestamp())

    logs = relationship("UsageLog", back_populates="user")


class UsageLog(Base):
    __tablename__ = "usage_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    requested_at = Column(DateTime, server_default=func.current_timestamp())
    input_text = Column(String(4000), nullable=False)   # or use Text() if very long texts
    characters = Column(BigInteger, default=0)
    voice = Column(String(80), default="en-US-AriaNeural")
    file_size_bytes = Column(BigInteger, default=0)
    success = Column(String(20), default="ok")

    user = relationship("User", back_populates="logs")


# ────────────────────────────────────────────────
# Engine + session

engine = create_async_engine(settings.DATABASE_URL, echo=False, pool_recycle=3600)

async_session = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def get_db():
    """FastAPI dependency"""
    async with async_session() as session:
        yield session