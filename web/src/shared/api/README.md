# shared/api

| Archivo        | Qué hace                                                                                                                 |
| -------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `esquema.d.ts` | **Generado** con `npm run api` desde el `/openapi.json` del backend. No se edita a mano.                                 |
| `cliente.ts`   | Cliente tipado (openapi-fetch): token en memoria, renovación con la cookie ante un 401, `exigir()` que lanza `ErrorApi`. |
| `sesion.ts`    | Token de acceso solo en memoria.                                                                                         |
| `errores.ts`   | `{codigo, mensaje}` del backend → `ErrorApi` y textos para el usuario.                                                   |
| `sse.ts`       | Avance en vivo con `fetch` (el backend exige `Authorization`, que `EventSource` no envía).                               |
| `consultas.ts` | Configuración de TanStack Query.                                                                                         |

Solo `features/*/api/` usa este cliente. Las pantallas llaman a los _hooks_ de su feature.
