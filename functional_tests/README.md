# Testes funcionais

Os testes Selenium exercitam as jornadas CT001–CT010 através do navegador, com servidor Flask e JSON isolados em diretórios temporários. Nenhum cenário exige alterar os dados locais de `database/`.

Execute todos com:

```bash
uv run python -m unittest discover -s functional_tests -v
```

É necessário ter Google Chrome instalado. Selenium Manager localiza ou baixa o driver apropriado e pode precisar de rede na primeira execução. Os testes iniciam servidores em `127.0.0.1` usando portas livres e abrem o navegador em modo visível.

Os testes internos de cada módulo ficam em `autenticacao/`, `config/`, `perfis/` e `usuarios/`; as especificações narrativas estão em `scenarios/`.
