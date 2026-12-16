# UniSoft IA — Práctica #3

Tutor universitario especializado en Ingeniería de Software, desarrollado con LangChain, Google Gemini, Supabase y una interfaz web propia en SvelteKit.

## 1. Acceso a la aplicación

- **Aplicación web:** https://unisoft-ia-web.onrender.com/
- **Backend:** https://unisoft-ia-backend.onrender.com/
- **Documentación Swagger:** https://unisoft-ia-backend.onrender.com/docs
- **Repositorio:** https://github.com/chiquitojosh4/UniSoft-IA-LangChain
- **Rama:** practica-3

La aplicación está desplegada en la nube y no requiere mantener servidores locales activos.

## 2. Funcionalidades

- Agente inteligente desarrollado mediante `create_agent` de LangChain.
- System prompt especializado en Ingeniería de Software.
- Generación de respuestas mediante Google Gemini.
- Selección de herramientas según la consulta del estudiante.
- Búsqueda web y scraping de páginas autorizadas.
- Consulta de conocimientos especializados.
- Recuperación aumentada por generación (RAG).
- Fragmentación de documentos y generación de embeddings.
- Base de datos vectorial persistente mediante pgvector.
- Citación de documentos y fragmentos recuperados.
- Memoria persistente mediante PostgresSaver.
- Registro e inicio de sesión de estudiantes.
- Aislamiento de documentos y conversaciones por usuario.
- Creación, recuperación, renombrado y eliminación de conversaciones.
- Interfaz web propia con respuestas en formato Markdown.
- Despliegue público mediante Render.

## 3. Tecnologías utilizadas

| Tecnología | Función |
|---|---|
| Python 3.13.16 | Lenguaje del backend |
| LangChain | Construcción del agente inteligente |
| LangGraph | Gestión del estado y memoria |
| Google Gemini 3.5 Flash Lite | Modelo conversacional |
| Gemini Embedding 001 | Generación de embeddings |
| FastAPI | API REST |
| PostgreSQL | Almacenamiento persistente |
| Supabase | Base de datos en la nube |
| pgvector 0.8.2 | Almacenamiento y búsqueda vectorial |
| PostgresSaver | Persistencia de conversaciones |
| DDGS | Búsqueda web |
| BeautifulSoup | Extracción de contenido web |
| SvelteKit | Interfaz web |
| TypeScript | Desarrollo del frontend |
| pnpm | Gestión de dependencias del frontend |
| Render | Despliegue en la nube |
| GitHub | Control de versiones |

## 4. Arquitectura del sistema

El sistema utiliza una arquitectura cliente-servidor:

- El estudiante interactúa con la interfaz desarrollada en SvelteKit.
- El frontend se comunica con el backend mediante peticiones HTTP.
- FastAPI gestiona la autenticación, los documentos y las conversaciones.
- LangChain administra el agente y sus herramientas.
- Gemini procesa las consultas y genera respuestas.
- Supabase almacena usuarios, conocimientos, fragmentos, embeddings y conversaciones.
- PostgresSaver permite recuperar y continuar conversaciones anteriores.

El frontend y el backend se encuentran desplegados como servicios independientes en Render.

## 5. Instalación y ejecución local

### 5.1. Clonar el repositorio

```powershell
git clone -b practica-3 https://github.com/chiquitojosh4/UniSoft-IA-LangChain.git
cd UniSoft-IA-LangChain
```

### 5.2. Preparar el entorno virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

### 5.3. Configurar las variables de entorno

```powershell
Copy-Item .env.example .env
```

Completar el archivo `.env` con las credenciales correspondientes:

```dotenv
PG_HOST=TU_HOST_SUPABASE
PG_PORT=5432
PG_DATABASE=postgres
PG_USER=TU_USUARIO_SUPABASE
PG_PASSWORD=TU_CONTRASENA
PG_SSLMODE=require

GOOGLE_API_KEY=TU_API_KEY
GEMINI_MODELO=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODELO=models/gemini-embedding-001
```

No publicar las credenciales reales en GitHub.

### 5.4. Preparar la base de datos

Se requiere un proyecto