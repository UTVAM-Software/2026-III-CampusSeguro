# Despliegue en producción: Vercel + Supabase

| Pieza | Servicio | Por qué |
|---|---|---|
| Aplicación Django | Vercel (Python, una función WSGI) | lo pide la entrega; detecta `manage.py` solo |
| Base de datos | Supabase PostgreSQL, pooler en modo transacción (6543) | el disco de Vercel no persiste; el pooler es el indicado para serverless |
| Fotos (reportes, perfil) | Supabase Storage por protocolo S3, bucket **privado** | enlaces firmados que caducan en 1 h |
| Estáticos (CSS, JS, iconos) | CDN de Vercel | Vercel corre `collectstatic` solo |

Si no hay `DATABASE_URL` ni `S3_BUCKET`, el proyecto sigue igual que siempre:
SQLite y `media/`. Desarrollo no cambia.

## Variables de entorno (solo en Vercel, nunca en el repositorio)

| Variable | Valor |
|---|---|
| `DEBUG` | `False` |
| `SECRET_KEY` | cadena larga al azar |
| `ALLOWED_HOSTS` | `.vercel.app` |
| `CSRF_TRUSTED_ORIGINS` | `https://<proyecto>.vercel.app` |
| `DATABASE_URL` | cadena del *Transaction pooler* de Supabase (puerto 6543) |
| `S3_BUCKET`, `S3_ENDPOINT`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | de Supabase → Storage → S3 |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | SMTP para recuperar contraseña |

## Migrar y cargar datos (una vez, desde una laptop)

En PowerShell, con la cadena del **Session pooler** (puerto 5432) solo en esa
terminal, sin escribirla en ningún archivo:

```powershell
$env:DATABASE_URL = "postgresql://postgres.<ref>:<clave>@<host>.pooler.supabase.com:5432/postgres"
python manage.py migrate
python herramientas/cargar_campus.py
python manage.py createsuperuser
```

`sembrar_datos.py` se niega a correr contra PostgreSQL sin `CLAVE_DEMO`: la
contraseña de desarrollo está publicada en este repositorio.
