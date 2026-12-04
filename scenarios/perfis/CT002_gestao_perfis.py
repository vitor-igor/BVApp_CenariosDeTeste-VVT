# CT002 - Gerenciar perfis de acesso
#
# Objetivo:
# Verificar se o Administrador do sistema consegue cadastrar, consultar, pesquisar,
# atualizar, alterar o status e excluir logicamente perfis de acesso, respeitando
# os limites dos campos, a unicidade do nome e as restrições de exclusão.
#
# Requisitos:
# - RF02013 - Gestão de perfis de acesso
#
# Ator:
# - Administrador do sistema
#
# Pré-condições:
# - O Administrador do sistema está autenticado no BVApp.
# - Não existe perfil com o nome utilizado no cadastro do fluxo principal.
# - Para o fluxo de exclusão bloqueada, existe um perfil associado a pelo menos
#   uma conta não excluída por meio de um vínculo ativo.
#
# [FP] - FLUXO PRINCIPAL: CADASTRAR PERFIL
# -----------------------------------------------------------------------------
# 1. O Administrador do sistema acessa a área de Gestão de Perfis e seleciona a
#    opção de cadastro.
# 2. O sistema apresenta os campos Nome, Descrição e Status.
# 3. O Administrador informa o nome "PERFIL_TESTE_VVT" e a descrição "Perfil criado
#    para validar o gerenciamento de acessos." e deixa o status sem preenchimento.
# 4. O Administrador confirma o cadastro.
# 5. O sistema valida os limites dos campos e verifica que não existe outro perfil
#    com o mesmo nome. [RN1][RN2]
# 6. O sistema cadastra o perfil com status Ativo, pois o status não foi informado,
#    e apresenta uma confirmação. [RN3]
#
# [A1] - CONSULTAR E PESQUISAR PERFIS
# -----------------------------------------------------------------------------
# 1. O Administrador acessa a opção de consulta/listagem de perfis.
# 2. O sistema apresenta os perfis disponíveis nas consultas usuais, sem exibir os
#    perfis excluídos logicamente. [RN4]
# 3. O Administrador informa um trecho do nome do perfil e solicita a busca.
# 4. O sistema apresenta os perfis cujos nomes contêm o trecho informado, sem
#    diferenciar letras maiúsculas e minúsculas. [RN5]
# 5. O Administrador pode ordenar os resultados por nome ou status, em ordem
#    crescente ou decrescente.
# 6. O Administrador seleciona um perfil da lista e o sistema apresenta seus dados.
#
# [A2] - ATUALIZAR DADOS E STATUS DO PERFIL
# -----------------------------------------------------------------------------
# 1. O Administrador executa [A1] até localizar e selecionar o perfil que deseja
#    atualizar.
# 2. O sistema apresenta os dados atuais do perfil para edição.
# 3. O Administrador altera o nome e/ou a descrição e modifica o status para Ativo
#    ou Inativo, conforme necessário.
# 4. O Administrador confirma a atualização.
# 5. O sistema valida os limites dos campos e impede que o nome informado seja
#    utilizado por outro perfil. [RN1][RN2]
# 6. O sistema salva os dados e o status atualizados e apresenta a confirmação.
# 7. O Administrador executa [A1] novamente e verifica os dados atualizados.
#
# [A3] - EXCLUIR PERFIL LOGICAMENTE
# -----------------------------------------------------------------------------
# 1. O Administrador executa [A1] até localizar e selecionar um perfil que não
#    possui vínculo ativo com conta de usuário não excluída.
# 2. O Administrador solicita a exclusão do perfil e confirma a operação, caso o
#    sistema solicite confirmação.
# 3. O sistema realiza a exclusão lógica, preserva o registro e retira o perfil das
#    consultas usuais. [RN4]
# 4. O Administrador executa [A1] novamente e verifica que o perfil não aparece
#    nos resultados usuais.
#
# [A4] - RECUSAR NOME DUPLICADO
# -----------------------------------------------------------------------------
# 1. O Administrador inicia o cadastro conforme os passos 1 a 3 de [FP], mas
#    informa um nome que já pertence a outro perfil.
# 2. O Administrador confirma o cadastro.
# 3. O sistema recusa a operação, informa a duplicidade e não cria o perfil. [RN2]
# 4. A mesma validação deve ser aplicada se o nome duplicado for informado durante
#    a execução de [A2]; nesse caso, os dados anteriores devem permanecer salvos.
#
# [A5] - RECUSAR CAMPOS FORA DOS LIMITES
# -----------------------------------------------------------------------------
# 1. O Administrador inicia o cadastro conforme [FP] ou executa [A2] para atualizar
#    um perfil existente.
# 2. O Administrador informa um nome com menos de 3 ou mais de 100 caracteres,
#    ou uma descrição com menos de 5 ou mais de 500 caracteres.
# 3. O Administrador confirma a operação.
# 4. O sistema recusa o cadastro ou a atualização e informa quais campos não
#    atendem aos limites definidos. [RN1]
# 5. Em caso de atualização, os dados anteriormente salvos permanecem inalterados.
#
# [A6] - RECUSAR EXCLUSÃO DE PERFIL COM VÍNCULO ATIVO
# -----------------------------------------------------------------------------
# 1. O Administrador executa [A1] até localizar um perfil associado a uma conta
#    não excluída por meio de um vínculo ativo.
# 2. O Administrador solicita a exclusão do perfil.
# 3. O sistema recusa a exclusão, informa que o perfil possui usuários vinculados
#    e preserva o perfil e seus vínculos. [RN6]
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: O nome deve possuir entre 3 e 100 caracteres e a descrição entre 5 e 500.
# RN2: Não podem existir dois perfis com o mesmo nome.
# RN3: Quando o status não for informado no cadastro, o perfil deve ser criado
#      como Ativo.
# RN4: A exclusão é lógica: o registro é preservado e deixa de aparecer nas
#      consultas usuais.
# RN5: A pesquisa considera o nome do perfil, com correspondência parcial e sem
#      diferenciar letras maiúsculas e minúsculas. A ordenação disponível no
#      código-base considera nome ou status em ordem crescente ou decrescente.
# RN6: O código-base impede a exclusão lógica quando existe vínculo ativo entre o
#      perfil e uma conta de usuário não excluída.
#
# Dados e resultados esperados:
# - Nome e descrição dentro dos limites, sem status informado: perfil cadastrado
#   como Ativo.
# - Pesquisa por trecho do nome: perfis correspondentes apresentados.
# - Nome já utilizado por outro perfil: cadastro/atualização recusado.
# - Nome ou descrição fora dos limites: cadastro/atualização recusado; em edição,
#   os dados anteriores permanecem salvos.
# - Atualização válida: nome, descrição e status atualizados são apresentados.
# - Exclusão lógica sem vínculo ativo: perfil ausente das consultas usuais, com
#   registro preservado.
# - Exclusão com vínculo ativo a conta não excluída: operação recusada e vínculos
#   preservados.
#
# Autor:
# - Vitor Igor
