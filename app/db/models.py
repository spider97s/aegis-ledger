from sqlalchemy import Column, String, ForeignKey, DateTime, DECIMAL, func
from sqlalchemy.orm import relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column('id', String, primary_key=True, nullable=False, unique=True)
    name = Column('username', String, nullable=False)
    cpf = Column('cpf', String, nullable=False, unique=True)
    password = Column('password', String, nullable=False)
    created_at = Column('created_at', DateTime, server_default=func.now())

    accounts = relationship("Account", back_populates="user")
    

class Account(Base):
    __tablename__ = "accounts"

    id = Column('id', String, primary_key=True, nullable=False, unique=True)
    name = Column('account_name', String, nullable=False)
    balance = Column('balance', DECIMAL, nullable=False)
    created_at = Column('created_at', DateTime, server_default=func.now())
    updated_at = Column('updated_at', DateTime, onupdate=func.now())

    user_id = Column('user_id', ForeignKey("users.id"), nullable=False)

    user = relationship("User", back_populates="accounts")
    transactions = relationship("Transaction", back_populates="account")

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column('id', String, primary_key=True, nullable=False, unique=True)
    type = Column('type_transaction', String, nullable=False)
    amount = Column('amount', DECIMAL, nullable=False)

    account_id = Column("user_id", ForeignKey("accounts.id"), nullable=False)

    account = relationship("Account", back_populates="transactions")