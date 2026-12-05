from uuid import UUID

from fastapi import HTTPException, status

from app.repository.admin import AdminRepository


class AdminUseCases:

    def __init__(self, repository: AdminRepository):
        self.repository = repository

    def get_users(self, offset: int = 0, limit: int = 20):
        return self.repository.get_users(
            offset=offset,
            limit=limit,
        )

    def get_user(self, user_id: UUID):
        user = self.repository.get_user_by_id(
            user_id=user_id,
        )

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado.",
            )

        return user

    def get_accounts(self, offset: int = 0, limit: int = 20):
        return self.repository.get_accounts(
            offset=offset,
            limit=limit,
        )

    def get_account(self, account_id: UUID):
        account = self.repository.get_account_by_id(
            account_id=account_id,
        )

        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conta não encontrada.",
            )

        return account

    def get_transactions(self, offset: int = 0, limit: int = 20):
        return self.repository.get_transactions(
            offset=offset,
            limit=limit,
        )

    def get_transaction(self, transaction_id: UUID):
        transaction = self.repository.get_transaction_by_id(
            transaction_id=transaction_id,
        )

        if transaction is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transação não encontrada.",
            )

        return transaction