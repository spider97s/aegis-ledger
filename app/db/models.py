from sqlalchemy import Column, String, ForeignKey, DateTime, DECIMAL, func
from sqlalchemy.orm import relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    name = Column("username", String, nullable=False)
    cpf = Column(String, nullable=False, unique=True)
    password = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    accounts = relationship("Account", back_populates="user")


class Account(Base):
    __tablename__ = "accounts"

    id = Column(String, primary_key=True)
    name = Column("account_name", String, nullable=False)
    balance = Column(DECIMAL, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    user_id = Column(ForeignKey("users.id"), nullable=False)

    user = relationship("User", back_populates="accounts")