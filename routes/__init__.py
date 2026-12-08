"""阶段性注册后端业务 Blueprint，保持应用工厂独立。"""


from routes import auth, authorizations, events, inheritors, pages, projects, reports, techniques, works


def register_blueprints(app):
    auth.init_app(app)
    for module in (auth, pages, projects, inheritors, techniques, works, events, authorizations, reports):
        app.register_blueprint(module.bp)
