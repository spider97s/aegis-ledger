import uuid
from decimal import Decimal
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.core.database_errors import translate_database_error
from app.core.idempotency import generate_transaction_hash
from app.db.models import Account
from app.exceptions.account import AccountNotFoundError, AccountOwnershipError
from app.exceptions.idempotency import IdempotencyConflictError, IdempotencyStateError
from app.exceptions.transaction import InvalidDestinationAccountError
from app.repository.idempotency import IdempotencyRepository
from app.repository.transaction import TransactionRepository
from app.schemas.transaction import Transaction, TransactionOutput
from app.types.transactionType import TransactionType


class TransactionUseCase:
    def __init__(
        self,
        repository: TransactionRepository,
        idempotency_repository: IdempotencyRepository | None = None,
    ):
        self.repository = repository
        self.db_session = repository.db_session
        self.idempotency_repository = (
            idempotency_repository
            if idempotency_repository is not None
            else IdempotencyRepository(self.db_session)
        )
        if self.idempotency_repository.db_session is not self.db_session:
            raise ValueError("Os repositories devem compartilhar a mesma sessão")
        self.replayed = False

    def transfer(
        self,
        source_account_id: UUID,
        destination_account_id: UUID,
        amount: Decimal,
        user_id: UUID,
        idempotency_key: UUID,
    ) -> TransactionOutput:
        return self._execute(
            operation="transfer",
            transaction_type=TransactionType.TRANSFER,
            source_account_id=source_account_id,
            destination_account_id=destination_account_id,
            amount=amount,
            user_id=user_id,
            idempotency_key=idempotency_key,
        )

    def deposit(
        self,
        source_account_id: UUID,
        amount: Decimal,
        user_id: UUID,
        idempotency_key: UUID,
    ) -> TransactionOutput:
        return self._execute(
            operation="deposit",
            transaction_type=TransactionType.DEPOSIT,
            source_account_id=source_account_id,
            amount=amount,
            user_id=user_id,
            idempotency_key=idempotency_key,
        )

    def withdraw(
        self,
        source_account_id: UUID,
        amount: Decimal,
        user_id: UUID,
        idempotency_key: UUID,
    ) -> TransactionOutput:
        return self._execute(
            operation="withdraw",
            transaction_type=TransactionType.WITHDRAW,
            source_account_id=source_account_id,
            amount=amount,
            user_id=user_id,
            idempotency_key=idempotency_key,
        )

    def _execute(
        self,
        *,
        operation: str,
        transaction_type: TransactionType,
        source_account_id: UUID,
        amount: Decimal,
        user_id: UUID,
        idempotency_key: UUID,
        destination_account_id: UUID | None = None,
    ) -> TransactionOutput:
        self.replayed = False
        try:
            if operation == "transfer" and destination_account_id is None:
                raise InvalidDestinationAccountError()
            transaction = Transaction(
                id=uuid.uuid4(),
                type=transaction_type,
                amount=amount,
                source_account_id=source_account_id,
                destination_account_id=destination_account_id,
            )
            scope = {
                "key": idempotency_key,
                "user_id": user_id,
                "operation": operation,
            }
            request_hash = generate_transaction_hash(
                operation=operation,
                source_account_id=source_account_id,
                destination_account_id=destination_account_id,
                amount=transaction.amount,
            )

            # Reserve antes de bloquear contas. Outra requisição com a mesma
            # chave aguardará o commit/rollback na restrição UNIQUE.
            reserved = self.idempotency_repository.reserve(
                **scope, request_hash=request_hash
            )
            record = self.idempotency_repository.get(**scope)
            if record is None:
                raise IdempotencyStateError(details={"reason": "missing_record"})

            if not reserved:
                if record.request_hash != request_hash:
                    raise IdempotencyConflictError()
                # Não divulga operações de contas que o usuário deixou de possuir.
                account = self.repository._get_acc_by_id(id=source_account_id)
                self._validate_account_owner(account, user_id)
                if record.completed_at is None:
                    raise IdempotencyStateError(
                        details={"reason": "missing_completed_at"}
                    )
                if record.response_body is None:
                    raise IdempotencyStateError(
                        details={"reason": "missing_response_body"}
                    )
                if record.status_code != 200:
                    reason = (
                        "missing_status_code"
                        if record.status_code is None
                        else "invalid_status_code"
                    )
                    raise IdempotencyStateError(details={"reason": reason})
                try:
                    response = TransactionOutput.model_validate(record.response_body)
                except ValidationError as exc:
                    raise IdempotencyStateError(
                        details={"reason": "invalid_response_body"}
                    ) from exc
                self.db_session.commit()
                self.replayed = True
                return response

            accounts = self.repository.lock_accounts(
                source_account_id, destination_account_id
            )
            self._validate_account_owner(accounts.get(source_account_id), user_id)
            execute = {
                "deposit": self.repository.deposit,
                "withdraw": self.repository.withdraw,
                "transfer": self.repository.transfer,
            }[operation]
            response = execute(transaction=transaction, accounts=accounts)
            self.idempotency_repository.complete(
                record=record,
                response_body=response.model_dump(mode="json"),
                status_code=200,
            )
            # A sessão pode ter iniciado por causa da autenticação (autobegin).
            # Não usamos session.begin() em uma sessão já transacionada.
            self.db_session.commit()
            return response

        except SQLAlchemyError as exc:
            self.db_session.rollback()
            raise translate_database_error(exc) from exc
        except Exception:
            self.db_session.rollback()
            raise

    @staticmethod
    def _validate_account_owner(account: Account | None, user_id: UUID) -> None:
        if not account:
            raise AccountNotFoundError()
        if account.user_id != user_id:
            raise AccountOwnershipError()
