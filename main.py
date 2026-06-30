"""API HTTP da extração de vagas.

Sobe com:
    uvicorn main:app --reload

Documentação interativa: http://localhost:8000/docs
"""
import threading
import webbrowser
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from schemas import RequestExtracao, Vaga
from ollama_client import extrair_vaga, ErroExtracao


app = FastAPI(
    title="API de Extração de Vagas",
    description="Extrai campos estruturados de anúncios de vagas usando LLM.",
    version="0.1.0",
)


@app.on_event("startup")
def abrir_frontend():
    """Abre o frontend no navegador padrão quando a API sobe."""
    def _abrir():
        webbrowser.open("http://localhost:8000/")
    # Pequeno delay para o servidor terminar de subir antes de abrir
    threading.Timer(1.0, _abrir).start()


@app.get("/", response_class=FileResponse)
def raiz():
    """Serve o frontend HTML."""
    return FileResponse(Path(__file__).parent / "frontend.html")


@app.post("/extrair", response_model=Vaga)
def extrair(pedido: RequestExtracao) -> Vaga:
    """Recebe o texto de um anúncio e devolve a vaga estruturada.

    Retorna 422 se o modelo não conseguir estruturar a resposta.
    """
    try:
        return extrair_vaga(pedido.texto)
    except ErroExtracao as e:
        mensagem = str(e)
        # Erros de conectividade/timeout → 503 Service Unavailable
        if any(p in mensagem for p in ("Timeout", "conectar", "Falha ao chamar", "Falha inesperada")):
            raise HTTPException(status_code=503, detail=mensagem)
        # Erros de schema/validação → 422 Unprocessable Entity
        raise HTTPException(status_code=422, detail=mensagem)
