# Testes funcionais

Os testes Selenium exercitam partes selecionadas das jornadas CT001–CT010 através do navegador, com servidor Flask e JSON isolados em diretórios temporários. Cada método registra, em comentários Python intercalados às ações e verificações, a narrativa específica automatizada e sua referência CT/RF, fluxo, passos e regras quando aplicável. Os comentários delimitam somente o comportamento efetivamente verificado; não afirmam cobertura integral quando o método automatiza apenas um trecho.

Execute todos com:

```bash
uv run python -m unittest discover -s functional_tests -v
```

É necessário ter Google Chrome instalado. Selenium Manager localiza ou baixa o driver apropriado e pode precisar de rede na primeira execução. Os testes iniciam servidores em `127.0.0.1` usando portas livres e abrem o navegador em modo visível.

Os testes internos de cada módulo ficam em `autenticacao/`, `config/`, `perfis/` e `usuarios/`. `scenarios/` preserva os cenários narrativos completos e é a referência principal para a narrativa embutida nos métodos Selenium. Especificações completas e automação parcial são níveis complementares.
