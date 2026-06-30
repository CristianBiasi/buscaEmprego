"""Cliente para o servidor Ollama.

Isola toda a comunicação com o LLM. O resto da aplicação só chama
extrair_vaga() e recebe um objeto Vaga validado (ou um ErroExtracao).
"""
import os
import requests
from pydantic import ValidationError
from dotenv import load_dotenv

from schemas import Vaga
from prompts import montar_prompt

# Carrega variáveis do arquivo .env (se existir)
load_dotenv()

# Cole aqui a URL do seu endpoint Ollama
# (Outputs do CloudFormation -> EndpointUrl)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://52.5.19.43:11434")
# Modelo carregado no stack (não precisa mudar)
MODELO = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
TIMEOUT_SEGUNDOS = 120


class ErroExtracao(Exception):
    """Erro genérico de extração. Será mapeado para HTTP 422/503 em main.py."""


def extrair_vaga(texto: str) -> Vaga:
    """Recebe o texto de um anúncio e devolve uma Vaga validada.

    Levanta ErroExtracao em caso de falha de comunicação, JSON inválido,
    ou validação Pydantic falhar.
    """
    prompt = montar_prompt(texto)
    payload = {
        "model": MODELO,
        "prompt": prompt,
        "stream": False,
        "format": "json",
    }

    try:
        resposta = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=TIMEOUT_SEGUNDOS,
        )
        resposta.raise_for_status()
    except requests.Timeout as e:
        raise ErroExtracao(
            f"Timeout ao aguardar resposta do Ollama (limite: {TIMEOUT_SEGUNDOS}s). "
            "O modelo pode estar sobrecarregado ou o anúncio é muito longo."
        ) from e
    except requests.ConnectionError as e:
        raise ErroExtracao(
            f"Não foi possível conectar ao Ollama em {OLLAMA_URL}. "
            "Verifique se o serviço está no ar."
        ) from e
    except requests.HTTPError as e:
        raise ErroExtracao(
            f"Ollama retornou status de erro HTTP {resposta.status_code}: {e}"
        ) from e
    except requests.RequestException as e:
        raise ErroExtracao(f"Falha inesperada ao chamar Ollama: {e}") from e

    json_cru = resposta.json().get("response", "")

    # Tenta validar. Se falhar, tenta uma segunda vez com prompt mais explícito
    # antes de desistir definitivamente.
    try:
        return Vaga.model_validate_json(json_cru)
    except (ValidationError, ValueError):
        pass  # segue para a re-tentativa abaixo

    # Re-tentativa com instrução mais restrita
    from prompts import montar_prompt_estrito
    payload["prompt"] = montar_prompt_estrito(texto)
    try:
        resposta2 = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=TIMEOUT_SEGUNDOS,
        )
        resposta2.raise_for_status()
        json_cru2 = resposta2.json().get("response", "")
        return Vaga.model_validate_json(json_cru2)
    except (requests.RequestException, ValueError) as e:
        raise ErroExtracao(
            f"Falha na re-tentativa de chamada ao Ollama: {e}"
        ) from e
    except ValidationError as e:
        raise ErroExtracao(
            f"Modelo retornou JSON que não bate com o schema Vaga (após re-tentativa): {e}"
        ) from e
