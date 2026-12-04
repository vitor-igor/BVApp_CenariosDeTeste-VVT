import pytest

from usuarios.dados_cadastrais import _normalizar_cpf
from usuarios.painel import _buscar_cooperado
from usuarios.services import _email_valido


@pytest.mark.parametrize(
    ("usuario", "cooperados", "esperado"),
    [
        pytest.param(
            {"id": "u1", "cooperado_id": "c1"},
            [{"id": "c1", "usuario_id": "u1", "status": "ATIVO"}],
            0,
            id="vinculo-direto",
        ),
        pytest.param(
            {"id": "u1"},
            [{"id": "c1", "usuario_id": "u1", "status": "ATIVO"}],
            0,
            id="referencia-inversa",
        ),
        pytest.param(
            {"id": "u1", "cpf": "123"},
            [{"id": "c1", "cpf": "123", "status": "ATIVO"}],
            0,
            id="cpf-sem-vinculo-conflitante",
        ),
        pytest.param({"id": "u1"}, [], None, id="inexistente"),
        pytest.param(
            {"id": "u1", "cooperado_id": "c1"},
            [{"id": "c1", "usuario_id": "u2", "status": "ATIVO"}],
            None,
            id="vinculo-direto-de-outra-conta",
        ),
        pytest.param(
            {"id": "u1", "cpf": "123"},
            [{"id": "c1", "cpf": "123", "usuario_id": "u2", "status": "ATIVO"}],
            None,
            id="cpf-de-outra-conta",
        ),
        pytest.param(
            {"id": "u1", "cooperado_id": "c1"},
            [{"id": "c1", "usuario_id": "u1", "status": "INATIVO"}],
            None,
            id="cooperado-inativo",
        ),
        pytest.param(
            {"id": "u1", "cooperado_id": "c1"},
            [
                {"id": "c1", "usuario_id": "u2", "status": "ATIVO"},
                {"id": "c2", "usuario_id": "u1", "status": "ATIVO"},
            ],
            None,
            id="conflito-direto-permite-referencia-inversa-propria",
        ),
    ],
)
def test_buscar_cooperado_restringe_resultado_a_conta(usuario, cooperados, esperado):
    resultado = _buscar_cooperado(usuario, cooperados)
    if esperado is None:
        assert resultado is None
    else:
        assert resultado is cooperados[esperado]


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("123.456.789-00", "12345678900"),
        ("12345678900", "12345678900"),
        ("", ""),
        (None, ""),
        ("abc1-2.3", "123"),
    ],
)
def test_normalizar_cpf_remove_tudo_que_nao_e_digito(entrada, esperado):
    assert _normalizar_cpf(entrada) == esperado


@pytest.mark.parametrize("email", ["vitor@example.com", "nome.sobrenome+tag@sub.example.org"])
def test_email_aceito_pelo_formato_atual(email):
    assert _email_valido(email)


@pytest.mark.parametrize(
    "email",
    ["", " ", " nome@example.com", "nome@example.com ", "nome.example.com", "nome@", "@example.com", "nome@example"],
)
def test_email_rejeitado_pelo_formato_atual(email):
    assert not _email_valido(email)
