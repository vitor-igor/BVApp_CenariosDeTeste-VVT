# CT004 - Gerenciar perfis associados a uma conta
#
# Objetivo:
# Verificar se Administrador do sistema e Gestor conseguem substituir os perfis
# associados a uma conta, permitindo um ou mais perfis ativos, impedindo vínculos
# duplicados e preservando a associação anterior quando ocorrer uma falha.
#
# Requisitos:
# - RF02026 - Gerenciar perfis associados a uma conta
#
# Atores:
# - Administrador do sistema ou Gestor
#
# Pré-condições:
# - O ator está autenticado no BVApp.
# - Existe uma conta de usuário cadastrada, conforme CT001.
# - Existem pelo menos três perfis ativos e um perfil inativo, conforme CT002.
# - A conta selecionada possui inicialmente ao menos um perfil ativo associado.
# - Para verificar a invalidação do token, existe uma sessão ativa da conta afetada
#   utilizando a configuração de acesso anterior.
#
# [FP] - FLUXO PRINCIPAL: SUBSTITUIR PERFIS ASSOCIADOS À CONTA
# -----------------------------------------------------------------------------
# 1. O ator acessa a Gestão de Usuários e seleciona a conta cujos perfis deseja
#    alterar.
# 2. O sistema apresenta os perfis atualmente associados à conta e os perfis
#    disponíveis para associação.
# 3. O ator seleciona um novo conjunto com dois perfis ativos, por exemplo
#    "Financeiro" e "Gestor", removendo da seleção um perfil anteriormente
#    associado.
# 4. O ator confirma a alteração.
# 5. O sistema verifica que não há perfis duplicados, que todos os perfis
#    selecionados estão ativos e que a conta manterá ao menos um perfil ativo.
#    [RN1][RN2]
# 6. O sistema substitui os vínculos anteriores pelo conjunto selecionado, sem
#    manter os perfis removidos. [RN3]
# 7. O sistema atualiza as funcionalidades disponíveis para a conta conforme as
#    configurações dos perfis selecionados e invalida o token que esteja utilizando
#    uma configuração de acesso desatualizada. [RN3]
# 8. O sistema apresenta a confirmação da alteração.
# 9. O ator consulta os perfis associados e verifica que correspondem exatamente
#    à seleção confirmada.
# 10. Na sessão da conta afetada, o usuário tenta reutilizar o token anterior.
# 11. O sistema rejeita o token invalidado; após autenticar-se novamente, o usuário
#     passa a utilizar as funcionalidades correspondentes à configuração atual.
#
# [A1] - TENTAR ASSOCIAR PERFIL INATIVO
# -----------------------------------------------------------------------------
# 1. O ator seleciona uma conta conforme os passos 1 e 2 de [FP].
# 2. O ator inclui na seleção um perfil que está Inativo.
# 3. O ator confirma a alteração.
# 4. O sistema recusa a associação e informa o motivo; os vínculos anteriores
#    permanecem inalterados. [RN2]
#
# [A2] - TENTAR DEIXAR A CONTA SEM PERFIL ATIVO
# -----------------------------------------------------------------------------
# 1. O ator seleciona uma conta conforme os passos 1 e 2 de [FP].
# 2. O ator remove todos os perfis ativos da seleção ou seleciona somente perfis
#    inativos.
# 3. O ator confirma a alteração.
# 4. O sistema recusa a operação, pois a conta deve manter ao menos um perfil ativo,
#    e preserva os vínculos anteriores. [RN2]
#
# [A3] - TENTAR ASSOCIAR O MESMO PERFIL MAIS DE UMA VEZ
# -----------------------------------------------------------------------------
# 1. O ator seleciona uma conta conforme os passos 1 e 2 de [FP].
# 2. O ator inclui o mesmo perfil mais de uma vez na seleção.
# 3. O ator confirma a alteração.
# 4. O sistema impede a associação duplicada, informa o problema e mantém os
#    vínculos anteriores. [RN1]
#
# [A4] - FALHA DURANTE A SUBSTITUIÇÃO
# -----------------------------------------------------------------------------
# 1. O ator inicia a alteração dos perfis associados conforme os passos 1 a 4 de
#    [FP], selecionando um conjunto válido.
# 2. Ocorre uma falha durante o salvamento.
# 3. O sistema informa o problema.
# 4. O ator consulta novamente os perfis associados à conta.
# 5. O sistema apresenta integralmente o conjunto anterior, sem adicionar ou
#    remover vínculos parcialmente. [RN4]
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: Uma conta pode possuir um ou mais perfis associados, sem associações
#      duplicadas.
# RN2: Somente perfis ativos podem ser associados e a conta deve manter ao menos
#      um perfil ativo.
# RN3: Após a confirmação, os perfis associados devem corresponder exatamente à
#      seleção realizada; as funcionalidades disponíveis devem refletir a nova
#      configuração e tokens com configuração de acesso desatualizada devem ser
#      invalidados.
# RN4: Em caso de falha, o sistema deve informar o problema e preservar
#      integralmente os vínculos anteriores, sem atualização parcial.
#
# Dados e resultados esperados:
# - Seleção válida com dois perfis ativos: a conta fica associada exatamente aos
#   dois perfis selecionados e seus acessos são atualizados.
# - Perfil inativo ou associação duplicada: operação recusada e vínculos anteriores
#   preservados.
# - Seleção sem perfil ativo: operação recusada e ao menos um vínculo ativo mantido.
# - Falha durante o salvamento: nenhuma alteração parcial é persistida.
# - Token anterior: rejeitado após a alteração dos perfis associados.
#
# Autor:
# - Vitor Igor
