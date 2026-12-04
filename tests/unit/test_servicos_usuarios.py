import pytest

from usuarios import services


@pytest.fixture
def repositorio_usuarios(monkeypatch):
    estado = {
        "usuarios": [{"id": "u1", "perfis": ["p1"], "token_version": 4}],
        "perfis": [
            {"id": "p1", "status": "ATIVO"},
            {"id": "p2", "status": "ATIVO"},
            {"id": "p3", "status": "INATIVO"},
        ],
        "salvos": None,
    }
    monkeypatch.setattr(services.repository, "listar_usuarios", lambda: estado["usuarios"])
    monkeypatch.setattr(services.repository, "listar_perfis", lambda: estado["perfis"])
    monkeypatch.setattr(services.repository, "salvar_usuarios", lambda data: estado.update(salvos=data))
    return estado


def test_substituir_perfis_salva_selecao_e_incrementa_token(repositorio_usuarios):
    sucesso, mensagem = services.substituir_perfis_usuario("u1", ["p2"])
    assert sucesso
    assert "sucesso" in mensagem
    assert repositorio_usuarios["salvos"][0]["perfis"] == ["p2"]
    assert repositorio_usuarios["salvos"][0]["token_version"] == 5


def test_substituir_perfis_remove_duplicatas_preservando_ordem(repositorio_usuarios):
    sucesso, _ = services.substituir_perfis_usuario("u1", ["p2", "p1", "p2"])
    assert sucesso
    assert repositorio_usuarios["salvos"][0]["perfis"] == ["p2", "p1"]


@pytest.mark.parametrize("selecionados", [[], ["p1", "p3"], ["inexistente"]])
def test_substituir_perfis_rejeita_selecao_invalida_sem_persistir(
    repositorio_usuarios, selecionados
):
    sucesso, _ = services.substituir_perfis_usuario("u1", selecionados)
    assert not sucesso
    assert repositorio_usuarios["salvos"] is None


def test_substituir_perfis_rejeita_usuario_inexistente(repositorio_usuarios):
    sucesso, mensagem = services.substituir_perfis_usuario("ausente", ["p1"])
    assert not sucesso
    assert mensagem == "Usuário não encontrado."
    assert repositorio_usuarios["salvos"] is None


def test_falha_ao_salvar_perfis_e_convertida_em_erro_de_persistencia(
    monkeypatch, repositorio_usuarios
):
    monkeypatch.setattr(
        services.repository,
        "salvar_usuarios",
        lambda _: (_ for _ in ()).throw(OSError("disco indisponível")),
    )
    with pytest.raises(services.FalhaPersistenciaPerfis):
        services.substituir_perfis_usuario("u1", ["p2"])
