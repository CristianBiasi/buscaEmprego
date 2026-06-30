"""Templates de prompt para extração de vagas.

Este é o arquivo onde a iteração de prompt acontece. O PROMPT_BASE usa
Role Prompting + Few-shot CoT conforme visto na Aula 15:
  - Role: analista de RH especializado
  - Few-shot: 4 exemplos cobrindo casos variados (com/sem salário,
    com/sem empresa, estagio, vaga sem localidade, ironia ausente...)
  - Chain-of-Thought leve: instrução de verificar antes de responder
  - Structured Output: format="json" é configurado no payload do Ollama

Iterações registradas:
  v1 - Prompt base com 1 exemplo. Problemas: modelo inventava salário quando
       não declarado, e usava "junior" para vagas sem nível.
  v2 - Adicionados 3 exemplos extras cobrindo: salário null, empresa null,
       estágio, e vaga técnica sênior completa. Melhora notável em null.
  v3 (atual) - Instrução explícita de Chain-of-Thought ("Verifique campo
       por campo") + exemplo com Tech Lead sem empresa divulgada.
"""


# ---------------------------------------------------------------------------
# Prompt principal (few-shot + CoT + role)
# ---------------------------------------------------------------------------

PROMPT_BASE = """Você é um analista de RH com 10 anos de experiência em estruturar informações de vagas técnicas. Sua única tarefa é extrair os campos abaixo do anúncio fornecido e retornar APENAS um JSON válido, sem nenhum texto antes ou depois.

Campos esperados:
- cargo (string, obrigatório): título exato da vaga
- empresa (string ou null): nome da empresa; null se não divulgado
- localidade (string ou null): cidade ou UF; null se não mencionada
- modalidade (string): exatamente "remoto", "hibrido" ou "presencial"
- nivel (string ou null): exatamente "estagio", "junior", "pleno" ou "senior"; null se não declarado
- salario (objeto ou null): {{"min": número ou null, "max": número ou null}}; null se não mencionado ou "a combinar"
- requisitos (lista de strings): habilidades/tecnologias exigidas; lista vazia [] se nenhuma
- beneficios (lista de strings): benefícios oferecidos; lista vazia [] se nenhum

Regras obrigatórias:
1. Use null para qualquer campo não declarado no texto — NUNCA invente.
2. "Salário a combinar" ou ausente → salario: null.
3. Verifique campo por campo antes de escrever o JSON final.

--- EXEMPLOS ---

Anúncio: "Desenvolvedor Python Pleno na DataCorp, São Paulo - híbrido. Salário R$ 8.000 a R$ 12.000. Requisitos: Python, SQL, Docker. Benefícios: VR, plano de saúde."
JSON: {{"cargo": "Desenvolvedor Python", "empresa": "DataCorp", "localidade": "São Paulo", "modalidade": "hibrido", "nivel": "pleno", "salario": {{"min": 8000, "max": 12000}}, "requisitos": ["Python", "SQL", "Docker"], "beneficios": ["VR", "plano de saúde"]}}

Anúncio: "Designer UX procurado pela startup BlueLab. Remoto. Sem informação de salário. Necessário portfólio em Figma e experiência com pesquisa de usuário."
JSON: {{"cargo": "Designer UX", "empresa": "BlueLab", "localidade": null, "modalidade": "remoto", "nivel": null, "salario": null, "requisitos": ["Figma", "pesquisa de usuário"], "beneficios": []}}

Anúncio: "TI Lopes contrata Estagiário de Engenharia de Dados. Presencial - Recife/PE. Bolsa-auxílio R$ 2.200. Estamos abertos a estudantes a partir do 4o período de Engenharia ou Ciência da Computação."
JSON: {{"cargo": "Estagiário de Engenharia de Dados", "empresa": "TI Lopes", "localidade": "Recife/PE", "modalidade": "presencial", "nivel": "estagio", "salario": {{"min": 2200, "max": null}}, "requisitos": [], "beneficios": []}}

Anúncio: "Vaga: Tech Lead. Empresa: não divulgada. Híbrido com 2 dias presenciais em Curitiba. Salário: R$ 15.000 a R$ 22.000 + bônus anual. Stack: Node.js, TypeScript, React, GraphQL, AWS. Benefícios: home office subsidiado, gympass, equipamento Apple, 30 dias de férias."
JSON: {{"cargo": "Tech Lead", "empresa": null, "localidade": "Curitiba", "modalidade": "hibrido", "nivel": null, "salario": {{"min": 15000, "max": 22000}}, "requisitos": ["Node.js", "TypeScript", "React", "GraphQL", "AWS"], "beneficios": ["home office subsidiado", "gympass", "equipamento Apple", "30 dias de férias"]}}

--- FIM DOS EXEMPLOS ---

Agora extraia o anúncio abaixo. Verifique campo por campo antes de gerar o JSON.

Anúncio: "{texto}"
JSON:"""


# ---------------------------------------------------------------------------
# Prompt de re-tentativa (mais restrito, usado quando a validação Pydantic
# falha na primeira tentativa)
# ---------------------------------------------------------------------------

PROMPT_ESTRITO = """Você é um extrator de dados. Retorne SOMENTE o JSON abaixo, sem explicações, sem markdown, sem texto adicional.

Schema obrigatório:
{{
  "cargo": "<string>",
  "empresa": "<string ou null>",
  "localidade": "<string ou null>",
  "modalidade": "<'remoto' | 'hibrido' | 'presencial'>",
  "nivel": "<'estagio' | 'junior' | 'pleno' | 'senior' | null>",
  "salario": {{"min": <número ou null>, "max": <número ou null>}} ou null,
  "requisitos": ["<string>", ...],
  "beneficios": ["<string>", ...]
}}

Regras: null para campos não declarados. Não invente.

Anúncio: "{texto}"
JSON:"""


def montar_prompt(texto: str) -> str:
    """Monta o prompt principal (few-shot + CoT)."""
    return PROMPT_BASE.format(texto=texto)


def montar_prompt_estrito(texto: str) -> str:
    """Prompt de re-tentativa — mais restrito, menos criativo."""
    return PROMPT_ESTRITO.format(texto=texto)
