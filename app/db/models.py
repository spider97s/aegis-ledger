import uuid

from sqlalchemy import (
    DECIMAL,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.types.user_role import UserRole


class User(Base):
    __tablename__ = "users"

    id = Column(
        "id",
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        unique=True,
        default=uuid.uuid4,
    )
    name = Column("username", String, nullable=False)
    cpf = Column("cpf", String, nullable=False, unique=True)
    password = Column("password", String, nullable=False)
    created_at = Column("created_at", DateTime, server_default=func.now())

    accounts = relationship("Account", back_populates="user")

    role: Mapped[UserRole] = mapped_column(
        SQLAlchemyEnum(UserRole, name="userrole"),
        nullable=False,
        default=UserRole.USER,
        server_default=UserRole.USER.value,  # valor padrão no banco
    )


class Account(Base):
    __tablename__ = "accounts"

    id = Column(
        "id",
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        unique=True,
        default=uuid.uuid4,
    )
    name = Column("account_name", String, nullable=False)
    balance = Column("balance", DECIMAL, nullable=False)
    created_at = Column("created_at", DateTime, server_default=func.now())
    updated_at = Column("updated_at", DateTime, onupdate=func.now())

    user_id = Column(
        "user_id", UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    user = relationship("User", back_populates="accounts")

    outgoing_transactions = relationship(
        "Transaction",
        foreign_keys="Transaction.source_account_id",
        back_populates="source_account",
    )
    incoming_transactions = relationship(
        "Transaction",
        foreign_keys="Transaction.destination_account_id",
        back_populates="destination_account",
    )


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(
        "id",
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        unique=True,
        default=uuid.uuid4,
    )
    type = Column("type_transaction", String, nullable=False)
    amount = Column("amount", DECIMAL(10, 2), nullable=False)
    created_at = Column("created_at", DateTime, server_default=func.now())

    source_account_id = Column(
        "source_account_id",
        UUID(as_uuid=True),
        ForeignKey("accounts.id"),
        nullable=True,
    )
    destination_account_id = Column(
        "destination_account_id",
        UUID(as_uuid=True),
        ForeignKey("accounts.id"),
        nullable=True,
    )
    source_account = relationship(
        "Account",
        foreign_keys=[source_account_id],
        back_populates="outgoing_transactions",
    )
    destination_account = relationship(
        "Account",
        foreign_keys=[destination_account_id],
        back_populates="incoming_transactions",
    )


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    __table_args__ = (
        UniqueConstraint(  # garante a unicidade da combinação dos 3 atributos, mesmo quando existe múltiplas instâncias do app em simultâneo
            "user_id", "operation", "key", name="uq_idempotency_user_operation_key"
        ),
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    key = Column(
        UUID(as_uuid=True),
        nullable=False,
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    operation = Column(
        String(50),
        nullable=False,
    )

    request_hash = Column(
        String(64),
        nullable=False,
    )

    response_body = Column(
        JSONB,
        nullable=True,
    )

    status_code = Column(
        Integer,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )
