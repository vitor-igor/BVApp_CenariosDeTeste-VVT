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

            papel_ativo = _normalizar_papel(
                contexto["perfil"].get("nome")
            )
            if papeis_permitidos and papel_ativo not in papeis_permitidos:
                abort(403)

            funcionalidades = contexto["perfil"].get("funcionalidades", [])
            if not isinstance(funcionalidades, list):
                abort(403)
            funcionalidades = {
                str(item.get("id")) if isinstance(item, dict) else str(item)
                for item in funcionalidades
            }
            if funcionalidade and funcionalidade not in funcionalidades:
                abort(403)

            return funcao(*args, **kwargs)

        return protegida

    return decorar
