"""Settings pour lancer les tests/le serveur en local sans dépendre de Postgres/Docker.

Utile uniquement quand Docker Desktop n'est pas disponible (ex: `--ds=config.settings.test_sqlite`
pour pytest, ou DJANGO_SETTINGS_MODULE=config.settings.test_sqlite pour manage.py). Le projet reste
sur PostgreSQL pour le développement normal (voir dev.py/prod.py) — ce fichier n'est qu'un filet de
secours ponctuel, pas la configuration de référence.
"""

from .base import *  # noqa: F401,F403

DEBUG = True

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db_test_sqlite.sqlite3',
    }
}
