from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__, static_folder="../static", static_url_path="/static")

    app.config.from_object("config.settings.Config")

    if test_config is not None:
        app.config.update(test_config)

    if not app.config.get("SECRET_KEY") and not app.config.get("TESTING"):
        raise RuntimeError(
            "Configure a variável de ambiente SECRET_KEY antes de iniciar a aplicação."
        )

    from autenticacao import autenticacao_bp
    from autenticacao.logout import logout_bp
    from autenticacao.perfil_ativo import perfil_ativo_bp
    from perfis import perfis_bp
    from usuarios import usuarios_bp
    from usuarios.alterar_senha import alterar_senha_bp
    from usuarios.dados_cadastrais import dados_cadastrais_bp
    from usuarios.painel import painel_bp

    app.register_blueprint(autenticacao_bp)
    app.register_blueprint(logout_bp)
    app.register_blueprint(perfil_ativo_bp)
    app.register_blueprint(perfis_bp)
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(alterar_senha_bp)
    app.register_blueprint(dados_cadastrais_bp)
    app.register_blueprint(painel_bp)

    return app
