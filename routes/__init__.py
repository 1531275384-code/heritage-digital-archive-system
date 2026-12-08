"""阶段性注册后端业务 Blueprint，保持应用工厂独立。"""


from routes import auth


def register_blueprints(app):
    auth.init_app(app)
    app.register_blueprint(auth.bp)
