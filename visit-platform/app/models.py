from datetime import datetime
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, Boolean, JSON, UniqueConstraint, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

LANGS = ("ko", "en", "zh")
CATEGORIES = ("server", "memory", "cpu", "gpu")


def now():
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    pw_hash: Mapped[str] = mapped_column(String(200))
    company: Mapped[str] = mapped_column(String(200), default="")
    country: Mapped[str] = mapped_column(String(100), default="")
    lang: Mapped[str] = mapped_column(String(5), default="ko")
    role: Mapped[str] = mapped_column(String(10), default="buyer")      # buyer | staff
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending | approved | rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(10), index=True)
    title_ko: Mapped[str] = mapped_column(String(300))
    title_en: Mapped[str] = mapped_column(String(300), default="")
    title_zh: Mapped[str] = mapped_column(String(300), default="")
    specs: Mapped[dict] = mapped_column(JSON, default=dict)
    search: Mapped[str] = mapped_column(Text, default="")
    note_ko: Mapped[str] = mapped_column(Text, default="")   # 고객에게 보이는 비고
    note_en: Mapped[str] = mapped_column(Text, default="")
    note_zh: Mapped[str] = mapped_column(Text, default="")
    internal_note: Mapped[str] = mapped_column(Text, default="")  # 직원 전용. 절대 고객 화면에 안 나감
    qty: Mapped[int] = mapped_column(Integer, default=1)
    price: Mapped[int | None] = mapped_column(Integer, nullable=True)  # None = 가격문의 (VAT 별도, 원화)
    status: Mapped[str] = mapped_column(String(12), default="draft", index=True)
    # draft | published | negotiating | agreed | sold | hidden
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)
    photos: Mapped[list["Photo"]] = relationship(order_by="Photo.pos", cascade="all, delete-orphan")

    def title(self, lang):
        return getattr(self, f"title_{lang}", "") or self.title_ko

    def note(self, lang):
        return getattr(self, f"note_{lang}", "") or self.note_ko


class Photo(Base):
    __tablename__ = "photos"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)
    thumb: Mapped[bytes] = mapped_column(LargeBinary)
    pos: Mapped[int] = mapped_column(Integer, default=0)


class ThreadPhoto(Base):
    """고객 요청(실물사진)에 직원이 올려준 사진. 해당 고객과 직원만 볼 수 있다."""
    __tablename__ = "thread_photos"
    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[int] = mapped_column(ForeignKey("threads.id"), index=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)
    thumb: Mapped[bytes] = mapped_column(LargeBinary)
    pos: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Wish(Base):
    __tablename__ = "wishes"
    __table_args__ = (UniqueConstraint("user_id", "product_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)


class Thread(Base):
    """가격 제안(offer)·문의(inquiry)·실물사진 요청(photo) 하나."""
    __tablename__ = "threads"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))                 # offer | inquiry
    unit_price: Mapped[int | None] = mapped_column(Integer, nullable=True)
    qty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(12), default="pending")
    # offer: pending|countered|accepted|rejected  /  inquiry: open|answered
    counter_price: Mapped[int | None] = mapped_column(Integer, nullable=True)
    staff_unread: Mapped[bool] = mapped_column(Boolean, default=True)
    buyer_unread: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)
    product: Mapped[Product] = relationship()
    buyer: Mapped[User] = relationship()
    messages: Mapped[list["Message"]] = relationship(order_by="Message.id", cascade="all, delete-orphan")
    photos: Mapped[list["ThreadPhoto"]] = relationship(order_by="ThreadPhoto.id", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[int] = mapped_column(ForeignKey("threads.id"), index=True)
    sender: Mapped[str] = mapped_column(String(10))   # buyer | staff
    orig: Mapped[str] = mapped_column(Text)
    lang: Mapped[str] = mapped_column(String(5))
    texts: Mapped[dict] = mapped_column(JSON, default=dict)  # {"ko": "...", "en": "..."} 번역본
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

    def text_for(self, lang):
        if lang == self.lang:
            return self.orig, False
        t = (self.texts or {}).get(lang)
        return (t, True) if t else (self.orig, False)
