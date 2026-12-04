import pytest

from perfis import services


@pytest.mark.parametrize(
    ("nome", "descricao", "valido"),
    [
        ("abc", "12345", True),
        ("x" * 100, "d" * 500, True),
        ("ab", "descrição", False),
        ("x" * 101, "descrição", False),
        ("Perfil", "1234", False),
        ("Perfil", "d" * 501, False),
    ],
)
def test_validar_limites_cadastrais_do_perfil(nome, descricao, valido):
    resultado, _ = services._validar_dados(nome, descricao)
    assert resultado is valido


@pytest.fixture
def repositorio_perfis(monkeypatch):
    estado = {
        "perfis": [{"id": "perfil-1", "nome": "Gestor", "funcionalidades": ["f1"]}],
        "catalogo": [{"id": "f1"}, {"id": "f2"}],
        "salvos": None,
    }
    monkeypatch.setattr(services.repository, "listar", lambda: estado["perfis"])
    monkeypatch.setattr(services.repository, "listar_funcionalidades", lambda: estado["catalogo"])
    monkeypatch.setattr(services.repository, "salvar", lambda data: estado.update(salvos=data))
    return estado


def test_salvar_funcionalidades_substitui_conjunto(repositorio_perfis):
    sucesso, _ = services.salvar_funcionalidades("perfil-1", ["f2"])
    assert sucesso
    assert repositorio_perfis["salvos"][0]["funcionalidades"] == ["f2"]


def test_salvar_funcionalidades_remove_ids_duplicados(repositorio_perfis):
    sucesso, _ = services.salvar_funcionalidades("perfil-1", ["f2", "f1", "f2"])
    assert sucesso
    assert repositorio_perfis["salvos"][0]["funcionalidades"] == ["f2", "f1"]


def test_salvar_funcionalidades_rejeita_id_ausente_sem_persistir(repositorio_perfis):
    sucesso, _ = services.salvar_funcionalidades("perfil-1", ["f-inexistente"])
    assert not sucesso
    assert repositorio_perfis["salvos"] is None


def test_salvar_funcionalidades_rejeita_perfil_inexistente(repositorio_perfis):
    sucesso, mensagem = services.salvar_funcionalidades("ausente", ["f1"])
    assert not sucesso
    assert mensagem == "Perfil não encontrado."
    assert repositorio_perfis["salvos"] is None


def test_falha_de_persistencia_preserva_configuracao_original(
    monkeypatch, repositorio_perfis
):
    anterior = repositorio_perfis["perfis"][0]["funcionalidades"][:]
    monkeypatch.setattr(
        services.repository,
        "salvar",
        lambda _: (_ for _ in ()).throw(OSError("disco indisponível")),
    )
    with pytest.raises(services.FalhaPersistenciaFuncionalidades):
        services.salvar_funcionalidades("perfil-1", ["f2"])
    assert repositorio_perfis["perfis"][0]["funcionalidades"] == anterior
