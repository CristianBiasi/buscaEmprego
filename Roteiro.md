# Roteiro de Apresentação — API de Extração de Vagas

**Disciplina:** Inteligência Artificial II  
**Tempo:** ~10 minutos  
**Integrantes:** Pessoa 1 · Pessoa 2 · Pessoa 3

---

## Antes de começar (preparação, não fala para a turma)

- [ ] API rodando: `uvicorn main:app --reload` (o navegador abre sozinho)
- [ ] Postman aberto com a requisição pronta
- [ ] Frontend visível no navegador (`http://localhost:8000`)
- [ ] VS Code aberto nos arquivos `prompts.py` e `ollama_client.py`

---

## Pessoa 1 — O problema e a arquitetura (≈ 3 min)

### O que falar

> "O projeto resolve um problema prático: anúncios de vaga chegam em texto livre, com formatos completamente diferentes. Nosso sistema lê esse texto e devolve sempre o mesmo JSON estruturado, independente de como o anúncio foi escrito."

Explique o fluxo em voz alta apontando para o código ou um desenho:

```
Texto do anúncio
      ↓
  POST /extrair   (FastAPI — main.py)
      ↓
  Monta o prompt  (prompts.py)
      ↓
  Ollama na AWS   (llama3.2:3b rodando em EC2)
      ↓
  JSON cru do modelo
      ↓
  Validação Pydantic  (schemas.py)
      ↓
  JSON estruturado devolvido ao cliente
```

> "Cada arquivo tem uma responsabilidade única: `main.py` cuida só do HTTP, `schemas.py` define o formato, `prompts.py` é onde iteramos o prompt, e `ollama_client.py` isola a chamada ao modelo."

### Mostre rapidamente o `schemas.py`

Abra o arquivo e aponte:

> "Aqui está o contrato do sistema. A classe `Vaga` define exatamente o que esperamos receber: cargo obrigatório, empresa e localidade opcionais, modalidade como enum com três valores possíveis, salário como objeto aninhado. Se o modelo devolver algo fora disso, o Pydantic rejeita antes de chegar no cliente."

### Ponto de destaque para falar

> "Usamos o Ollama rodando numa instância EC2 na AWS, com o modelo `llama3.2:3b`. A URL e o modelo ficam num arquivo `.env` — não ficam fixos no código, o que é uma boa prática de segurança e facilita trocar o ambiente."

---

## Pessoa 2 — O prompt e as técnicas da aula (≈ 3 min)

### O que falar

> "A qualidade da extração depende quase inteiramente do prompt. Aplicamos as três técnicas vistas na Aula 15."

Abra o `prompts.py` e aponte cada parte enquanto fala:

**Role Prompting** — aponte a primeira linha do prompt:
> "Começamos definindo quem o modelo é: 'analista de RH com 10 anos de experiência'. Isso aproxima o vocabulário do domínio e foca o modelo na tarefa."

**Few-shot CoT** — aponte os quatro exemplos:
> "Passamos quatro exemplos resolvidos antes do anúncio real. Cada exemplo cobre um caso diferente: vaga completa com salário, vaga sem localidade, estágio, e empresa não divulgada. Isso ensina o modelo a lidar com campos ausentes sem inventar."

**Chain-of-Thought** — aponte a instrução no final do prompt:
> "Adicionamos a instrução 'verifique campo por campo antes de gerar o JSON'. Isso força o modelo a raciocinar antes de responder — é a técnica de Chain-of-Thought. Sem ela, o modelo tendia a inventar salário quando não estava declarado."

**Structured Output** — aponte o `format: "json"` no `ollama_client.py`:
> "O parâmetro `format: 'json'` no payload do Ollama garante que a saída é JSON sintaticamente válido — sem texto antes ou depois, sem aspas erradas. O Pydantic então valida se os campos e tipos estão corretos."

### Fale sobre a iteração

> "Fizemos três versões do prompt. Na v1, com um só exemplo, o modelo inventava salário quando não havia. Na v2, adicionamos exemplos cobrindo campos nulos. Na v3, adicionamos o Chain-of-Thought. Cada versão está documentada no `prompts.py` e no README."

### Ponto de destaque para falar

> "Se a validação Pydantic falhar na primeira tentativa, o sistema faz uma re-tentativa automática com um prompt mais estrito — que coloca o schema diretamente no texto. Isso aumenta a robustez sem precisar tratar manualmente cada tipo de erro do modelo."

---

## Pessoa 3 — Demonstração ao vivo (≈ 4 min)

### Parte 1 — Frontend (1 min)

Com o navegador aberto em `http://localhost:8000`:

> "Quando subimos a API com `uvicorn main:app --reload`, o navegador abre automaticamente nessa tela."

1. Clique no botão **"Backend Pleno"** para carregar o exemplo
2. Clique em **Extrair campos**
3. Enquanto processa:
   > "A requisição vai para nossa API local, que monta o prompt e manda para o Ollama na AWS. O modelo processa e devolve o JSON."
4. Quando aparecer o resultado:
   > "Aqui os campos já formatados. Posso clicar em 'Ver JSON bruto' para ver exatamente o que o modelo retornou."
5. Clique em **Ver JSON bruto** e mostre o JSON

---

### Parte 2 — Postman (1,5 min)

Abra o Postman com a requisição configurada:

| Campo | Valor |
|-------|-------|
| Método | `POST` |
| URL | `http://localhost:8000/extrair` |
| Header | `Content-Type: application/json` |

Cole este body e explique cada parte antes de enviar:

```json
{
  "texto": "Oportunidade Júnior na DataSolutions. Cidade: Belo Horizonte/MG. Modalidade híbrida. Buscamos Analista de Dados em início de carreira. Salário a combinar. Conhecimentos desejados: SQL, Excel avançado, Python básico, Power BI. Oferecemos: vale-refeição e plano odontológico."
}
```

> "Esse anúncio tem dois casos interessantes: nível júnior declarado implicitamente como 'início de carreira', e salário a combinar — que deve virar `null`, não um número inventado."

Clique em **Send** e mostre a resposta:

> "Reparem que `salario` veio como `null`, e `nivel` veio como `junior` — o modelo interpretou 'início de carreira' corretamente."

---

### Parte 3 — Caso de borda (1 min)

Ainda no Postman, troque o body por um anúncio incompleto:

```json
{
  "texto": "Empresa contrata desenvolvedor. Enviar currículo para rh@empresa.com."
}
```

> "Esse anúncio não tem quase nada. Vamos ver o que o modelo faz."

Envie e mostre o resultado:

> "O modelo extraiu o mínimo que conseguiu sem inventar. Campos como empresa, localidade, salário e nível vieram como `null` — exatamente o comportamento esperado."

---

### Parte 4 — Swagger (30 seg, opcional se sobrar tempo)

> "Para quem quiser testar sem Postman, a FastAPI gera documentação interativa automaticamente em `http://localhost:8000/docs`. Dá para executar qualquer endpoint direto pelo navegador."

---

## Frase de encerramento (qualquer pessoa)

> "O sistema funciona ponta a ponta: recebe texto livre, aplica as técnicas de prompt engineering da Aula 15, valida a saída com Pydantic, e devolve JSON estruturado pronto para ser consumido por qualquer sistema. As configurações ficam no `.env`, o prompt é versionado e documentado, e o código está separado por responsabilidade."

---

## Resumo rápido — quem fala o quê

| | Pessoa 1 | Pessoa 2 | Pessoa 3 |
|--|----------|----------|----------|
| **Tema** | Problema + Arquitetura | Prompt Engineering | Demo ao vivo |
| **Arquivos** | `main.py`, `schemas.py` | `prompts.py`, `ollama_client.py` | Postman, Frontend, Swagger |
| **Conceitos** | FastAPI, Pydantic, `.env` | Role, Few-shot, CoT, Structured Output | Casos normais e de borda |
| **Tempo** | ~3 min | ~3 min | ~4 min |
