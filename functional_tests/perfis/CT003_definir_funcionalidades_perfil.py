# CT003 - Definir funcionalidades disponíveis por perfil
#
# Objetivo:
# Verificar se o Administrador do sistema consegue configurar as funcionalidades
# de um perfil, substituir integralmente uma configuração anterior e preservar a
# configuração já salva quando ocorrer uma falha.
#
# Requisitos:
# - RF02014 - Definir funcionalidades disponíveis por perfil
#
# Ator:
# - Administrador do sistema
#
# Pré-condições:
# - O Administrador do sistema está autenticado no BVApp.
# - Existe um perfil cadastrado, conforme CT002.
# - Existem funcionalidades disponíveis no sistema para seleção.
#
# [FP] - FLUXO PRINCIPAL: DEFINIR FUNCIONALIDADES DO PERFIL
# -----------------------------------------------------------------------------
# 1. O Administrador acessa a configuração de funcionalidades do perfil existente.
# 2. O sistema apresenta as funcionalidades existentes no sistema e a seleção
#    atualmente salva para o perfil.
# 3. O Administrador seleciona "Funcionalidade A" e "Funcionalidade B".
# 4. O Administrador confirma a configuração.
# 5. O sistema salva a seleção e informa que a configuração foi concluída.
# 6. O Administrador consulta novamente a configuração do perfil.
# 7. O sistema apresenta exatamente "Funcionalidade A" e "Funcionalidade B" como
#    funcionalidades habilitadas para o perfil. [RN1]
#
# [A1] - SUBSTITUIR A CONFIGURAÇÃO EXISTENTE
# -----------------------------------------------------------------------------
# 1. O Administrador abre a configuração de um perfil cuja seleção salva contém
#    "Funcionalidade A" e "Funcionalidade B".
# 2. O sistema apresenta a seleção atual.
# 3. O Administrador remove "Funcionalidade A" e adiciona "Funcionalidade C",
#    mantendo "Funcionalidade B". A nova seleção passa a ser B + C.
# 4. O Administrador confirma a alteração.
# 5. O sistema substitui integralmente a configuração anterior: mantém B, habilita
#    C e deixa de disponibilizar A para o perfil. [RN1]
# 6. O Administrador consulta novamente a configuração e verifica que o conjunto
#    habilitado corresponde exatamente à seleção B + C.
#
# [A2] - FALHA AO SALVAR A CONFIGURAÇÃO
# -----------------------------------------------------------------------------
# 1. O Administrador abre a configuração de um perfil cuja seleção salva contém
#    "Funcionalidade A" e "Funcionalidade B".
# 2. O Administrador executa os passos 3 e 4 de [A1] para solicitar a substituição
#    da configuração por B + C.
# 3. Ocorre uma falha durante o salvamento.
# 4. O sistema informa o motivo da falha.
# 5. O Administrador consulta novamente a configuração.
# 6. O sistema apresenta integralmente a configuração anterior A + B, sem salvar
#    parcialmente a nova seleção. [RN2]
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: Após a confirmação, o conjunto de funcionalidades habilitadas deve
#      corresponder exatamente à seleção realizada; funcionalidades removidas
#      deixam de estar disponíveis para o perfil.
# RN2: Em caso de falha, o sistema deve informar o motivo e preservar integralmente
#      a configuração anterior, sem salvar alterações parcialmente.
# RN3: A seleção deve conter funcionalidades existentes no sistema.
#
# Dados e resultados esperados:
# - Seleção A + B confirmada: somente A e B ficam habilitadas para o perfil.
# - Substituição de A + B por B + C: somente B e C ficam habilitadas.
# - Falha ao substituir A + B por B + C: A + B permanecem integralmente salvas.
#
# Autor:
# - Vitor Igor
