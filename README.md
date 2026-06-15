# SalesIntelligencePlatform (SIP)

> Plataforma comercial inteligente para centros de Formación Profesional: un **chatbot multiagente con RAG** que orienta y cualifica a personas interesadas en estudiar, captura sus datos como *leads*, y un **CRM web** desde el que el equipo comercial gestiona esos leads, conversaciones, correos, documentos y estadísticas.

SIP combina un **backend FastAPI** con una arquitectura **multiagente sobre LLM + RAG** y un **frontend Angular** en forma de panel comercial. El asistente conversacional (*SIP Bot*) habla con visitantes anónimos sobre la oferta formativa, detecta su intención, resuelve dudas con información real recuperada de una base de conocimiento vectorial, y cuando el interés madura ofrece recoger sus datos de contacto. Cada conversación útil se transforma en un lead estructurado que entra automáticamente en el CRM para su seguimiento.

---

## Tabla de contenidos

- [Características principales](#características-principales)
- [Arquitectura](#arquitectura)
- [Stack tecnológico](#stack-tecnológico)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Requisitos previos](#requisitos-previos)
- [Instalación](#instalación)
- [Configuración (variables de entorno)](#configuración-variables-de-entorno)
- [Base de datos](#base-de-datos)
- [Base de conocimiento (RAG / ChromaDB)](#base-de-conocimiento-rag--chromadb)
- [Puesta en marcha](#puesta-en-marcha)
- [El pipeline multiagente](#el-pipeline-multiagente)
- [API REST](#api-rest)
- [Capa de seguridad](#capa-de-seguridad)
- [Frontend (panel Angular)](#frontend-panel-angular)
- [Solución de problemas](#solución-de-problemas)

---

## Características principales

### Asistente conversacional (SIP Bot)
- **Chatbot comercial educativo** especializado en tres ciclos de FP: **DAM** (Desarrollo de Aplicaciones Multiplataforma), **Administración y Finanzas** y **Asistente Bucodental**.
- **Clasificación de intención** del mensaje (smalltalk, follow-up, pregunta, exploración, comercial, negativo…) para decidir cómo responder.
- **RAG (Retrieval-Augmented Generation)**: recupera fragmentos reales de una base de conocimiento vectorial para fundamentar las respuestas y evitar que el modelo invente datos.
- **Lead scoring y cualificación** progresiva: puntúa el interés del usuario, su nivel de *engagement* y su urgencia comercial.
- **Captura de datos guiada**: cuando el interés es alto, solicita de forma conversacional nombre, apellidos, email, teléfono y localidad, respetando aplazamientos y negativas del usuario.
- **Memoria de conversación**: recuerda curso activo, subtemas tratados, intereses inferidos y CTAs ya enviadas para no repetirse.
- **Cierre e importación automática**: al terminar, la conversación se persiste y el lead se importa al CRM.

### CRM / Panel comercial
- **Dashboard** con métricas globales de la actividad comercial.
- **Gestión de leads/ventas**: ficha del cliente con conversación, datos y seguimiento.
- **Correos** asociados a cada lead (bandejas, etiquetas, adjuntos, archivado).
- **Documentos** (carpetas, adjuntos, compartición).
- **Estadísticas** y **alertas**.
- **Gestión de usuarios** con roles, autenticación y perfiles.

---

## Arquitectura

```
                          ┌──────────────────────────────────────┐
   Visitante web  ───────▶│  Angular /chat  (público, SIP Bot)   │
                          └───────────────┬──────────────────────┘
                                          │ POST /api/chat
   Equipo comercial ──┐                   ▼
                      │        ┌────────────────────────────────────────────┐
   Angular CRM  ──────┼───────▶│              FastAPI (backend)             │
   (login + panel)    │        │                                            │
                      │        │  Capa de Seguridad (CORS, rate-limit,      │
                      │        │  headers, origin guard, saneado de chat)   │
                      │        │                                            │
                      │        │  ┌──────────── Orquestador multiagente ──┐ │
                      │        │  │ Intent → Qualification → Commercial → │ │
                      │        │  │ Data → Informative(RAG) → Response    │ │
                      │        │  └────────────────┬─────────────────────┘ │
                      │        └───────────────────┼──────────────────────┘
                      │                            │
              ┌───────┴────────┐        ┌──────────┼───────────┬─────────────┐
              ▼                ▼        ▼          ▼           ▼             ▼
        ┌──────────┐    ┌──────────┐  ┌─────┐ ┌─────────┐ ┌─────────┐  ┌─────────┐
        │PostgreSQL│    │  Groq    │  │Chroma│ │knowledge│ │db_simul.│  │ static  │
        │  (CRM)   │    │  LLM API │  │  DB  │ │ _base   │ │  .json  │  │ avatars │
        └──────────┘    └──────────┘  └─────┘ └─────────┘ └─────────┘  └─────────┘
```

El flujo conversacional se ejecuta a través de un **orquestador** propio (`orchestrator.py`) que encadena los agentes de forma secuencial y aplica la lógica comercial (CTAs, captura de datos, cierres). El proyecto incluye además una implementación equivalente del mismo pipeline con **LangGraph** (`services/langgraph/`) como base para flujos basados en grafo de estados.

---

## Stack tecnológico

| Capa | Tecnología |
|------|------------|
| Backend / API | **FastAPI**, Uvicorn, Pydantic |
| Orquestación de agentes | Orquestador propio + **LangGraph** / LangChain |
| LLM | **Groq** (`llama-3.3-70b-versatile`) vía cliente compatible con OpenAI |
| RAG / Vector store | **ChromaDB** (PersistentClient, colección `dam_knowledge`) |
| Base de datos | **PostgreSQL** (psycopg 3, extensión `pgcrypto`) |
| Frontend | **Angular 21** (componentes standalone, RxJS, router con guards) |
| Seguridad | Middlewares Starlette: headers, rate-limit, origin guard, límite de tamaño; cookies de sesión |
| Orquestación local | `run_all.py` (levanta backend + frontend) |

> El proyecto está estructurado para FastAPI + Angular. Flask aparece en las dependencias por compatibilidad histórica, pero **está desactivado** (ver `main.py` / `run_all.py`).

---

## Estructura del proyecto

```
project2/
├── run_all.py                     # Lanzador: arranca FastAPI + Angular y abre el navegador
├── requirements.txt               # Dependencias Python
├── package.json                   # Dependencia auxiliar (zone.js)
├── sql/
│   └── schema.sql                 # Esquema canónico PostgreSQL (CRM)
├── scripts/
│   └── generate_dam_chunks.py     # Generación de chunks para la base de conocimiento
├── knowledge_base/                # Corpus RAG en .txt (3 ciclos × ~1000 chunks)
│   ├── 08_fp_dam/
│   ├── 09_fp_administracion_finanzas/
│   └── 10_fp_asistente_bucodental/
├── chroma_db/                     # Índice vectorial persistente de ChromaDB
└── src/
    ├── config.py                  # Config global (DB, secretos) vía .env
    ├── backend/
    │   ├── main.py                # App FastAPI: routers, CORS, static, health
    │   ├── auth.py                # Hash/verificación de contraseñas
    │   ├── CapaSeguridad/         # Middlewares de seguridad, cookies, saneado de chat
    │   ├── api/                   # Routers FastAPI (chat, auth, leads, dashboard, email, doc, stats…)
    │   ├── database/              # Conexión psycopg + compatibilidad de esquema
    │   ├── models/                # Esquemas Pydantic
    │   ├── repositories/          # Acceso a datos (users, leads, conversations, email, doc…)
    │   ├── services/
    │   │   ├── agents/            # Agentes: intent, qualification, commercial, data, informative + orquestador
    │   │   ├── ai/                # Clasificador de intención, generador de respuesta, carga del vector DB
    │   │   ├── langgraph/         # Pipeline equivalente como grafo de estados
    │   │   └── llm/               # Cliente Groq
    │   └── static/avatars/        # Archivos estáticos
    └── frontend-angular/          # Aplicación Angular (CRM + chat público)
        └── src/app/
            ├── pages/             # dashboard, login, ventas, correos, estadisticas, documentacion, alertas, profile, public(chat)
            ├── layout/            # main-layout, sidebar, topbar
            ├── core/              # services, guards, models
            └── shared/            # componentes reutilizables (badge, stat-card, lead-card…)
```

---

## Requisitos previos

- **Python 3.11+** (probado con 3.13)
- **Node.js 20+** y **npm 10+**
- **PostgreSQL 14+** en ejecución
- Una **API key de Groq** ([console.groq.com](https://console.groq.com)) para las respuestas generativas del chatbot

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd Sales Intelligence Platform
```

### 2. Backend (Python)

Crea y activa un entorno virtual y instala las dependencias. El lanzador `run_all.py` detecta automáticamente `.venv/Scripts/python.exe`.

```powershell
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Frontend (Angular)

```bash
cd src/frontend-angular
npm install
cd ../..
```

---

## Configuración (variables de entorno)

Crea un archivo **`.env`** en la raíz del proyecto (`project2/.env`). Está ignorado por git, así que no se sube ninguna credencial.

```dotenv
# --- LLM ---
GROQ_API_KEY=tu_api_key_de_groq

# --- PostgreSQL ---
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=tu_password
POSTGRES_DATABASE=sip

# --- App ---
SECRET_KEY=cambia-esta-clave
DEBUG=false

# --- Seguridad ---
# Pon a true en producción para enviar la cookie de sesión solo por HTTPS
DQ_COOKIE_SECURE=false
```

| Variable | Descripción | Por defecto |
|----------|-------------|-------------|
| `GROQ_API_KEY` | Clave de la API de Groq. Sin ella, el chatbot funciona con respuestas controladas/fallback. | — |
| `POSTGRES_HOST` / `PORT` / `USER` / `PASSWORD` / `DATABASE` | Conexión a PostgreSQL. | `127.0.0.1` / `5432` / `postgres` / `` / `postgres` |
| `SECRET_KEY` | Clave secreta de la aplicación. | `dev-secret-key` |
| `DEBUG` | Modo depuración. | `false` |
| `DQ_COOKIE_SECURE` | Marca la cookie de sesión como `Secure` (solo HTTPS). | `false` |

---

## Base de datos

El esquema canónico está en **`sql/schema.sql`**. Crea la base de datos y aplica el esquema:

```bash
createdb sip
psql -d sip -f sql/schema.sql
```

Modelo de datos principal (PostgreSQL con `pgcrypto` para UUIDs):

| Tabla | Contenido |
|-------|-----------|
| `users` | Usuarios del CRM (comerciales/managers) con rol, avatar y contraseña *hasheada*. |
| `leads` | Personas interesadas captadas por el chatbot (datos de contacto, estado, consentimiento RGPD, asignación). |
| `conversations` / `sessions` / `messages` | Conversaciones del chatbot, sesiones y mensajes individuales. |
| `conversation_summaries` | Resumen, nivel de interés, score, intención y urgencia por conversación. |
| `lead_interactions` / `lead_interests` | Histórico de eventos e intereses detectados por lead. |
| `email` / `email_attachment` / `email_tag` | Módulo de correos del CRM. |
| `document` | Documentos y carpetas asociados a leads. |
| `follow_up` | Tareas de seguimiento comercial. |

Incluye *enums* (`lead_status`, `conversation_status`, `interest_level`, `sender_role_enum`), índices y un *trigger* que mantiene `updated_at`. Al arrancar, el backend ejecuta `ensure_schema_compatibility()` para garantizar la compatibilidad del esquema.

---

## Base de conocimiento (RAG / ChromaDB)

El chatbot fundamenta sus respuestas en un corpus de texto (`knowledge_base/`) organizado por ciclo formativo (~1000 fragmentos por ciclo). Estos textos se trocean (*chunking* por frases, ~700 caracteres) y se indexan en **ChromaDB** bajo la colección `dam_knowledge`, con metadatos de `course` y `source`.

Para (re)generar el índice vectorial a partir de `knowledge_base/`:

```bash
# desde la raíz, con el entorno activado y PYTHONPATH=src
python -m backend.services.ai.load_mock_vector_db
```

> El repositorio ya incluye un índice `chroma_db/` preconstruido, por lo que este paso solo es necesario si modificas la base de conocimiento.

En tiempo de consulta, el **agente informativo** construye una *query* enriquecida con la intención y los temas detectados, recupera los fragmentos más relevantes (filtrando por curso cuando procede), los limpia y deduplica, y los reordena por relevancia antes de pasarlos al generador de respuesta.

---

## Puesta en marcha

La forma recomendada es el **lanzador unificado**, que valida la estructura, arranca backend y frontend, espera a que respondan y abre el navegador:

```bash
python run_all.py
```

Esto levanta:

| Servicio | URL |
|----------|-----|
| API FastAPI | http://127.0.0.1:8000 |
| Documentación OpenAPI (Swagger) | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/health |
| Frontend Angular | http://127.0.0.1:4200 |
| Panel comercial | http://127.0.0.1:4200/dashboard |
| Chat público | http://127.0.0.1:4200/chat |

Pulsa `Ctrl + C` para detener ambos procesos de forma ordenada.

### Arranque manual (alternativa)

```bash
# Backend (desde src/ para que resuelva backend.main:app)
cd src
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend (en otra terminal)
cd src/frontend-angular
npm start
```

---

## El pipeline multiagente

Cada mensaje del chatbot recorre una secuencia de agentes coordinados por el orquestador (`services/agents/orchestrator.py`):

1. **Intent Classifier** (`ai/intent_classifier.py`) — Clasifica el mensaje: smalltalk, follow-up, pregunta, exploración, comercial o negativo, y detecta temas/cursos.
2. **Qualification** — Actualiza el *lead scoring* (score, nivel, engagement, urgencia, etapa comercial).
3. **Commercial** — Decide ganchos comerciales (CTAs) según la madurez del interés.
4. **Data** — Gestiona la captura conversacional de datos del lead (nombre, apellidos, email, teléfono, localidad) respetando aplazamientos y cambios de tema.
5. **Informative (RAG)** — Recupera el contexto relevante de ChromaDB.
6. **Response Generator** (`ai/response_generator.py`) — Construye la respuesta final: primero intenta respuestas controladas/cascada deterministas; si no, llama al LLM (Groq) con un *system prompt* comercial, el historial, el perfil del lead y el contexto RAG; aplica validaciones (longitud, idioma, no inventar cifras) y *fallback* si la respuesta no es válida.

El orquestador, además, decide cuándo cerrar la conversación, persiste la sesión en `db_simulada.json` e **importa el lead al CRM** mediante `session_import_service`.

> La carpeta `services/langgraph/` reproduce este mismo flujo como un grafo de estados de LangGraph (`graph_builder.py`), útil como base para evolucionar hacia ramificaciones condicionales.

---

## API REST

La API se autodocumenta en **`/docs`** (Swagger UI) y **`/redoc`**. Todos los routers se montan también bajo el prefijo `/api` para compatibilidad con el frontend.

Principales grupos de endpoints:

| Grupo | Prefijo | Función |
|-------|---------|---------|
| **Chat** | `/chat`, `/api/chat` | Entrada conversacional del SIP Bot. |
| **Auth** | `/auth/*` | Login, logout, gestión de usuarios y contraseñas. |
| **Leads** | `/api/leads/*` | Gestión de leads/ventas del CRM. |
| **Dashboard** | `/api/dashboard/*` | Métricas y datos agregados. |
| **Emails** | `/api/email/*` | Bandejas, etiquetas y adjuntos. |
| **Documents** | `/api/doc/*` | Documentos y carpetas. |
| **Seguimiento** | `/api/seguimiento/*` | Tareas de follow-up. |
| **Stats** | `/api/stats/*` | Estadísticas. |
| **Avatar** | `/api/avatar/*` | Subida/servido de avatares. |
| **Health** | `/`, `/health` | Estado del servicio. |

### Ejemplo: enviar un mensaje al chatbot

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hola, quiero información sobre DAM", "session_id": null}'
```

```json
{
  "success": true,
  "response": "¡Hola! ... ¿Cuál te gustaría conocer?",
  "status": "success",
  "session_id": "f1e2..."
}
```

El `session_id` se devuelve y también se fija como cookie de sesión segura; reutilízalo en mensajes posteriores para mantener el contexto de la conversación.

---

## Capa de seguridad

`backend/CapaSeguridad/` añade una capa transversal a FastAPI (`add_security_layer`):

- **Cabeceras de seguridad**: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control`.
- **Límite de tamaño de petición** (64 KB) y **límite de longitud de chat** (1500 caracteres).
- **Origin guard**: bloquea métodos de escritura desde orígenes no permitidos.
- **Rate limiting** por IP y ruta (180 req/min general, 45 req/min para `/chat`).
- **Saneado del payload de chat** y validación de la sesión.
- **Cookies de sesión** (`dq_connect_session_id`), con flag `Secure` configurable.
- **CORS** restringido a los orígenes locales del frontend (Angular en `4200`).

---

## Frontend (panel Angular)

Aplicación **Angular 21** con componentes standalone. Rutas principales (`app.routes.ts`):

| Ruta | Acceso | Descripción |
|------|--------|-------------|
| `/chat` | Público | Interfaz del chatbot SIP Bot para visitantes. |
| `/login` | Público | Acceso del equipo comercial. |
| `/dashboard` | Protegido | Panel principal con métricas. |
| `/ventas`, `/ventas/:id` | Protegido | Listado y ficha de leads (conversación, datos, seguimiento). |
| `/mail` | Protegido | Correos. |
| `/stats` | Protegido | Estadísticas. |
| `/doc` | Protegido | Documentos. |
| `/alerts` | Protegido | Alertas. |
| `/profile` | Protegido | Configuración del usuario. |

Las rutas del panel están protegidas por `authGuard`. Los servicios de `core/services/` consumen la API de FastAPI.

Comandos útiles (desde `src/frontend-angular/`):

```bash
npm start     # ng serve (desarrollo)
npm run build # build de producción
npm test      # tests con Vitest
```

---

## Solución de problemas

- **El chatbot responde de forma genérica / sin datos concretos** → falta `GROQ_API_KEY` en `.env` o el índice `chroma_db/` no está generado. Verifica la clave y, si hace falta, regenera el vector DB.
- **Errores de conexión a la base de datos** → revisa que PostgreSQL esté en marcha y que las variables `POSTGRES_*` del `.env` sean correctas; comprueba que aplicaste `sql/schema.sql`.
- **`No se encontró npm` al arrancar** → instala Node.js y asegúrate de que `npm` está en el `PATH` (en Windows el lanzador busca también `C:\Program Files\nodejs`).
- **El puerto 8000 o 4200 está ocupado** → ya hay una instancia levantada; ciérrala antes de relanzar `run_all.py`.
- **CORS / petición bloqueada** → el frontend debe servirse desde uno de los orígenes permitidos (`127.0.0.1:4200` / `localhost:4200`).

---

<p align="center">SalesIntelligencePlatform — chatbot multiagente + CRM para Formación Profesional.</p>
```
