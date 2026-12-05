from fastapi import Depends, HTTPException, status

from app.auth.deps import get_current_user
from app.schemas.user import User
from app.types.user_role import UserRole


def require_role(*allowed_roles: UserRole):

    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Você não possui permissão para executar esta ação.",
            )

        return current_user

    return role_checker


require_authenticated = get_current_user

require_admin = require_role(UserRole.ADMIN)

require_user = require_role(
    UserRole.USER,
    UserRole.ADMIN,
)
