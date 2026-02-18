# Multi-Agent Backend

Backend para el sistema multi-agente de ingeniería de software.

Este servicio actúa como **orquestador central** entre:

- Frontend
- Agentes (n8n + LLM)
- Base de datos PostgreSQL

El backend controla:

- Flujo de ejecución
- Estados del proceso
- Versionado de artefactos
- Feedback humano (HITL)
- Auditoría completa (logs)

---

# 🧠 Arquitectura General

Flujo principal:

Frontend → Backend → n8n (Agentes) → Backend → Frontend

Principios:

- Backend = stateful (controla estado y lógica)
- Agentes = stateless (solo generan artefactos)
- n8n = motor de ejecución de prompts

---

# 🧱 Base de Datos

Se usa PostgreSQL con 3 tablas principales:

## runs

Representa una ejecución completa del sistema.

Campos principales:

- id (UUID)
- domain
- status
- created_at

---

## artifacts

Guarda todos los artefactos generados por agentes y feedback.

Campos:

- id
- run_id
- artifact_type
- version
- content (JSONB)
- created_by_agent
- created_at

Permite versionado:

requirements v1  
requirements v2 (feedback)

---

## logs

Auditoría completa del sistema.

Campos:

- id
- run_id
- agent_name
- action
- input_snapshot
- output_snapshot
- timestamp

---

# 🤖 Orquestación de Agentes

El backend implementa una máquina de estados.

Estados posibles:

WAITING_REQUIREMENTS_APPROVAL  
WAITING_INCEPTION_APPROVAL  
WAITING_USER_STORIES_APPROVAL  
WAITING_DESIGN_APPROVAL  
WAITING_QA_APPROVAL  
WAITING_PSEUDOCODE_APPROVAL  
COMPLETED  
CANCELLED  

Flujo:

1. Front crea run
2. Backend llama agente
3. Agente envía artifact al backend
4. Backend guarda artifact y cambia estado
5. Front muestra resultado
6. Usuario aprueba o envía feedback
7. Backend continúa al siguiente agente

---

# 🔁 Arquitectura Callback con n8n

Los workflows de n8n están diseñados para:

Backend → Webhook n8n  
n8n procesa  
n8n → Backend `/runs/{id}/artifacts`

Por eso el backend **no espera respuesta directa** del agente.

---

# 🚀 Endpoints Principales

## Crear Run

POST `/runs`

Body:

```json
{
  "domain": "example",
  "brief": {}
}
```
---

## Recibir Artefacto (callback agentes)

POST `/runs/{run_id}/artifacts`

Este endpoint lo llaman los workflows de n8n cuando un agente termina de generar un artefacto.

El backend:

- Guarda el artefacto
- Crea un log
- Actualiza el estado del run automáticamente

Ejemplo de body:

```json
{
  "artifact_type": "requirements",
  "artifact": {},
  "changes_made": "initial generation",
  "justification": "derived from brief"
}
```

---

## Aprobar Etapa (continuar flujo)

POST `/runs/{run_id}/approve`

El frontend debe llamar este endpoint cuando el usuario presiona:

✅ Aceptar / Continuar

El backend:

1. Verifica el estado actual
2. Determina el siguiente agente
3. Llama al webhook correspondiente (cuando n8n esté activo)
4. Espera callback `/artifacts`
5. Actualiza estado

Respuesta típica:

```json
{
  "run_id": "uuid",
  "new_status": "WAITING_INCEPTION_APPROVAL"
}
```

---

## Feedback Humano (HITL)

POST `/runs/{run_id}/feedback`

Permite que el usuario corrija un artefacto y generar una nueva versión.

El feedback **no reemplaza** el artefacto anterior.

Se crea una nueva versión:

requirements v1  
requirements v2  

Ejemplo:

```json
{
  "artifact_type": "requirements",
  "feedback": {}
}
```

---

## Cancelar Flujo

POST `/runs/{run_id}/cancel`

Cambia el estado del run a:

```
CANCELLED
```

No elimina datos para mantener trazabilidad.

Respuesta:

```json
{
  "message": "Run cancelled successfully",
  "status": "CANCELLED"
}
```

---

## (Opcional) Logs

GET `/runs/{run_id}/logs`

Permite consultar la auditoría completa del proceso.

Recomendado para debugging y visualización en frontend.

---

# 🎨 Flujo Frontend Esperado

Por cada etapa el frontend debe tener:

Botón **Aceptar**

```
POST /runs/{id}/approve
```

Botón **Feedback**

```
POST /runs/{id}/feedback
```

Botón **Cancelar**

```
POST /runs/{id}/cancel
```

---

# ⚙️ Configuración del Proyecto

## 1. Crear entorno virtual

```bash
python -m venv venv
```

Activar:

Windows:

```bash
venv\Scripts\activate
```

Mac/Linux:

```bash
source venv/bin/activate
```

---

## 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

---

## 3. Configurar variables de entorno

Archivo `.env`:

```
DATABASE_URL=postgresql://user:password@localhost:5432/multiagent

REQ_AGENT_URL=http://localhost:5678/webhook/brief-to-requirements
INCEPTION_AGENT_URL=http://localhost:5678/webhook/inception
AGILE_AGENT_URL=http://localhost:5678/webhook/agile
DESIGN_AGENT_URL=http://localhost:5678/webhook/design
QA_AGENT_URL=http://localhost:5678/webhook/qa
PSEUDO_AGENT_URL=http://localhost:5678/webhook/pseudocode
```

---

## 4. Ejecutar Backend

```bash
uvicorn app.main:app --reload
```

Documentación Swagger:

```
http://127.0.0.1:8000/docs
```

---

# 🤖 Configuración de n8n

1. Levantar n8n:

```bash
docker run -it --rm -p 5678:5678 n8nio/n8n
```

2. Crear credenciales Groq

https://console.groq.com

3. Importar workflows de agentes

4. Publicar workflows (Publish)

5. Copiar URLs de webhook en `.env`

---

# ⚠️ Líneas Comentadas Importantes

En el backend existen llamadas a agentes comentadas (`agent_response`).

Esto se hizo porque:

- n8n usa arquitectura callback
- Los workflows envían artifacts al backend directamente
- El backend no necesita esperar respuesta directa

Cuando n8n esté configurado:

- Se pueden descomentar
- O mantener callback según decisión de integración

Archivo relacionado:

```
agent_service.py
```

---

# 🧠 Cómo Funciona el Feedback

El feedback crea una nueva versión del artefacto.

Ejemplo:

requirements v1  
requirements v2  

Esto permite:

- Trazabilidad
- Auditoría
- Comparación de cambios

---

# 🧾 Logs del Sistema

Cada acción genera un log:

- Run creado
- Artefacto recibido
- Feedback aplicado
- Run cancelado
- Aprobación de etapa

Esto permite debugging y auditoría completa.

---

# 🧪 Cómo Probar Sin n8n

1. Crear run
2. Simular artifacts con `/runs/{id}/artifacts`
3. Approve
4. Feedback
5. Cancel

---

# 🎯 Decisiones de Diseño

Se eligió esta arquitectura porque:

- Backend controla estado
- Agentes son independientes
- Permite escalabilidad
- Permite auditoría
- Evita pasamanos manual
- Cumple modelo multi-agente académico

---

# ✅ Estado del Backend

El backend está completamente implementado:

- Orquestación
- Persistencia
- Versionado
- Feedback HITL
- Logs
- Estados
- Integración n8n preparada

---

# 👨‍💻 Notas para Integración Frontend

El frontend solo debe:

1. Crear run
2. Mostrar artifacts
3. Permitir aprobar
4. Permitir feedback
5. Permitir cancelar
6. Consultar estado

La lógica de flujo está en el backend.

---

# 📊 Endpoints de Consulta

Estos endpoints permiten al frontend consultar información del sistema.

---

## Obtener Runs

GET `/runs`

Devuelve todas las ejecuciones registradas.

Ejemplo de respuesta:

```json
{
  "runs": [
    {
      "id": "uuid",
      "domain": "example",
      "status": "WAITING_REQUIREMENTS_APPROVAL",
      "created_at": "timestamp"
    }
  ]
}
```

Uso en frontend:

- Dashboard de ejecuciones
- Selección de run activo
- Historial de proyectos

---

## Obtener Artefactos de un Run

GET `/runs/{run_id}/artifacts`

Devuelve todos los artefactos generados para un run.

Permite mostrar:

- Requirements
- Inception
- User Stories
- Design
- QA
- Pseudocode

Incluye versionado.

---

## Obtener Logs de un Run

GET `/runs/{run_id}/logs`

Devuelve la auditoría completa del proceso.

Incluye:

- Acciones de agentes
- Feedback humano
- Cambios de estado
- Eventos del sistema

Recomendado para debugging y trazabilidad.

---

# ✅ Backend Completo

Con estos endpoints el backend permite:

- Escritura (POST)
- Lectura (GET)
- Orquestación
- Auditoría
- Versionado
- HITL (feedback humano)

El sistema está listo para integración con frontend y agentes.
