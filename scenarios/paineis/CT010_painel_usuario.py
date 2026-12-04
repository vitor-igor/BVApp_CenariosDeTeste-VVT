# CT010 - Visualizar o próprio painel de usuário
#
# Objetivo:
# Verificar se o painel identifica o usuário autenticado e apresenta o cabeçalho,
# a barra lateral geral e as informações correspondentes ao perfil ativo e à
# existência de associação com um cooperado.
#
# Requisitos:
# - RF02029 - Visualizar o próprio painel de usuário
#
# Ator:
# - Usuário autenticado
#
# Pré-condições:
# - O usuário está autenticado no BVApp, conforme CT007.
# - Para o fluxo principal, a conta possui o perfil Cooperado ativo e está associada
#   a um registro de cooperado com os dados relacionados cadastrados.
# - Para o fluxo alternativo A1, a conta possui um perfil administrativo ativo.
# - Para o fluxo alternativo A2, a conta possui o perfil Cooperado ativo, mas não
#   está associada a um registro de cooperado.
#
# [FP] - FLUXO PRINCIPAL: PAINEL COM PERFIL COOPERADO ASSOCIADO
# -----------------------------------------------------------------------------
# 1. O usuário acessa o painel da própria conta com o perfil Cooperado ativo.
# 2. O sistema identifica o usuário autenticado e apresenta o cabeçalho e a barra
#    lateral geral.
# 3. O sistema verifica a associação da conta com um registro de cooperado.
# 4. O sistema apresenta os dados pessoais, de contato e endereço desse cooperado,
#    seu cargo e as usinas e unidades consumidoras associadas. [RN2]
# 5. O usuário verifica que as informações apresentadas correspondem ao cooperado
#    associado à própria conta.
#
# [A1] - VISUALIZAR PAINEL COM PERFIL ADMINISTRATIVO
# -----------------------------------------------------------------------------
# 1. O usuário acessa o próprio painel utilizando um perfil administrativo ativo.
# 2. O sistema identifica o usuário autenticado e apresenta o cabeçalho e a barra
#    lateral geral.
# 3. O sistema apresenta o nome, o e-mail e os perfis vinculados à conta. [RN3]
# 4. O usuário verifica que os dados apresentados correspondem à própria conta.
#
# [A2] - VISUALIZAR PAINEL COM PERFIL COOPERADO SEM ASSOCIAÇÃO
# -----------------------------------------------------------------------------
# 1. O usuário acessa o próprio painel utilizando o perfil Cooperado, mas a conta
#    não possui associação com um registro de cooperado.
# 2. O sistema identifica o usuário autenticado e apresenta o cabeçalho e a barra
#    lateral geral. [RN1]
# 3. Como não existe registro de cooperado associado, o fluxo não verifica dados
#    pessoais, de contato, endereço, cargo, usinas ou unidades consumidoras de
#    cooperado. Não se pressupõe mensagem de erro ou conteúdo substituto.
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: O painel deve apresentar a identificação do usuário autenticado, o cabeçalho
#      e a barra lateral geral.
# RN2: Quando o perfil ativo for Cooperado e houver associação com um registro de
#      cooperado, o painel deve apresentar os dados pessoais, de contato e endereço
#      desse cooperado, seu cargo e as usinas e unidades consumidoras associadas.
# RN3: Para perfis administrativos, o painel deve apresentar nome, e-mail e perfis
#      vinculados à conta.
#
# Dados e resultados esperados:
# - Perfil Cooperado com associação: identificação, cabeçalho, barra lateral e dados
#   pessoais, de contato, endereço, cargo, usinas e unidades consumidoras do
#   cooperado associado.
# - Perfil administrativo: identificação, cabeçalho, barra lateral, nome, e-mail e
#   perfis vinculados à própria conta.
# - Perfil Cooperado sem associação: identificação, cabeçalho e barra lateral;
#   não são exigidos dados específicos de um cooperado não associado.
#
# Autor:
# - Vitor Igor
