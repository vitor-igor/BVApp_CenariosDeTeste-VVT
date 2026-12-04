# BVApp — Gestão de pessoas e controle de acesso

Aplicação didática Flask para implementar os requisitos RF02013–RF02033 e os cenários CT001–CT010 com testes internos e funcionais Selenium.

## Requisitos

- Python 3.12 ou superior e [uv](https://docs.astral.sh/uv/).
- Google Chrome instalado para os testes funcionais. Selenium Manager resolve o driver correspondente; isso pode exigir acesso à rede na primeira execução.

## Configuração e execução

Instale as dependências:

```bash
uv sync
```

Defina `SECRET_KEY` no ambiente antes de iniciar o servidor. Gere um valor local imprevisível e exporte-o, por exemplo, com Python:

```bash
python -c 'import secrets; print(secrets.token_urlsafe(32))'
export SECRET_KEY='<valor-gerado>'
uv run python run.py
```

A aplicação fica disponível em `http://127.0.0.1:5000/login/`. O segredo não tem valor padrão e a aplicação falha na inicialização se ele não estiver configurado. O modo de depuração é controlado explicitamente por `FLASK_DEBUG`.

## Primeiro administrador

Os arquivos `database/usuarios.json` e `database/perfis.json` podem começar vazios. Inicialize a primeira conta somente em um terminal local:

```bash
uv run python -m config.bootstrap
```

O comando solicita nome, e-mail e senha sem ecoar a senha, aplica as validações e o hash usados pela aplicação, e se recusa a criar outra conta quando já existe um Administrador do sistema. Ele não é executado ao iniciar o servidor e não existe rota pública para criar administradores. Guarde uma cópia segura dos dados persistidos.

## Ambiente local de demonstração

O seed de demonstração é separado da inicialização normal e recusa diretórios que já contenham arquivos:

```bash
uv run python -m config.seed_demo --data-dir database/demo
DATA_DIR=database/demo uv run python run.py
```

Acesse `http://127.0.0.1:5000/login/` e selecione o perfil correspondente. As seis contas usam a senha fictícia `Demo@2026`, somente para desenvolvimento e demonstração local:

| Perfil | E-mail |
|---|---|
| Administrador do sistema | `admin@bvapp.test` |
| Gestor | `gestor@bvapp.test` |
| Cooperado | `cooperado@bvapp.test` |
| Visitante | `visitante@bvapp.test` |
| Financeiro | `financeiro@bvapp.test` |
| Técnico | `tecnico@bvapp.test` |

O diretório `database/demo/` é ignorado pelo Git. O ambiente normal continua usando `database/`; não execute o seed sobre dados existentes.

## Persistência e autorização

O diretório oficial de persistência é `database/`; os arquivos JSON são `usuarios.json`, `perfis.json` e `funcionalidades.json`. Os testes usam diretórios temporários e não gravam nos arquivos locais do projeto.

As operações de gestão de usuários (RF02025) e de perfis associados a uma conta (RF02026) permitem Administrador do sistema e Gestor. Gestão de perfis (RF02013) e configuração de funcionalidades de perfis (RF02014) permitem Administrador do sistema, conforme os cenários. Os demais perfis não recebem privilégios administrativos. Cada usuário só acessa ou altera os próprios dados e painel, conforme RF02027–RF02029. As sessões também são invalidadas após alteração dos perfis associados.

O catálogo usa identificadores RF estáveis. As rotas verificam simultaneamente elegibilidade do perfil e presença da funcionalidade correspondente no perfil ativo; a lista da página inicial e os links refletem essa configuração.

## Testes

Suíte interna:

```bash
uv run python -m unittest discover -s autenticacao -v
uv run python -m unittest discover -s config -v
uv run python -m unittest discover -s perfis -v
uv run python -m unittest discover -s usuarios -v
```

Suíte funcional Selenium completa:

```bash
uv run python -m unittest discover -s functional_tests -v
```

Os testes funcionais iniciam servidores Flask em loopback e abrem Chrome. A suíte pode levar alguns minutos. Para executar todos os testes em uma única descoberta:

```bash
uv run python -m unittest discover -v
```

## Estrutura

- `config/`: fábrica Flask, configurações e bootstrap local.
- `autenticacao/`, `usuarios/`, `perfis/`: rotas, serviços, persistência e testes unitários.
- `functional_tests/`: jornadas de navegador Selenium.
- `scenarios/`: especificações narrativas CT001–CT010.
- `database/`: dados persistentes locais.

As especificações CT001–CT010 permanecem em `scenarios/`; o RF02030 não tem cenário individual no material fornecido.

## Identificação acadêmica

**Autor:** Vitor Igor · **Curso:** Engenharia de Software · **Instituição:** IFPB — Campus João Pessoa
