# Third-party notices

No project license is currently granted for the original RentalCRM source code. Do not reuse, redistribute, or publish derivatives of the project code until the copyright holder confirms the authorship and selects a license. Third-party software and assets keep their own licenses.

## Web dependencies

- Bootstrap 5.3: MIT ([official license FAQ](https://getbootstrap.com/docs/5.3/about/license/)). Loaded from jsDelivr in the templates. Bootstrap documentation is CC BY 3.0; the documentation is not redistributed here.
- Bootstrap Icons 1.11: MIT ([official repository package metadata](https://github.com/twbs/icons/blob/main/package.json)). Loaded from jsDelivr in the templates.
- AOS 2.3.1: MIT ([official repository package metadata](https://github.com/michalsnik/aos/blob/next/package.json)). Loaded from unpkg in the templates.

The Animate.css CDN reference was removed during the final QA because the current upstream Animate.css release identifies itself as Hippocratic License 2.1 ([upstream package metadata](https://github.com/animate-css/animate.css/blob/main/package.json)), which is not treated as a permissive commercial dependency here.

## Python dependencies

The declared dependencies in `requirements.txt` retain their upstream licenses. The primary licenses identified for the direct dependencies are: FastAPI MIT ([upstream metadata](https://github.com/fastapi/fastapi/blob/master/pyproject.toml)), Uvicorn BSD-3-Clause, SQLAlchemy MIT, Alembic MIT, Pydantic MIT, AnyIO MIT, Jinja2 BSD-3-Clause, ReportLab BSD-style, Requests Apache-2.0, Psycopg LGPL-3.0-only ([package license reference](https://archlinux.org/packages/extra/x86_64/python-psycopg/)), PyJWT MIT, pwdlib MIT ([upstream metadata](https://github.com/frankie567/pwdlib/blob/main/pyproject.toml)), argon2-cffi MIT, python-dotenv BSD-3-Clause, python-multipart Apache-2.0, HTTPX BSD-3-Clause, and pytest MIT. Verify the exact installed package metadata in the release build.

## Images and copied assets

The 79 product image URLs previously present in `init_db.py` were replaced with the original neutral local `static/img/tool-placeholder.svg`; the remote Unsplash hero photograph was also replaced with a CSS gradient. No product photographs are included in this release candidate. The excluded `static/brands/` directory and `app/routers/Google Gemini_files/` copied assets remain outside the release candidate because their provenance and redistribution rights are unconfirmed.
