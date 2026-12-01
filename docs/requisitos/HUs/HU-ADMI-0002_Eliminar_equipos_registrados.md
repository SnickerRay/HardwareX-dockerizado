
# HU-ADMI-0002 — Dar de baja equipos registrados

---

## Identificación

| Campo | Valor |
|:---|:---|
| **ID** | HU-ADMI-0002 |
| **Título** | Eliminar equipos registrados |
| **Módulo** | Gestión de equipos |
| **Prioridad** | Media |
| **Estado** | Por validar |
| **RF asociados** | RF-018 |

---

## Historia

Como administrador, necesito dar de baja equipos registrados, con la finalidad de mantener actualizado el inventario sin perder el historial de mantenimiento y las relaciones del equipo.

---

## Criterios de aceptación

### CA-ADMI-0002.1 — Eliminación correcta

- **Dado que** el equipo existe y se encuentra registrado en Hardwarex.
- **Cuando**  el administrador confirme la baja de un equipo existente.
- **Entonces** el sistema debe cambiar su estado general a dado_de_baja y actualizar el listado.

### CA-ADMI-0002.2 — Equipo no encontrado

- **Dado que** el equipo que se desea dar de baja no existe en el sistema.
- **Cuando** el administrador intente realizar la acción.
- **Entonces** el sistema debe mostrar un mensaje indicando que no se encontró el equipo.

### CA-ADMI-0002.3 — Sistema actualizado

- **Dado que** el equipo ya fue dado de baja.
- **Cuando** el administrador revise el historial relacionado al sistema.
- **Entonces** El sistema debe conservar el historial y los registros relacionados con el equipo
