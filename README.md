# API de Extração de Vagas

API HTTP que recebe o texto bruto de um anúncio de emprego e devolve um
JSON estruturado com os campos extraídos por um LLM (llama3.2:3b via Ollama).

Projeto final — Inteligência Artificial II (2026).

---

## Estrutura do projeto

```
buscaEmprego/
├── main.py              # rotas FastAPI + abertura automática do frontend
├── schemas.py           # modelos Pydantic (fonte da verdade do formato)
├── prompts.py           # templates de prompt (Role + Few-shot CoT)
├── ollama_client.py     # cliente do LLM, tratamento de erros e retry
├── frontend.html        # interface web (abre automaticamente com uvicorn)
├── .env                 # variáveis de ambiente (NÃO commitar)
├── .env.example         # modelo do .env para novos colaboradores
├── exemplos/
│   └── anuncios.txt     # 6 anúncios de exemplo para teste
├── requirements.txt
└── README.md
```

---

## Pré-requisitos

- Python 3.11+
- Acesso ao servidor Ollama (AWS EC2 ou local)

---

## Configuração

### 1. Clone e crie o ambiente virtual

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux / Mac
python -m venv .venv
source .venv/bin/activate
```

### 2. Instale as dependências

```bash
pip install -r requirements.txt
```

### 3. Configure o `.env`

Copie o arquivo de exemplo e ajuste os valores:

```bash
# Windows
copy .env.example .env

# Linux / Mac
cp .env.example .env
```

Edite o `.env`:

```env
OLLAMA_URL=http://52.5.19.43:11434   # IP do seu EC2 (ou localhost:11434 se local)
OLLAMA_MODEL=llama3.2:3b
```

> O `.env` já está no `.gitignore` — nunca suba credenciais para o repositório.

---

## Como rodar

```bash
uvicorn main:app --reload
```

Ao subir, o navegador abre automaticamente em `http://localhost:8000` com o frontend.

---

## Como usar

### Opção 1 — Frontend (mais fácil)

1. Rode `uvicorn main:app --reload`
2. O navegador abre sozinho em `http://localhost:8000`
3. Cole o texto do anúncio no campo da esquerda (ou clique em um dos exemplos)
4. Clique em **Extrair campos**
5. O resultado aparece formatado à direita; clique em **Ver JSON bruto** para ver o JSON completo

### Opção 2 — Swagger UI (documentação interativa)

1. Rode a API
2. Acesse `http://localhost:8000/docs`
3. Expanda `POST /extrair` → **Try it out**
4. Preencha o corpo:

```json
{
  "texto": "Desenvolvedor Backend Python Pleno na TechCorp. Vaga 100% remota. Salário entre R$ 7.000 e R$ 10.000. Requisitos: Python, PostgreSQL, Docker. Benefícios: VR, plano de saúde."
}
```

5. Clique em **Execute** e veja o JSON retornado

### Opção 3 — Postman

| Campo | Valor |
|-------|-------|
| Método | `POST` |
| URL | `http://localhost:8000/extrair` |
| Headers | `Content-Type: application/json` |
| Body (raw → JSON) | `{"texto": "texto do anúncio aqui"}` |

Exemplo de body:

```json
{
  "texto": "Vaga: Tech Lead. Empresa: não divulgada. Híbrido com 2 dias presenciais em Curitiba. Salário: R$ 15.000 a R$ 22.000. Stack: Node.js, TypeScript, React, AWS."
}
```

### Opção 4 — curl (linha de comando)

```bash
curl -X POST http://localhost:8000/extrair \
  -H "Content-Type: application/json" \
  -d "{\"texto\": \"Analista de Dados Junior na DataSolutions, Belo Horizonte. Hibrido. Salario a combinar. Requisitos: SQL, Python, Power BI.\"}"
```

---

## Exemplo de resposta

Entrada:
```
Desenvolvedor Backend Python Pleno na TechCorp. Vaga 100% remota.
Salário entre R$ 7.000 e R$ 10.000. Requisitos: Python, PostgreSQL, Docker, FastAPI.
Benefícios: VR, VA, plano de saúde.
```

Saída:
```json
{
  "cargo": "Desenvolvedor Backend Python",
  "empresa": "TechCorp",
  "localidade": null,
  "modalidade": "remoto",
  "nivel": "pleno",
  "salario": { "min": 7000, "max": 10000 },
  "requisitos": ["Python", "PostgreSQL", "Docker", "FastAPI"],
  "beneficios": ["VR", "VA", "plano de saúde"]
}
```

---

## Campos extraídos

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `cargo` | `string` | Título da vaga (obrigatório) |
| `empresa` | `string \| null` | Empresa contratante |
| `localidade` | `string \| null` | Cidade ou UF |
| `modalidade` | `remoto \| hibrido \| presencial` | Modalidade de trabalho |
| `nivel` | `estagio \| junior \| pleno \| senior \| null` | Nível de senioridade |
| `salario` | `{min, max} \| null` | Faixa salarial em reais |
| `requisitos` | `string[]` | Habilidades exigidas |
| `beneficios` | `string[]` | Benefícios oferecidos |

Campos opcionais retornam `null` quando não declarados no anúncio.
**Inferir o que não está escrito é considerado erro de extração.**

---

## Tratamento de erros

| Situação | Status HTTP |
|----------|-------------|
| Anúncio estruturado com sucesso | `200 OK` |
| Ollama fora do ar / sem conexão | `503 Service Unavailable` |
| Timeout na resposta do LLM | `503 Service Unavailable` |
| JSON do modelo não bate com o schema | `422 Unprocessable Entity` |

Em caso de falha na validação, o cliente faz uma **re-tentativa automática**
com um prompt mais estrito antes de retornar erro.

---

## Decisões de prompt (iteração)

| Versão | Mudança | Motivação |
|--------|---------|-----------|
| v1 | Prompt base com 1 exemplo | Ponto de partida |
| v2 | +3 exemplos (sem salário, sem empresa, estágio) | Modelo inventava `null` como string |
| v3 | Instrução CoT "verifique campo por campo" + prompt estrito para retry | Reduziu invenção de dados em campos opcionais |

---

## Critérios de avaliação

| Critério | Peso |
|----------|------|
| Funcionamento ponta a ponta | 25% |
| Qualidade da extração | 30% |
| Robustez (erros, entradas estranhas) | 15% |
| Qualidade do prompt (iteração documentada) | 15% |
| Organização do código | 10% |
| Documentação | 5% |

---

## Entrega (Aula 22)

- Código completo no repositório
- README atualizado com decisões de prompt
- Apresentação de 10 minutos demonstrando o sistema funcionando
