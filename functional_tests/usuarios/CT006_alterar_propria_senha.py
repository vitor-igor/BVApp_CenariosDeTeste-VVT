# CT006 - Alterar a própria senha
#
# Objetivo:
# Verificar se o usuário consegue alterar a senha da própria conta informando a
# senha atual, uma nova senha que atenda aos requisitos de complexidade e uma
# confirmação idêntica à nova senha.
#
# Requisitos:
# - RF02028 - Alterar a própria senha
#
# Ator:
# - Usuário autenticado
#
# Pré-condições:
# - O usuário está autenticado no BVApp.
# - O usuário conhece a senha atual da conta.
#
# [FP] - FLUXO PRINCIPAL: ALTERAR A PRÓPRIA SENHA
# -----------------------------------------------------------------------------
# 1. O usuário acessa a opção de alteração de senha.
# 2. O sistema apresenta os campos Senha Atual, Nova Senha e Confirmação da Nova
#    Senha.
# 3. O usuário informa a senha atual correta.
# 4. O usuário informa a nova senha "NovaSenha@123", que possui no mínimo 8
#    caracteres e inclui letras, números e caracteres especiais.
# 5. O usuário repete a nova senha no campo de confirmação.
# 6. O usuário confirma a alteração.
# 7. O sistema valida a senha atual, a complexidade da nova senha e a igualdade
#    entre a nova senha e sua confirmação. [RN1][RN2][RN3]
# 8. O sistema atualiza a senha e apresenta uma mensagem de sucesso.
#
# [A1] - SENHA ATUAL INCORRETA
# -----------------------------------------------------------------------------
# 1. O usuário executa os passos 1 e 2 de [FP].
# 2. O usuário informa uma senha atual diferente da cadastrada.
# 3. O usuário informa uma nova senha válida e repete o mesmo valor na confirmação.
# 4. O usuário confirma a operação.
# 5. O sistema recusa a alteração, informa que a senha atual está incorreta e
#    mantém a senha cadastrada anteriormente. [RN3]
#
# [A2] - NOVA SENHA FORA DA COMPLEXIDADE EXIGIDA
# -----------------------------------------------------------------------------
# 1. O usuário executa os passos 1 e 2 de [FP].
# 2. O usuário informa a senha atual correta e uma nova senha com menos de 8
#    caracteres ou sem letras, números ou caracteres especiais.
# 3. O usuário repete o valor no campo de confirmação e confirma a operação.
# 4. O sistema recusa a alteração, informa o motivo e mantém a senha anterior.
#    [RN1][RN3]
#
# [A3] - CONFIRMAÇÃO DIFERENTE DA NOVA SENHA
# -----------------------------------------------------------------------------
# 1. O usuário executa os passos 1 e 2 de [FP].
# 2. O usuário informa a senha atual correta e uma nova senha válida.
# 3. O usuário informa no campo de confirmação um valor diferente da nova senha.
# 4. O usuário confirma a operação.
# 5. O sistema recusa a alteração, informa o problema e mantém a senha anterior.
#    [RN2][RN3]
#
# [RN] - REGRAS DE NEGÓCIO
# -----------------------------------------------------------------------------
# RN1: A nova senha deve possuir no mínimo 8 caracteres e incluir letras, números
#      e caracteres especiais.
# RN2: A confirmação deve ser idêntica à nova senha.
# RN3: A senha atual deve corresponder à senha cadastrada. Se qualquer validação
#      falhar, a senha não deve ser alterada e o sistema deve informar o motivo.
#
# Dados e resultados esperados:
# - Senha atual correta, nova senha válida e confirmação idêntica: senha alterada.
# - Senha atual incorreta: alteração recusada e senha anterior preservada.
# - Nova senha fora dos requisitos de complexidade: alteração recusada.
# - Confirmação diferente da nova senha: alteração recusada.
#
# Autor:
# - Vitor Igor
