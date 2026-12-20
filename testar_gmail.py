
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


# ==================================================
# CONFIGURAÇÕES
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

ARQUIVO_CREDENTIALS = BASE_DIR / "credentials.json"
ARQUIVO_TOKEN = BASE_DIR / "token.json"

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


# ==================================================
# AUTORIZAÇÃO GMAIL
# ==================================================

def autorizar_gmail():

    credenciais = None

    # Verifica se já existe um token
    if ARQUIVO_TOKEN.exists():

        print("Token encontrado. Carregando credenciais...")

        credenciais = Credentials.from_authorized_user_file(
            str(ARQUIVO_TOKEN),
            SCOPES,
        )

    # Verifica validade das credenciais
    if not credenciais or not credenciais.valid:

        if (
            credenciais
            and credenciais.expired
            and credenciais.refresh_token
        ):

            print("Token expirado. Renovando credenciais...")

            credenciais.refresh(Request())

        else:

            if not ARQUIVO_CREDENTIALS.exists():
                raise FileNotFoundError(
                    f"Arquivo não encontrado: {ARQUIVO_CREDENTIALS}"
                )

            print("Iniciando autorização OAuth 2.0...")

            fluxo = InstalledAppFlow.from_client_secrets_file(
                str(ARQUIVO_CREDENTIALS),
                SCOPES,
            )

            credenciais = fluxo.run_local_server(
                port=0,
                access_type="offline",
                prompt="consent select_account",
            )

        # Salva o token localmente
        with open(ARQUIVO_TOKEN, "w", encoding="utf-8") as arquivo:
            arquivo.write(credenciais.to_json())

        print("Token salvo com sucesso!")

    # Verifica Refresh Token
    if not credenciais.refresh_token:
        raise ValueError(
            "Refresh Token não encontrado. "
            "Revogue a autorização anterior e autorize novamente."
        )

    # Conecta à Gmail API
    print("Conectando à Gmail API...")

    servico = build(
        "gmail",
        "v1",
        credentials=credenciais,
        cache_discovery=False,
    )

    print("\n====================================")
    print("AUTORIZAÇÃO CONCLUÍDA COM SUCESSO!")
    print("====================================")
    print("Gmail API: Conectada")
    print("Token válido:", credenciais.valid)
    print("Permissão: gmail.send")
    print("Token salvo em:", ARQUIVO_TOKEN)

    # Variáveis para o Render
    print("\n========== CREDENCIAIS PARA O RENDER ==========")

    print(f"GOOGLE_CLIENT_ID={credenciais.client_id}")
    print(f"GOOGLE_CLIENT_SECRET={credenciais.client_secret}")
    print(f"GOOGLE_REFRESH_TOKEN={credenciais.refresh_token}")
    print(f"GOOGLE_TOKEN_URI={credenciais.token_uri}")

    print("GOOGLE_EMAIL=SEU_EMAIL_GMAIL")

    print("===============================================")

    return servico


# ==================================================
# EXECUÇÃO
# ==================================================

if __name__ == "__main__":

    try:
        autorizar_gmail()

    except Exception as erro:

        print("\nERRO NA AUTORIZAÇÃO GMAIL:")
        print(f"{type(erro).__name__}: {erro}")
