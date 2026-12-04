# Cenários funcionais documentados

Esta pasta preserva os cenários narrativos CT001 a CT010, escritos em Python usando exclusivamente comentários de linha (`#`). Eles descrevem os fluxos funcionais e servem como fonte para selecionar os comportamentos que serão automatizados.

Os arquivos desta pasta não são executados pelo `unittest`; são as especificações narrativas completas. Os testes Selenium executáveis ficam em `functional_tests/`. Seus métodos documentam em comentários Python a narrativa específica automatizada, intercalada às ações e verificações, com rastreabilidade para CT, RF, fluxo, passos e regras. Um método pode cobrir somente parte do cenário; seus comentários delimitam o recorte testado.

## Organização

- `usuarios/`: CT001, CT004, CT005 e CT006.
- `perfis/`: CT002 e CT003.
- `autenticacao/`: CT007, CT008 e CT009.
- `paineis/`: CT010.
