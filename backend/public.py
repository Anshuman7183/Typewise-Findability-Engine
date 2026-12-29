"""Start only the live checker, for a free host on the internet: python -m backend.public

The website itself stays on GitHub Pages. The host (Render, see render.yaml) gives two
environment variables: PORT and GROQ_API_KEY. The key is never printed, and no request is
logged. On your own computer use python -m backend.start instead.
"""

import ipaddress
import os

import uvicorn

from . import settings
from .main import create_app


def visitor_address(request):
    """Behind Render every request comes from its proxy, which writes the visitor's address
    first in X-Forwarded-For. A visitor can fake it, so the daily limit is the real
    protection. Anything that is not an address shares one count."""
    first = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    try:
        return str(ipaddress.ip_address(first))
    except ValueError:
        return "unknown"


def public_app(environ=os.environ, **parts):
    env = {"GROQ_API_KEY": environ.get("GROQ_API_KEY", "").strip()}
    return create_app([settings.PUBLIC_SITE], env, visitor=visitor_address, **parts)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", settings.PORT))
    print(f"Live checker for {settings.PUBLIC_SITE} on port {port}", flush=True)
    # No request log, and no error log, because it could hold what a visitor wrote.
    uvicorn.run(public_app(), host="0.0.0.0", port=port, access_log=False, log_level="critical",
                proxy_headers=False, server_header=False)
