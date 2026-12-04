from flask import Blueprint

autenticacao_bp = Blueprint(
    "autenticacao",
    __name__,
    template_folder="templates",
)

from . import routes