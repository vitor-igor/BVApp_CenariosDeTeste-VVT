# CT001 - Gerenciar usuários
#
# Objetivo:
# Verificar se Administrador do sistema e Gestor conseguem cadastrar, consultar,
# pesquisar, atualizar, alterar o status e excluir logicamente contas de usuários,
# respeitando as validações e as regras de associação com cooperados e perfis.
#
# Requisitos:
# - RF02025 - Gestão de usuários
#
# Ator:
# - Administrador do sistema ou Gestor
#
# Pré-condições:
# - O ator está autenticado no BVApp.
# - Existe pelo menos um perfil ativo disponível para associação.
# - O e-mail utilizado no cadastro ainda não pertence a outra conta.
# - Para os fluxos de associação, existem cooperados ativos e inativos sem conta
#   vinculada, além de um cooperado que já possui uma conta associada.
# - Para o fluxo de exclusão, existe uma conta que pode ser excluída logicamente.
#
# [FP] - FLUXO PRINCIPAL: CADASTRAR USUÁRIO
# -----------------------------------------------------------------------------
# 1. O ator acessa a área de Gestão de Usuários e seleciona a opção de cadastro.
# 2. O sistema apresenta os campos Nome, E-mail, Senha, Status e Perfis associados,
#    além do campo CPF para os casos em que houver associação com cooperado.
# 3. O ator informa o nome "Usuário Teste VVT", o e-mail "teste.vvt.01@example.com",
#    a senha "Teste@1234" e seleciona um perfil ativo. O ator não informa CPF nem
#    Status neste fluxo.
# 4. O ator confirma o cadastro.
# 5. O sistema verifica o preenchimento de Nome, E-mail e Senha, a unicidade do
#    e-mail, a complexidade da senha e a seleção de ao menos um perfil ativo. [RN1]
# 6. O sistema cria a conta como Ativa, pois não foi informado um status e não há
#    associação com cooperado inativo. O perfil selecionado é associado à conta.
#    [RN2]
# 7. O sistema apresenta a confirmação do cadastro.
#
# [A1] - CONSULTAR, PESQUISAR E FILTRAR USUÁRIOS
# -----------------------------------------------------------------------------
# 1. O ator acessa a opção de consulta/listagem de usuários.
# 2. O sistema apresenta as contas que não foram excluídas logicamente.
# 3. O ator informa um trecho do nome ou do e-mail no campo de pesquisa e solicita
#    a busca.
# 4. O sistema apresenta as contas cujo nome ou e-mail contém o trecho informado,
#    sem diferenciar letras maiúsculas e minúsculas. [RN4]
# 5. O ator pode aplicar filtros por status, cooperado associado e perfil associado.
# 6. O sistema apresenta somente as contas que atendem aos filtros selecionados.
#    [RN4]
# 7. O ator pode ordenar os resultados por nome ou e-mail, em ordem crescente ou
#    decrescente, e selecionar uma conta da listagem.
# 8. O sistema apresenta os dados disponíveis da conta selecionada.
#
# [A2] - ATUALIZAR DADOS E STATUS DE USUÁRIO
# -----------------------------------------------------------------------------
# 1. O ator executa [A1] até localizar e selecionar a conta que deseja atualizar.
# 2. O sistema apresenta os dados atuais da conta para edição.
# 3. O ator altera o nome e/ou o e-mail e modifica o status da conta, quando
#    necessário. A associação de perfis é tratada em CT004, e a alteração da
#    própria senha é tratada em CT006.
# 4. O ator confirma a atualização.
# 5. O sistema valida os dados atualizados e impede que o e-mail passe a pertencer
#    a outra conta. [RN1]
# 6. O sistema salva o nome, o e-mail e o status informados e apresenta a confirmação.
# 7. O ator executa [A1] novamente e verifica os dados atualizados.
#
# [A3] - EXCLUIR USUÁRIO LOGICAMENTE
# -----------------------------------------------------------------------------
# 1. O ator executa [A1] até localizar e selecionar a conta que deseja excluir.
# 2. O ator solicita a exclusão da conta e confirma a operação, caso o sistema
#    solicite confirmação.
# 3. O sistema realiza a exclusão lógica, preserva o registro e retira a conta das
#    consultas usuais. A conta excluída não pode realizar uma nova autenticação.
#    [RN3]
# 4. O ator executa [A1] novamente e verifica que a conta não aparece nos
#    resultados usuais.
# 5. A tentativa de autenticação da conta excluída é verificada em CT007 [A4].
#
# [A4] - CADASTRAR CONTA VINCULADA A COOPERADO ATIVO
# -----------------------------------------------------------------------------
# 1. O ator inicia o cadastro conforme os passos 1 e 2 de [FP].
# 2. O ator informa o CPF de um cooperado ativo que ainda não possui conta
#    vinculada, preenche os demais campos obrigatórios e seleciona ao menos um
#    perfil ativo.
# 3. O ator confirma o cadastro.
# 4. O sistema localiza o cooperado, associa a conta ao registro encontrado e
#    utiliza o nome cadastrado do cooperado na conta. [RN5]
# 5. Como o cooperado está ativo e o status não foi informado, o sistema cria a
#    conta como Ativa e apresenta a confirmação do cadastro. [RN2]
#
# [A5] - CADASTRAR CONTA VINCULADA A COOPERADO INATIVO
# -----------------------------------------------------------------------------
# 1. O ator inicia o cadastro conforme os passos 1 e 2 de [FP].
# 2. O ator informa o CPF de um cooperado inativo que ainda não possui conta
#    vinculada, preenche os demais campos obrigatórios e seleciona ao menos um
#    perfil ativo.
# 3. O ator confirma o cadastro.
# 4. O sistema localiza o cooperado, associa a conta ao registro e utiliza o nome
#    cadastrado do cooperado.
# 5. O sistema cria a conta como Inativa, pois ela está vinculada a um cooperado
#    inativo, e apresenta a confirmação do cadastro. [RN2][RN5]
#
# [A6] - RECUSAR CADASTRO COM DADOS INVÁLIDOS
# -----------------------------------------------------------------------------
# 1. O ator inicia o cadastro conforme os passos 1 e 2 de [FP].
# 2. Em tentativas distintas, deixa Nome, E-mail ou Senha sem preenchimento, utiliza
#    um e-mail já cadastrado, informa uma senha fora da complexidade exigida ou
#    não seleciona nenhum perfil ativo.
# 3. O ator confirma cada tentativa de cadastro.
# 4. O sistema recusa cada operação inválida, informa o motivo e não cria a conta.
#    [RN1]
#
# [A7] - RECUSAR ASSOCIAÇÃO COM COOPERADO INEXISTENTE OU JÁ VINCULADO
# -----------------------------------------------------------------------------
# 1. O ator inicia o cadastro conforme os passos 1 e 2 de [FP].
# 2. O ator informa um CPF que não corresponde a um cooperado cadastrado ou que
#    corresponde a um cooperado que já possui outra conta vinculada.
# 3. O ator preenche os demais dados obrigatórios e confirma o cadastro.
# 4. O sistema recusa o cadastro, informa o problema e não cria uma conta nem
#    estabelece uma associação parcial. [RN5]
#
# [A8] - RECUSAR ATUALIZAÇÃO COM E-MAIL DUPLICADO
# -----------------------------------------------------------------------------
# 1. O ator executa [A1] e, em seguida, [A2] até chegar à edição da conta.
# 2. O ator informa um e-mail que já pertence a outra conta e confirma a alteração.
# 3. O sistema recusa a atualização, informa a duplicidade e preserva os dados
#    anteriores da conta. [RN1]
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: Nome, E-mail e Senha são obrigatórios no cadastro; o e-mail deve ser único;
#      a senha deve possuir no mínimo 8 caracteres, incluindo letras, números e
#      caracteres especiais; uma atualização não pode gerar e-mail duplicado.
# RN2: A conta deve possuir ao menos um perfil ativo selecionado no fluxo
#      administrativo. Quando o status não for informado, a conta será criada
#      como Ativa, exceto quando estiver vinculada a um cooperado inativo, caso
#      em que será criada como Inativa.
# RN3: A exclusão é lógica: o registro é preservado, deixa de aparecer nas consultas
#      usuais e não pode ser utilizado para uma nova autenticação.
# RN4: A pesquisa considera nome ou e-mail; a listagem também permite filtrar por
#      status, cooperado associado e perfil associado. A ordenação disponível no
#      código-base considera nome ou e-mail em ordem crescente ou decrescente.
# RN5: Quando CPF for informado, deve existir um cooperado correspondente e ainda
#      não associado a outra conta. A conta deve utilizar o nome cadastrado do
#      cooperado; se não houver correspondência ou o cooperado já estiver vinculado,
#      o cadastro deve ser recusado.
#
# Dados e resultados esperados:
# - Nome, e-mail único, senha válida, perfil ativo e status omitido: conta criada
#   como Ativa e associada ao perfil selecionado.
# - Pesquisa por trecho de nome ou e-mail: resultados correspondentes apresentados.
# - Filtros por status, cooperado ou perfil: somente contas compatíveis apresentadas.
# - CPF de cooperado ativo sem conta: conta associada e criada como Ativa, com o
#   nome cadastrado do cooperado.
# - CPF de cooperado inativo sem conta: conta associada e criada como Inativa.
# - CPF inexistente ou de cooperado já vinculado: cadastro recusado, sem registro
#   ou vínculo parcial.
# - Campo obrigatório ausente, e-mail duplicado, senha inválida ou ausência de
#   perfil ativo: cadastro recusado.
# - Atualização com e-mail já usado por outra conta: atualização recusada e dados
#   anteriores preservados.
# - Exclusão lógica: conta ausente das consultas usuais e impedida de autenticar.
#
# Autor:
# - Vitor Igor
