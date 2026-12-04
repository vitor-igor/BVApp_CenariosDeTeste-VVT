import pytest

from autenticacao.authorization import _normalizar_papel
import autenticacao.authorization as authorization


@pytest.mark.parametrize(("nome", "esperado"), [(" Administrador do Sistema ", "administrador do sistema"), ("TÉCNICO", "tecnico"), (None, "")])
def test_normalizar_nome_de_perfil(nome, esperado):
    assert _normalizar_papel(nome) == esperado


@pytest.mark.parametrize("senha", ["Ab1!xxxx", "longa9#A"])
def test_senha_com_requisitos_eh_valida(senha):
    from usuarios.services import _senha_valida
    assert _senha_valida(senha)


@pytest.mark.parametrize("senha", ["Ab1!xxx", "abcdefgh!", "ABCDEFGH1", "Abcdefg!"])
def test_senha_sem_um_requisito_eh_invalida(senha):
    from usuarios.services import _senha_valida
    assert not _senha_valida(senha)


@pytest.mark.parametrize(
    ("perfil", "elegiveis", "requisito", "associadas", "autorizado"),
    [
        ("Administrador do sistema", ("Administrador do sistema",), "rf02013-gestao-perfis", ["rf02013-gestao-perfis"], True),
        ("Administrador do sistema", ("Administrador do sistema",), "rf02013-gestao-perfis", [], False),
        ("Gestor", ("Administrador do sistema", "Gestor"), "rf02025-gestao-usuarios", ["rf02025-gestao-usuarios"], True),
        ("Gestor", ("Administrador do sistema", "Gestor"), "rf02025-gestao-usuarios", [], False),
        ("Gestor", ("Administrador do sistema",), "rf02013-gestao-perfis", ["rf02013-gestao-perfis"], False),
        ("Cooperado", ("Administrador do sistema", "Gestor"), "rf02025-gestao-usuarios", ["rf02025-gestao-usuarios"], False),
        ("Cooperado", (), "rf02027-meus-dados", ["rf02027-meus-dados"], True),
        ("Cooperado", (), "rf02027-meus-dados", [], False),
        (None, (), "rf02027-meus-dados", ["rf02027-meus-dados"], False),
    ],
)
def test_decisao_de_autorizacao(perfil, elegiveis, requisito, associadas, autorizado):
    avaliar = getattr(authorization, "avaliar_permissao", None)
    assert callable(avaliar), "avaliar_permissao deve expor a decisão pura de autorização"
    assert avaliar(perfil, elegiveis, requisito, associadas) is autorizado
