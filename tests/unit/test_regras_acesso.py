import pytest

from autenticacao.authorization import _normalizar_papel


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
