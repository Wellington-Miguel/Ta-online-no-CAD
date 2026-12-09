# Tá online no CAD?

App em Streamlit para saber se alguém está com a montagem do CAD da equipe aberta.
Quem entra fica registrado em uma planilha do Google Sheets (aba `sessoes`) com nome,
entrada, saída e motivo (`saiu` ou `expirou`).

## Configuração (uma vez)

1. **Planilha:** crie uma planilha nova no Google Sheets e copie o ID da URL (entre `/d/` e `/edit`).
2. **Service account:** no Google Cloud Console, crie um projeto, ative a **Google Sheets API**,
   crie uma *service account*, gere uma chave **JSON** e baixe.
3. **Compartilhe a planilha** com o `client_email` da service account, como **Editor**.
4. **Secrets:** use `.streamlit/secrets.toml.example` como modelo.

## Rodar local

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Publicar (Streamlit Community Cloud)

1. Suba este repositório no GitHub.
2. Em share.streamlit.io: **New app** → escolha o repositório, branch `main`, arquivo `streamlit_app.py`.
3. Em **Advanced settings → Secrets**, cole o conteúdo do seu `secrets.toml`.
4. **Deploy.**
