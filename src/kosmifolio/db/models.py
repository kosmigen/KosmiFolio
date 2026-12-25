from sqlalchemy import JSON, Float, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class FundHistoryCache(Base):
    __tablename__ = "fund_history_cache"

    code: Mapped[str] = mapped_column(String(6), primary_key=True)
    cached_at: Mapped[float] = mapped_column(Float, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)


class AnalysisSnapshot(Base):
    __tablename__ = "analysis_snapshots"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    created_at: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)


class WatchlistFund(Base):
    __tablename__ = "watchlist_funds"

    code: Mapped[str] = mapped_column(String(6), primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    added_at: Mapped[str] = mapped_column(String(40))
    note: Mapped[str] = mapped_column(String(300))
    error: Mapped[str | None] = mapped_column(String(300))


class ScreeningSnapshot(Base):
    __tablename__ = "screening_snapshots"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    created_at: Mapped[str] = mapped_column(String(40), index=True)
    payload: Mapped[dict] = mapped_column(JSON)
