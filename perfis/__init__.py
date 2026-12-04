from flask import Blueprint

perfis_bp = Blueprint(
    "perfis",
    __name__,
    url_prefix="/perfis",
    template_folder="templates",
)

from . import routes