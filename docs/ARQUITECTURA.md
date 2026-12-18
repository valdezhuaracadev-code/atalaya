# Arquitectura web y backend

Este documento define las arquitecturas objetivo de Angular y FastAPI para el MVP. Las implementaciones deben seguir estos límites aunque sean agregadas por fases.

## Principios transversales

- La API expone contratos HTTP y no contiene lógica específica de presentación.
- El frontend no calcula riesgos ni interpreta fuentes oficiales como alertas propias.
- PostgreSQL/PostGIS es la fuente de verdad; Valkey es caché y soporte transitorio.
- Los cálculos pesados se realizan por precálculo o trabajos, no en el request del tablero.
- Los datos mostrados llevan fuente, vigencia y fecha de obtención.
- Los límites de cliente se aplican en backend y se prueban independientemente del frontend.

## Arquitectura web

### Objetivo Angular

Angular 22, componentes standalone, signals y zoneless, sin depender de `zone.js`. MapLibre permanece encapsulado en un componente propio y se carga de forma diferida.

```mermaid
flowchart LR
  R[Router] --> F[Features lazy]
  F --> C[Componentes standalone]
  C --> S[Signals/estado local]
  C --> AC[API client]
  C --> MAP[MapLibre adapter]
  AC --> HTTP[HTTP interceptors]
  MAP --> ML[MapLibre GL JS]
  HTTP --> API[/FastAPI/]
```

### Organización propuesta

```text
web/
  src/
    app/
      core/
        auth/
        http/
        layout/
      shared/
        data-source/
        risk-level/
        ui/
      features/
        dashboard/
        assets/
        thresholds/
        sources/
        admin/
      map/
        map-view/
        map-adapter/
        map-layers/
    environments/
```

Las carpetas pueden evolucionar, pero:

- `core/` contiene infraestructura de aplicación y una sola vez.
- `shared/` contiene componentes y utilidades reutilizables sin dependencias de features.
- `features/` contiene pantallas y casos de uso.
- `map/` contiene integración MapLibre y configuración de capas, aislada del resto de la UI.

### Responsabilidades

| Capa | Responsabilidad |
| --- | --- |
| Router | Navegación, carga diferida y guards |
| Features | Casos de uso y composición de pantalla |
| Componentes | Presentación, interacción y binding de signals |
| Estado | Estado de feature y datos derivados simples |
| API client | DTO, llamadas, errores y modelos de transporte |
| HTTP interceptors | Sesión, renovación, cabeceras y errores comunes |
| Map adapter | Inicialización, fuentes, estilos y eventos de MapLibre |
| Shared | Controles accesibles y presentación de procedencia |

### Flujo de datos

1. Un feature solicita datos mediante el API client.
2. El resultado se normaliza a DTO/UI models.
3. Los componentes leen signals y muestran estados de carga, vacío, error y sin dato.
4. El feature solicita al adaptador de mapa actualizar capas.
5. Los eventos de mapa se traducen a acciones del feature.

No se debe almacenar datos de otra pestaña o cliente en estado global compartido sin aislamiento explícito.

### Requisitos UI

- Componentes standalone y signals.
- Sin zone.js.
- Carga diferida de mapa y features pesados.
- Soporte móvil primero.
- Estado vacío, error y demo claramente diferenciados.
- Teclado, contraste 4.5:1 y etiquetas accesibles.
- Riesgo nunca depende solo de color.
- Cada cifra muestra fuente y vigencia; el modo demo debe estar marcado.

## Arquitectura backend

### Objetivo FastAPI

FastAPI expone contratos HTTP, valida entradas y aplica autenticación/autorización. La lógica de dominio se separa de transporte y persistencia.

```mermaid
flowchart LR
  C[Cliente web] --> HTTP[Router FastAPI]
  HTTP --> SEC[Auth y autorización]
  SEC --> UC[Casos de uso]
  UC --> DOM[Dominio FEN]
  UC --> REPO[Repositorios]
  REPO --> DB[(PostgreSQL + PostGIS)]
  UC --> CACHE[(Valkey)]
  WORKER[Worker] --> ING[Ingesta]
  ING --> DB
  WORKER --> CACHE
  WORKER --> COG[COG/Teselas]
```

### Organización propuesta

```text
api/
  app/
    main.py
    api/
      routers/
      dependencies.py
      schemas/
    core/
      config.py
      security.py
      logging.py
    domain/
      decisions/
      sources/
      assets/
    infrastructure/
      db/
      repositories/
      cache/
      storage/
    workers/
      ingestion/
      precalculation/
```

Esta estructura puede arrancar como módulos dentro de una aplicación monolítica modular; no es necesario dividir en microservicios para el MVP.

### Responsabilidades

| Capa | Responsabilidad |
| --- | --- |
| Router | Rutas, respuestas HTTP y códigos de estado |
| Schemas | Contratos Pydantic de entrada y salida |
| Dependencies | Sesión, usuario, cliente, permisos y unidad de trabajo |
| Core/security | Tokens, hashing, revocación y políticas |
| Domain | Reglas de riesgo y entidades independientes de framework |
| Repositories | Acceso parametrizado a PostgreSQL/PostGIS |
| Infrastructure/cache | Valkey, caché y locks transitorios |
| Workers | Ingesta y precálculo |

### Flujo de una petición

1. FastAPI valida y mapea la entrada.
2. Dependencias autentican y cargan el contexto del cliente.
3. Autorización verifica el recurso antes de consultar datos.
4. Caso de uso lee repositorios o datos precalculados.
5. Servicio transforma el resultado a un schema de respuesta.
6. Una capa de auditoría registra acciones sensibles.

### Contratos HTTP iniciales

Los endpoints deben mantenerse bajo `/api` tras el proxy:

- `GET /estado`
- `GET /fuentes`
- `GET /clientes/{id}/activos`
- `GET /clientes/{id}/lluvia?dias=10`
- `GET /clientes/{id}/acciones`
- `POST /clientes/{id}/activos`
- `GET /salud`
- `GET /eventos`

Las rutas privadas deben verificar cliente y rol. Los IDs o resultados nunca deben depender únicamente de ocultar una navegación en el frontend.

## Persistencia y caché

PostgreSQL/PostGIS contiene fuentes, lecturas, geometrías, umbrales, evaluaciones y auditoría. Las vistas materializadas pueden servir lecturas precalculadas.

Valkey se limita a caché, límites de tasa, revocación, sesiones cortas, eventos SSE y locks de trabajos. No es fuente de verdad.

## Integración frontend-backend

- OpenAPI es el contrato inicial.
- DTO y errores HTTP tienen representación estable.
- CORS se limita a dominios propios.
- `/api/*` se enruta por Caddy.
- SSE solo se usa para eventos transitorios.
- Las páginas no deben llamar endpoints internos ni conocer Martin/TiTiler salvo adaptadores/mapa autorizados.

## Límites de despliegue

Los contenedores web, API y servicios internos pueden ejecutarse en una aplicación monolítica Docker Compose durante el MVP. Una separación posterior requiere confirmar que aporta un beneficio operativo y no introducir microservicios antes de tiempo.

## Evolución por fase

| Fase | Web | Backend |
| --- | --- | --- |
| 0 | Shell, salud y Fase 0 | API mínima, esquema base y health |
| 1 | Dashboard y mapa inicial | Auth, aislamiento, activos y evaluaciones |
| 2 | Lluvia y umbrales | Precálculo climático y caché |
| 3 | Avisos y salud | Conectores adicionales y observabilidad |
| 4 | Reportes/alertas | Jobs, resiliencia y auditoría operativa |

## Criterios de arquitectura

- Cada feature web tiene propietario y dependencia identificable.
- Cada endpoint tiene schema, autorización y pruebas.
- El frontend no contiene reglas oficiales de riesgo duplicadas.
- Los datos pesados están precalculados o fuera del request.
- El backend puede cambiar de persistencia mediante repositorios sin afectar transporte.
- `docs/MAPA_SISTEMA.md` refleja cambios de servicios y redes.
