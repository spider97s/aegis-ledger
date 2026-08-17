from fastapi import FastAPI


app = FastAPI()

@app.get('/health-check')
def health_check():
    return 'Rodando e funcionando - Hello There'