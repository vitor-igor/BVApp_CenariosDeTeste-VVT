import pytest
from werkzeug.security import generate_password_hash

from autenticacao.services import _esta_ativo, _obter_ids_perfis, _verificar_senha


@pytest.mark.parametrize(
    ("registro", "esperado"),
    [
        ({"status": "ATIVO"}, True),
        ({"status": "ativo"}, True),
        ({"status": "INATIVO"}, False),
        ({"status": "ATIVO", "excluido": True}, False),
        (None, False),
    ],
)
def test_identificar_registro_ativo(registro, esperado):
    assert _esta_ativo(registro) is esperado


@pytest.mark.parametrize(
    ("perfis", "esperado"),
    [
        (["p1", {"id": "p2"}, {"nome": "sem id"}, None], ["p1", "p2"]),
        (None, []),
        ("p1", []),
    ],
)
def test_obter_ids_dos_perfis_associados(perfis, esperado):
    assert _obter_ids_perfis({"perfis": perfis}) == esperado


def test_verificar_senha_com_hash_valido():
    usuario = {"senha_hash": generate_password_hash("Senha@123")}
    assert _verificar_senha(usuario, "Senha@123")
    assert not _verificar_senha(usuario, "senha-incorreta")


@pytest.mark.parametrize("usuario", [{}, {"senha_hash": ""}, {"senha_hash": "hash-inválido"}])
def test_verificar_senha_rejeita_hash_ausente_ou_invalido(usuario):
    assert not _verificar_senha(usuario, "Senha@123")
