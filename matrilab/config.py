"""Configuración local de la aplicación sin secretos en el código."""

import os
from pathlib import Path
import secrets
import time


def session_secret(instance_path, environ=None):
    environment=os.environ if environ is None else environ
    configured=environment.get('MATRILAB_SECRET')
    if configured:
        if len(configured)<32:
            raise ValueError('MATRILAB_SECRET debe tener al menos 32 caracteres.')
        return configured
    directory=Path(instance_path)
    directory.mkdir(parents=True,exist_ok=True)
    target=directory/'session.key'
    try:
        fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:
        for _ in range(100):
            value=target.read_text(encoding='ascii').strip()
            if len(value)>=32:
                return value
            time.sleep(0.01)
        raise ValueError('La clave de sesión local está vacía o incompleta.')
    try:
        value=secrets.token_urlsafe(48)
        with os.fdopen(fd,'w',encoding='ascii') as file:
            file.write(value); file.flush(); os.fsync(file.fileno())
        return value
    except BaseException:
        target.unlink(missing_ok=True)
        raise
