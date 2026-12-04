# BVApp — Gestão de pessoas e controle de acesso

## 1. Sobre o projeto

Aplicação didática Flask para os requisitos RF02013–RF02033 e cenários CT001–CT010 do BVApp. A implementação cobre gestão de usuários e perfis, autorização por funcionalidade, autenticação e painel pessoal. RF02030 (Overview/CT011) não faz parte deste escopo.

## 2. Requisitos

- Python 3.12 ou superior.
- [uv](https://docs.astral.sh/uv/) para dependências e execução.
- Google Chrome para os testes funcionais. O Selenium Manager pode precisar de rede para obter o driver correspondente.

## 3. Instalação e execução para demonstração

Na raiz do repositório, instale as dependências e inicie o ambiente local de demonstração:

```bash
uv sync
uv run python -m config.run_demo
```

O comando cria dados fictícios em `database/demo/` se o diretório estiver ausente ou vazio. Se já houver dados, valida sua estrutura e reutiliza-os sem executar novamente o seed. Também gera uma chave secreta local quando necessário, procura uma porta disponível entre 5000 e 5019 e inicia o servidor Flask. O terminal informa o endereço; normalmente `http://127.0.0.1:5000/login/`.

## 4. Contas de demonstração

Todas as contas abaixo usam a senha `Demo@2026`.

| Perfil | E-mail |
|---|---|
| Administrador do sistema | `admin@bvapp.test` |
| Gestor | `gestor@bvapp.test` |
| Cooperado | `cooperado@bvapp.test` |
| Visitante | `visitante@bvapp.test` |
| Financeiro | `financeiro@bvapp.test` |
| Técnico | `tecnico@bvapp.test` |

São credenciais e dados fictícios, destinados exclusivamente à demonstração local. Não as utilize em produção.

## 5. Execução em ambiente normal

O ambiente normal usa `database/`, separado dos dados da demonstração. Configure uma chave secreta imprevisível antes de iniciar:

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
```

Crie o primeiro Administrador do sistema em um terminal local. O comando solicita os dados e não exibe a senha digitada:

```bash
uv run python -m config.bootstrap
```

Depois, inicie a aplicação:

```bash
uv run python run.py
```

A aplicação normal fica em `http://127.0.0.1:5000/login/`, salvo configuração de porta do ambiente. O servidor não cria administrador automaticamente; o bootstrap é explícito e não há rota pública para essa inicialização.

## 6. Organização do projeto

- `autenticacao/`: login, sessão, logout, perfil ativo e autorização.
- `usuarios/`: serviços, rotas e telas de gestão, dados próprios, senha e painel.
- `perfis/`: gestão de perfis e configuração de funcionalidades.
- `config/`: fábrica/configuração Flask e comandos locais de bootstrap e demonstração.
- `database/`: persistência JSON local.
- `scenarios/`: especificações narrativas CT001–CT010; não são testes executáveis.
- `functional_tests/`: testes funcionais de interface com Selenium e Chrome.
- `tests/unit/`: testes unitários nativos do pytest.
- `static/`: CSS e outros arquivos estáticos da interface.

Os testes existentes baseados em `unittest` utilizam principalmente Flask `test_client`, sessões e persistência temporária, portanto são testes de integração. Os testes em `tests/unit/` exercitam regras isoladas sem iniciar aplicação ou navegador. Os cenários em `scenarios/` documentam comportamentos esperados, mas não executam por si só.

## 7. Testes automatizados

Testes unitários com pytest:

```bash
uv run python -m pytest -v
```

A configuração direciona esse comando a `tests/unit/`.

Testes com unittest, incluindo a descoberta dos testes internos e funcionais:

```bash
uv run python -m unittest discover -v
```

Somente testes funcionais Selenium:

```bash
uv run python -m unittest discover -s functional_tests -v
```

Para executar os testes unitários e a suíte unittest completa em sequência:

```bash
uv run python -m pytest -v
uv run python -m unittest discover -v
```

Os testes Selenium iniciam servidores locais e abrem o Chrome; podem levar alguns minutos. Na primeira execução, o Selenium Manager pode precisar de acesso à rede para obter o driver.

## 8. Persistência e segurança

A aplicação persiste dados em arquivos JSON. O diretório normal é `database/`: `usuarios.json` e `perfis.json` começam vazios intencionalmente, enquanto `funcionalidades.json` contém o catálogo inicial. Não adicione contas fictícias aos arquivos normais.

Os dados da demonstração ficam separados em `database/demo/`, que é ignorado pelo Git. `config.run_demo` inicializa esse ambiente quando vazio e valida um ambiente existente antes de reutilizá-lo. Os testes usam dados isolados e temporários e não devem alterar os arquivos locais de `database/`.

A `SECRET_KEY` é obrigatória no ambiente normal e não possui valor padrão. A demonstração mantém sua chave local em `database/demo/.secret_key`. Senhas persistidas pela aplicação são armazenadas como hashes.

## Identificação acadêmica

**Autor:** Vitor Igor · **Curso:** Engenharia de Software · **Instituição:** IFPB — Campus João Pessoa
