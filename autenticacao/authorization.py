import unicodedata
from functools import wraps

from flask import abort, redirect, session, url_for

from .services import obter_contexto_sessao


def _normalizar_papel(nome):
    texto = str(nome or "").strip().casefold()
    return "".join(
        caractere
        for caractere in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caractere) != "Mn"
    )


def avaliar_permissao(perfil_ativo, perfis_autorizados, funcionalidade, funcionalidades):
    """Decide elegibilidade e vínculo funcional sem depender do contexto Flask."""
    if not perfil_ativo:
        return False

    permitidos = {_normalizar_papel(nome) for nome in (perfis_autorizados or ())}
    if permitidos and _normalizar_papel(perfil_ativo) not in permitidos:
        return False

    if not funcionalidade:
        return True
    if not isinstance(funcionalidades, (list, tuple, set)):
        return False

    ids = {
        str(item.get("id")) if isinstance(item, dict) else str(item)
        for item in funcionalidades
    }
    return str(funcionalidade) in ids


def exigir_perfis(*nomes_perfis, funcionalidade=None):
    """Valida contexto da sessão, papel elegível e funcionalidade ativa."""
    papeis_permitidos = {_normalizar_papel(nome) for nome in nomes_perfis}

    def decorar(funcao):
        @wraps(funcao)
        def protegida(*args, **kwargs):
            usuario_id = session.get("usuario_id")
            perfil_id = session.get("perfil_ativo")
            token_version = session.get("token_version")

            if usuario_id is None or perfil_id is None:
                session.clear()
                return redirect(url_for("autenticacao.login"))

            contexto = obter_contexto_sessao(
                usuario_id,
                perfil_id,
                token_version,
            )
            if contexto is None:
                session.clear()
                return redirect(url_for("autenticacao.login"))

            if not avaliar_permissao(
                contexto["perfil"].get("nome"),
                papeis_permitidos,
                funcionalidade,
                contexto["perfil"].get("funcionalidades", []),
            ):
                abort(403)

            return funcao(*args, **kwargs)

        return protegida

    return decorar
