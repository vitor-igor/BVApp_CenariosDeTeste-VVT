# CT007 - Realizar login
#
# Objetivo:
# Verificar se o usuário consegue autenticar-se com e-mail, senha e perfil ativo
# associado à conta, e se o sistema impede o acesso quando as credenciais, a
# situação da conta ou o perfil selecionado não atendem às condições definidas.
#
# Requisitos:
# - RF02031 - Realizar login
# - RF02025 - Gestão de usuários (conta excluída logicamente não pode autenticar)
#
# Ator:
# - Usuário
#
# Pré-condições:
# - Existe uma conta cadastrada e ativa com credenciais válidas.
# - A conta possui ao menos um perfil ativo associado.
# - O perfil utilizado no fluxo principal possui funcionalidades configuradas,
#   conforme CT003.
#
# [FP] - FLUXO PRINCIPAL: AUTENTICAR USUÁRIO
# -----------------------------------------------------------------------------
# 1. O usuário acessa a tela de login.
# 2. O sistema apresenta os campos E-mail, Senha e seleção de perfil.
# 3. O usuário informa o e-mail e a senha válidos e seleciona um perfil ativo
#    associado à própria conta.
# 4. O usuário confirma o login.
# 5. O sistema verifica a correspondência das credenciais, o status ativo da conta,
#    a associação do perfil selecionado e o status ativo desse perfil. [RN1][RN2]
# 6. O sistema autentica o usuário, disponibiliza somente as funcionalidades
#    configuradas para o perfil selecionado e encaminha o usuário à tela inicial.
#    [RN3]
#
# [A1] - E-MAIL OU SENHA INCORRETOS
# -----------------------------------------------------------------------------
# 1. O usuário acessa a tela de login conforme os passos 1 e 2 de [FP].
# 2. O usuário informa um e-mail inexistente ou uma senha que não corresponde à
#    conta.
# 3. O usuário confirma o login.
# 4. O sistema impede a autenticação e apresenta uma mensagem adequada.
#
# [A2] - CONTA INATIVA
# -----------------------------------------------------------------------------
# 1. O usuário informa credenciais válidas de uma conta com status Inativo e
#    seleciona um perfil associado.
# 2. O usuário confirma o login.
# 3. O sistema impede a autenticação e informa que a conta inativa não pode acessar
#    o sistema. [RN1]
#
# [A3] - PERFIL INATIVO OU NÃO ASSOCIADO
# -----------------------------------------------------------------------------
# 1. O usuário informa credenciais válidas, mas seleciona um perfil que está Inativo
#    ou que não está associado à conta.
# 2. O usuário confirma o login.
# 3. O sistema impede a autenticação com o perfil selecionado e apresenta uma
#    mensagem adequada. [RN2]
#
# [A4] - CONTA EXCLUÍDA LOGICAMENTE
# -----------------------------------------------------------------------------
# 1. O usuário informa as credenciais de uma conta que foi excluída logicamente
#    conforme [A3] de CT001.
# 2. O usuário seleciona um perfil que estava associado à conta e confirma o login.
# 3. O sistema impede a autenticação da conta excluída logicamente. [RN4]
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: E-mail e senha devem corresponder a uma conta cadastrada e ativa.
# RN2: O perfil selecionado deve estar associado à conta e permanecer ativo.
# RN3: Após a autenticação, somente as funcionalidades configuradas para o perfil
#      escolhido devem ser disponibilizadas.
# RN4: Uma conta excluída logicamente não pode realizar autenticação, conforme
#      RF02025.
#
# Dados e resultados esperados:
# - Credenciais válidas, conta ativa e perfil ativo associado: autenticação concluída,
#   funcionalidades do perfil disponibilizadas e redirecionamento à tela inicial.
# - E-mail inexistente ou senha incorreta: acesso negado.
# - Conta inativa ou excluída logicamente: acesso negado.
# - Perfil inativo ou não associado: acesso negado com o perfil selecionado.
#
# Autor:
# - Vitor Igor
