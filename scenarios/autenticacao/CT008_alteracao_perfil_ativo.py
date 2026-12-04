# CT008 - Alterar o perfil ativo durante a sessão
#
# Objetivo:
# Verificar se o usuário autenticado consegue alternar entre perfis ativos
# associados à própria conta e se o sistema atualiza o contexto e as
# funcionalidades disponibilizadas após a troca.
#
# Requisitos:
# - RF02032 - Alterar o perfil ativo durante a sessão
#
# Ator:
# - Usuário autenticado com mais de um perfil associado
#
# Pré-condições:
# - O usuário está autenticado no BVApp.
# - A conta possui pelo menos dois perfis ativos associados.
# - Um dos perfis está selecionado como perfil ativo na sessão.
#
# [FP] - FLUXO PRINCIPAL: ALTERAR PERFIL ATIVO
# -----------------------------------------------------------------------------
# 1. O usuário aciona a opção de alteração do perfil ativo.
# 2. O sistema apresenta somente os perfis ativos associados à conta.
# 3. O usuário seleciona outro perfil ativo da lista.
# 4. O usuário confirma a troca.
# 5. O sistema atualiza o perfil ativo e as funcionalidades disponíveis conforme
#    a configuração do novo perfil. [RN1]
# 6. O sistema atualiza as informações apresentadas ao usuário e o encaminha à
#    página inicial do contexto selecionado.
# 7. O usuário verifica que o novo perfil está ativo e que as funcionalidades
#    disponíveis correspondem a esse perfil.
#
# [A1] - TENTAR SELECIONAR PERFIL NÃO ASSOCIADO À CONTA
# -----------------------------------------------------------------------------
# 1. O usuário tenta selecionar um perfil que não está associado à própria conta.
# 2. O usuário confirma a troca.
# 3. O sistema recusa a operação e mantém o perfil anteriormente ativo. [RN2]
#
# [A2] - TENTAR SELECIONAR PERFIL INATIVO
# -----------------------------------------------------------------------------
# 1. O usuário tenta selecionar um perfil associado à conta, mas cujo status é
#    Inativo.
# 2. O usuário confirma a troca.
# 3. O sistema recusa a operação e mantém o perfil anteriormente ativo. [RN1][RN2]
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: A lista de seleção deve apresentar apenas perfis ativos associados à conta;
#      após a troca, as funcionalidades disponíveis devem corresponder à
#      configuração do novo perfil.
# RN2: A troca deve ser recusada quando o perfil escolhido não estiver associado
#      à conta ou estiver inativo.
#
# Dados e resultados esperados:
# - Outro perfil ativo associado à conta: perfil ativo atualizado, funcionalidades
#   e informações atualizadas e redirecionamento à página inicial do contexto.
# - Perfil não associado: troca recusada e perfil anterior mantido.
# - Perfil inativo: troca recusada e perfil anterior mantido.
#
# Autor:
# - Vitor Igor
