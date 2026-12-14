import os
import re
import sqlite3
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import PerfilUsuario
from clientes.models import Cliente
from produtos.models import Produto

User = get_user_model()

VALORES_VAZIOS = {"", "não cadastrado", "nao cadastrado", "none", "null", "sem data", "-"}
MODO_AUTOMATICO = "Automático (somar produtos)"
MODO_MANUAL = "Manual (valor fixo)"


def _col(row, *nomes, padrao=None):
    chaves = {k.strip().lower(): k for k in row.keys()}
    for nome in nomes:
        chave_real = chaves.get(nome.strip().lower())
        if chave_real is not None:
            return row[chave_real]
    return padrao


def _texto_limpo(valor):
    if valor is None:
        return ""
    texto = str(valor).strip()
    if texto.lower() in VALORES_VAZIOS:
        return ""
    return texto


def _limpar_doc(valor):
    texto = _texto_limpo(valor)
    if not texto:
        return ""
    return re.sub(r"\D", "", texto)


def _limpar_moeda(valor):
    texto = _texto_limpo(valor)
    if not texto:
        return Decimal("0.00")
    texto = (
        texto.replace("R$", "")
        .replace("\xa0", "")
        .replace(".", "")
        .replace(",", ".")
        .strip()
    )
    try:
        return Decimal(texto)
    except InvalidOperation:
        return Decimal("0.00")


def _normalizar_modo_valor_gasto(valor):
    texto = _texto_limpo(valor).lower()
    if "manual" in texto:
        return MODO_MANUAL
    return MODO_AUTOMATICO


def _parse_data(valor):
    texto = _texto_limpo(valor)
    if not texto:
        return timezone.localdate()
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(texto[:10], formato).date()
        except ValueError:
            continue
    return timezone.localdate()


def _parse_data_opcional(valor):
    texto = _texto_limpo(valor)
    if not texto:
        return None
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(texto[:10], formato).date()
        except ValueError:
            continue
    return None


def _parse_datetime_opcional(valor):
    texto = _texto_limpo(valor)
    if not texto:
        return None

    tz = timezone.get_current_timezone()
    agora_local = timezone.localtime(timezone.now(), tz)

    formatos_com_hora = (
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y - %H:%M:%S",
        "%d/%m/%Y - %H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
    )
    for formato in formatos_com_hora:
        try:
            dt = datetime.strptime(texto, formato)
            return timezone.make_aware(dt, tz) if timezone.is_naive(dt) else dt
        except ValueError:
            continue

    formatos_so_data = ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y")
    for formato in formatos_so_data:
        try:
            data_base = datetime.strptime(texto[:10], formato).date()
            dt_com_hora_atual = datetime.combine(data_base, agora_local.time())
            return timezone.make_aware(dt_com_hora_atual, tz)
        except ValueError:
            continue

    return None


class Command(BaseCommand):
    help = "Importa e soma dados do SQLite desktop para o banco online sem sobrescrever."

    def add_arguments(self, parser):
        parser.add_argument("caminho_db", type=str, help="Caminho para o banco_de_dados.db do desktop")

    def handle(self, *args, **options):
        caminho_db = options["caminho_db"]

        if not os.path.exists(caminho_db):
            raise FileNotFoundError(f"Arquivo não encontrado: {caminho_db}")

        conn = sqlite3.connect(caminho_db)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        resumo = {
            "usuarios": 0,
            "clientes_pf": 0,
            "clientes_pj": 0,
            "produtos": 0,
            "ignorados": 0,
        }

        mapa_usuarios = {}
        for u in User.objects.all():
            mapa_usuarios[u.username.strip().lower()] = u
            nome_full = f"{u.first_name} {u.last_name}".strip().lower()
            if nome_full:
                mapa_usuarios[nome_full] = u

        # 1. Dicionários declarados aqui para guardar os dados originais dos clientes
        valores_gasto_originais = {}
        ultimas_compras_originais = {}

        try:
            with transaction.atomic():
                # 1. USUÁRIOS + PERFIL
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
                if cursor.fetchone():
                    cursor.execute("SELECT * FROM users")
                    for row in cursor.fetchall():
                        username = _texto_limpo(_col(row, "Usuário", "Usuario", padrao=""))
                        if not username:
                            continue

                        nome_completo = _texto_limpo(_col(row, "Nome", padrao=""))
                        existente = User.objects.filter(username__iexact=username).first()

                        if existente:
                            mapa_usuarios[username.lower()] = existente
                            if nome_completo:
                                mapa_usuarios[nome_completo.lower()] = existente
                            resumo["ignorados"] += 1
                            continue

                        email = _texto_limpo(_col(row, "Email", "E-mail", padrao=""))
                        partes_nome = nome_completo.split(maxsplit=1)

                        user = User(
                            username=username,
                            email=email,
                            first_name=partes_nome[0][:150] if partes_nome else "",
                            last_name=partes_nome[1][:150] if len(partes_nome) > 1 else "",
                            is_active=True,
                        )
                        senha_antiga = _texto_limpo(_col(row, "Senha", padrao="")) or "TrocarSenha@123"
                        user.set_password(senha_antiga)
                        user.save()

                        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=user)
                        perfil.cpf = _limpar_doc(_col(row, "CPF", padrao=""))[:14]
                        perfil.cnpj = _limpar_doc(_col(row, "CNPJ", padrao=""))[:18]
                        perfil.rg = _texto_limpo(_col(row, "RG", padrao=""))[:20]
                        perfil.telefone = _texto_limpo(_col(row, "Telefone", padrao=""))[:20]
                        perfil.cep = _limpar_doc(_col(row, "CEP", padrao=""))[:9]
                        perfil.endereco = _texto_limpo(_col(row, "Endereço", "Endereco", padrao=""))[:255]
                        perfil.numero = _texto_limpo(_col(row, "Número", "Numero", padrao=""))[:20]
                        perfil.complemento = _texto_limpo(_col(row, "Complemento", padrao=""))[:255]
                        perfil.cidade = _texto_limpo(_col(row, "Cidade", padrao=""))[:100]
                        perfil.bairro = _texto_limpo(_col(row, "Bairro", padrao=""))[:100]
                        perfil.estado = _texto_limpo(_col(row, "Estado", padrao=""))[:2]
                        perfil.acesso = (_texto_limpo(_col(row, "Acesso", padrao="")) or "Usuário")[:30]
                        perfil.save()

                        mapa_usuarios[username.lower()] = user
                        if nome_completo:
                            mapa_usuarios[nome_completo.lower()] = user

                        resumo["usuarios"] += 1

                # 2. CLIENTES PESSOA FÍSICA
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='clientes_fisicos'")
                if cursor.fetchone():
                    cursor.execute("SELECT * FROM clientes_fisicos")
                    for row in cursor.fetchall():
                        cpf = _limpar_doc(_col(row, "CPF", padrao=""))
                        nome = _texto_limpo(_col(row, "Nome do Cliente", "Nome", padrao="")) or "Cliente Sem Nome"
                        ultima_compra_dt = _parse_datetime_opcional(_col(row, "Última Compra", "Ultima Compra", padrao=None))

                        if cpf and Cliente.objects.filter(tipo_cliente="fisico", cpf=cpf).exists():
                            resumo["ignorados"] += 1
                            continue

                        modo_gasto = _normalizar_modo_valor_gasto(
                            _col(row, "Modo Valor Gasto", "Modo_Valor_Gasto", padrao="")
                        )
                        valor_gasto = _limpar_moeda(
                            _col(row, "Valor Gasto Total", "Valor_Gasto_Total", "Valor Gasto", padrao=0)
                        )

                        cliente = Cliente.objects.create(
                            tipo_cliente="fisico",
                            nome=nome[:150],
                            cpf=cpf[:14] if cpf else None,
                            rg=_texto_limpo(_col(row, "RG", padrao=""))[:20] or None,
                            email=_texto_limpo(_col(row, "Email", "E-mail", padrao="")) or None,
                            cnh=_texto_limpo(_col(row, "CNH", padrao=""))[:20] or None,
                            categoria_cnh=_texto_limpo(_col(row, "Categoria da CNH", padrao=""))[:10] or None,
                            emissao_cnh=_parse_data_opcional(_col(row, "Data de Emissão da CNH", padrao=None)),
                            vencimento_cnh=_parse_data_opcional(_col(row, "Data de Vencimento da CNH", padrao=None)),
                            telefone=_texto_limpo(_col(row, "Telefone", padrao=""))[:20] or None,
                            cep=_limpar_doc(_col(row, "CEP", padrao=""))[:9] or None,
                            endereco=_texto_limpo(_col(row, "Endereço", "Endereco", padrao=""))[:200] or None,
                            numero=_texto_limpo(_col(row, "Número", "Numero", padrao=""))[:20] or None,
                            complemento=_texto_limpo(_col(row, "Complemento", padrao=""))[:100] or None,
                            cidade=_texto_limpo(_col(row, "Cidade", padrao=""))[:100] or None,
                            bairro=_texto_limpo(_col(row, "Bairro", padrao=""))[:100] or None,
                            estado=_texto_limpo(_col(row, "Estado", padrao=""))[:2] or None,
                            status=(_texto_limpo(_col(row, "Status do Cliente", padrao="")) or "Ativo")[:50],
                            categoria=_texto_limpo(_col(row, "Categoria do Cliente", padrao=""))[:100] or None,
                            valor_gasto=valor_gasto,
                            modo_valor_gasto=modo_gasto,
                            ultima_compra=ultima_compra_dt,
                        )
                        valores_gasto_originais[cliente.pk] = (modo_gasto, valor_gasto)
                        if ultima_compra_dt:
                            ultimas_compras_originais[cliente.pk] = ultima_compra_dt

                        resumo["clientes_pf"] += 1

                # 3. CLIENTES PESSOA JURÍDICA
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='clientes_juridicos'")
                if cursor.fetchone():
                    cursor.execute("SELECT * FROM clientes_juridicos")
                    for row in cursor.fetchall():
                        cnpj = _limpar_doc(_col(row, "CNPJ", padrao=""))
                        nome = _texto_limpo(_col(row, "Nome do Cliente", "Razão Social", padrao="")) or "Empresa Sem Nome"
                        razao = _texto_limpo(_col(row, "Razão Social", "Nome do Cliente", padrao="")) or nome
                        ultima_compra_dt = _parse_datetime_opcional(_col(row, "Última Compra", "Ultima Compra", padrao=None))

                        if cnpj and Cliente.objects.filter(tipo_cliente="juridico", cnpj=cnpj).exists():
                            resumo["ignorados"] += 1
                            continue

                        modo_gasto = _normalizar_modo_valor_gasto(
                            _col(row, "Modo Valor Gasto", "Modo_Valor_Gasto", padrao="")
                        )
                        valor_gasto = _limpar_moeda(
                            _col(row, "Valor Gasto Total", "Valor_Gasto_Total", "Valor Gasto", padrao=0)
                        )

                        cliente = Cliente.objects.create(
                            tipo_cliente="juridico",
                            nome=nome[:150],
                            razao_social=razao[:200],
                            cnpj=cnpj[:18] if cnpj else None,
                            cpf=_limpar_doc(_col(row, "CPF", padrao=""))[:14] or None,
                            rg=_texto_limpo(_col(row, "RG", padrao=""))[:20] or None,
                            email=_texto_limpo(_col(row, "Email", "E-mail", padrao="")) or None,
                            cnh=_texto_limpo(_col(row, "CNH", padrao=""))[:20] or None,
                            categoria_cnh=_texto_limpo(_col(row, "Categoria da CNH", padrao=""))[:10] or None,
                            emissao_cnh=_parse_data_opcional(_col(row, "Data de Emissão da CNH", padrao=None)),
                            vencimento_cnh=_parse_data_opcional(_col(row, "Data de Vencimento da CNH", padrao=None)),
                            telefone=_texto_limpo(_col(row, "Telefone", padrao=""))[:20] or None,
                            cep=_limpar_doc(_col(row, "CEP", padrao=""))[:9] or None,
                            endereco=_texto_limpo(_col(row, "Endereço", "Endereco", padrao=""))[:200] or None,
                            numero=_texto_limpo(_col(row, "Número", "Numero", padrao=""))[:20] or None,
                            complemento=_texto_limpo(_col(row, "Complemento", padrao=""))[:100] or None,
                            cidade=_texto_limpo(_col(row, "Cidade", padrao=""))[:100] or None,
                            bairro=_texto_limpo(_col(row, "Bairro", padrao=""))[:100] or None,
                            estado=_texto_limpo(_col(row, "Estado", padrao=""))[:2] or None,
                            status=(_texto_limpo(_col(row, "Status do Cliente", padrao="")) or "Ativo")[:50],
                            categoria=_texto_limpo(_col(row, "Categoria do Cliente", padrao=""))[:100] or None,
                            valor_gasto=valor_gasto,
                            modo_valor_gasto=modo_gasto,
                            ultima_compra=ultima_compra_dt,
                        )
                        valores_gasto_originais[cliente.pk] = (modo_gasto, valor_gasto)
                        if ultima_compra_dt:
                            ultimas_compras_originais[cliente.pk] = ultima_compra_dt

                        resumo["clientes_pj"] += 1

                cliente_padrao, _ = Cliente.objects.get_or_create(
                    nome="Cliente Migrado (Desktop)",
                    defaults={"tipo_cliente": "fisico", "status": "Ativo"},
                )

                # 4. PRODUTOS
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='products'")
                if cursor.fetchone():
                    cursor.execute("SELECT * FROM products")
                    for idx, row in enumerate(cursor.fetchall(), start=1):
                        codigo = _texto_limpo(_col(row, "Código_Item", "Código do Item", "Codigo", padrao=""))
                        if codigo and Produto.objects.filter(codigo=codigo).exists():
                            resumo["ignorados"] += 1
                            continue

                        cliente_obj = cliente_padrao
                        nome_cli = _texto_limpo(_col(row, "Cliente", padrao=""))
                        if nome_cli:
                            encontrado = Cliente.objects.filter(nome__iexact=nome_cli).first()
                            if encontrado:
                                cliente_obj = encontrado

                        usuario_txt = _texto_limpo(_col(row, "Usuário", "Usuario", padrao=""))
                        criado_por_obj = mapa_usuarios.get(usuario_txt.lower()) if usuario_txt else None
                        if usuario_txt and criado_por_obj is None:
                            criado_por_obj = (
                                User.objects.filter(username__iexact=usuario_txt).first()
                                or User.objects.filter(first_name__iexact=usuario_txt).first()
                            )

                        qtd = max(0, int(_limpar_moeda(_col(row, "Quantidade", padrao=0))))
                        valor_unit = _limpar_moeda(_col(row, "Valor Unitário", "Valor Unitario", padrao=0))
                        desconto_raw = _texto_limpo(_col(row, "Desconto", padrao="0")).replace("%", "").strip()
                        desconto = _limpar_moeda(desconto_raw) if desconto_raw.lower() not in ("", "sem desconto") else Decimal("0.00")

                        total_sem_desc_raw = _col(row, "Total Sem Desconto", padrao=None)
                        total_com_desc_raw = _col(row, "Total Com Desconto", padrao=None)

                        total_sem_desc = (
                            _limpar_moeda(total_sem_desc_raw)
                            if _texto_limpo(total_sem_desc_raw) != ""
                            else valor_unit * Decimal(qtd)
                        )
                        total_com_desc = (
                            _limpar_moeda(total_com_desc_raw)
                            if _texto_limpo(total_com_desc_raw) != ""
                            else total_sem_desc * (Decimal("100.00") - desconto) / Decimal("100.00")
                        )

                        id_row = _col(row, "id", "ID", padrao=idx)
                        if not codigo:
                            codigo = f"DESK-{id_row}"

                        Produto.objects.create(
                            nome=(_texto_limpo(_col(row, "Produto", "Nome", padrao="")) or "Produto Importado")[:150],
                            codigo=codigo[:50],
                            descricao=str(_col(row, "Descrição_Produto", "Descricao_Produto", "Descrição", padrao="") or ""),
                            cliente=cliente_obj,
                            quantidade=qtd,
                            valor_unitario=valor_unit,
                            desconto=desconto,
                            total_sem_desconto=total_sem_desc,
                            total_com_desconto=total_com_desc,
                            valor_total=total_com_desc,
                            data_cadastro=_parse_data(_col(row, "Data do Cadastro", "Data Cadastro", padrao=None)),
                            criado_por=criado_por_obj,
                        )
                        resumo["produtos"] += 1

                # 5. Reaplica Modo Valor Gasto, Valor Gasto Total e Última Compra após sinais de Produto
                for cliente_pk, (modo_salvo, valor_salvo) in valores_gasto_originais.items():
                    cliente_atual = Cliente.objects.filter(pk=cliente_pk).first()
                    if not cliente_atual:
                        continue

                    if modo_salvo == MODO_MANUAL:
                        Cliente.objects.filter(pk=cliente_pk).update(
                            modo_valor_gasto=modo_salvo,
                            valor_gasto=valor_salvo,
                        )
                    else:
                        if cliente_atual.produtos.exists():
                            cliente_atual.atualizar_valor_gasto_automatico()
                        else:
                            Cliente.objects.filter(pk=cliente_pk).update(
                                modo_valor_gasto=modo_salvo,
                                valor_gasto=valor_salvo,
                            )

                for cliente_pk, dt_original in ultimas_compras_originais.items():
                    Cliente.objects.filter(pk=cliente_pk).update(ultima_compra=dt_original)

        finally:
            conn.close()

        self.stdout.write(self.style.SUCCESS(f"Migração concluída: {resumo}"))