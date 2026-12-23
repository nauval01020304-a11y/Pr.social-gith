
import os
import secrets
from flask import request, Response


def protect(app):

    @app.before_request
    def require_login():
        username = os.environ.get("ADMIN_USERNAME")
        password = os.environ.get("ADMIN_PASSWORD")

        if not username or not password:
            return "Login belum dikonfigurasi.", 503

        auth = request.authorization

        if (
            not auth
            or not secrets.compare_digest(auth.username or "", username)
            or not secrets.compare_digest(auth.password or "", password)
        ):
            return Response(
                "Login diperlukan.",
                401,
                {"WWW-Authenticate": 'Basic realm="PR.social Manager"'}
            )
