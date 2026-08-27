from fastapi import FastAPI

from app.api.routes.user_routes import router as router_user
from app.api.routes.accounts_routes import router as router_account
from app.api.routes.transaction_routes import router as router_transaction
from app.api.routes.statement_routes import router as router_statement

app = FastAPI()

@app.get('/health-check')
def health_check():
    return 'Rodando e funcionando - Hello There'

app.include_router(router_user)
app.include_router(router_account)
app.include_router(router_transaction)
app.include_router(router_statement)