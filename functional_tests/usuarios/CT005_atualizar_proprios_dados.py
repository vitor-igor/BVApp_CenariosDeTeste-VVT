# CT005 - Atualizar os próprios dados cadastrais
#
# Objetivo:
# Verificar se o usuário consegue atualizar nome e e-mail da própria conta e,
# quando ainda não possui associação com cooperado, informar opcionalmente o CPF
# para estabelecer um vínculo com cooperado cadastrado e disponível.
#
# Requisitos:
# - RF02027 - Atualizar os próprios dados cadastrais
#
# Ator:
# - Usuário autenticado
#
# Pré-condições:
# - O usuário está autenticado no BVApp.
# - A conta utilizada no fluxo principal ainda não possui associação com cooperado.
# - O novo e-mail não está associado a outra conta.
# - Para o fluxo de associação, existe um cooperado cadastrado e ainda não associado
#   a outra conta.
#
# [FP] - FLUXO PRINCIPAL: ATUALIZAR DADOS DA PRÓPRIA CONTA
# -----------------------------------------------------------------------------
# 1. O usuário acessa a área de atualização dos próprios dados cadastrais.
# 2. O sistema apresenta os dados atuais de nome e e-mail e disponibiliza a opção
#    de informar CPF, pois a conta ainda não possui associação com cooperado.
# 3. O usuário altera o nome e informa um novo e-mail ainda não utilizado por outra
#    conta. O usuário deixa o CPF sem preenchimento neste fluxo.
# 4. O usuário confirma a atualização.
# 5. O sistema verifica que nome e e-mail permanecem preenchidos e que o e-mail não
#    pertence a outra conta. [RN1][RN2]
# 6. O sistema atualiza os dados e apresenta uma mensagem de sucesso.
# 7. O usuário consulta novamente os próprios dados e verifica a atualização.
#
# [A1] - VINCULAR A CONTA A UM COOPERADO POR CPF
# -----------------------------------------------------------------------------
# 1. O usuário acessa a atualização dos próprios dados conforme [FP].
# 2. O usuário informa o CPF de um cooperado existente e ainda não associado a
#    outra conta.
# 3. O usuário confirma a atualização.
# 4. O sistema localiza o cooperado, estabelece a associação com a conta e atualiza
#    os dados válidos informados pelo usuário. [RN2]
# 5. O sistema apresenta uma mensagem de sucesso.
#
# [A2] - RECUSAR CAMPOS OBRIGATÓRIOS VAZIOS OU E-MAIL DUPLICADO
# -----------------------------------------------------------------------------
# 1. O usuário inicia a atualização conforme [FP].
# 2. Em uma tentativa, deixa o nome ou o e-mail sem preenchimento; em outra,
#    informa um e-mail que já pertence a outra conta.
# 3. O usuário confirma a atualização.
# 4. O sistema recusa a operação, informa o motivo e preserva os dados anteriores.
#    [RN1][RN3]
#
# [A3] - RECUSAR CPF INEXISTENTE OU COOPERADO JÁ VINCULADO
# -----------------------------------------------------------------------------
# 1. O usuário inicia a atualização conforme [FP] e informa um CPF.
# 2. O CPF informado não corresponde a um cooperado cadastrado ou corresponde a
#    um cooperado que já possui outra conta vinculada.
# 3. O usuário confirma a atualização.
# 4. O sistema recusa a associação, informa o problema e preserva os dados
#    anteriores da conta. [RN2][RN3]
#
# [A4] - TENTAR SUBSTITUIR UMA ASSOCIAÇÃO EXISTENTE
# -----------------------------------------------------------------------------
# 1. O usuário acessa a atualização dos próprios dados com uma conta que já possui
#    associação com um cooperado.
# 2. O usuário tenta informar outro CPF para substituir o vínculo existente.
# 3. O sistema não permite substituir a associação por esse fluxo e mantém o vínculo
#    anterior. [RN4]
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: Nome e e-mail devem permanecer preenchidos.
# RN2: O e-mail deve ser único. O CPF é opcional quando a conta ainda não possui
#      associação com cooperado; quando informado, deve corresponder a um cooperado
#      existente e disponível para associação.
# RN3: Em caso de erro, os dados anteriores devem ser preservados.
# RN4: Uma associação existente com cooperado não pode ser substituída por meio
#      da atualização dos próprios dados.
#
# Dados e resultados esperados:
# - Nome e e-mail válidos, sem CPF: dados atualizados e conta sem novo vínculo.
# - CPF de cooperado existente e disponível: conta associada ao cooperado.
# - Nome/e-mail vazio ou e-mail de outra conta: atualização recusada e dados
#   anteriores preservados.
# - CPF inexistente ou de cooperado já vinculado: associação recusada e dados
#   anteriores preservados.
# - Conta já associada e tentativa de informar outro CPF: substituição não permitida.
#
# Autor:
# - Vitor Igor
