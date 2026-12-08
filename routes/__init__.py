"""阶段性注册后端业务 Blueprint，保持应用工厂独立。"""


from routes import auth, inheritors, projects, techniques


def register_blueprints(app):
    auth.init_app(app)
    for module in (auth, projects, inheritors, techniques):
        app.register_blueprint(module.bp)
