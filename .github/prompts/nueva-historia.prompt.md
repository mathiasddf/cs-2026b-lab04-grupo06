---
description: Genera spec.md, plan.md y tasks.md para una nueva historia de usuario (SDD) respetando AGENTS.md y .importlinter
---
Lee `AGENTS.md`, `.importlinter` y `calidad/dependencias_aprobadas.txt`.
Para la historia de usuario `${input:hu}` ("${input:titulo}") en el dominio **RutaSIT Arequipa**, genera los tres artefactos de SDD dentro de `specs/${input:hu}/`:
1. `specs/${input:hu}/spec.md`: historia en formato Como/Quiero/Para, al menos 4 escenarios en Gherkin (flujo normal, casos borde operativos y validación/saneamiento de entradas) y una sección explícita `## Fuera de alcance`.
2. `specs/${input:hu}/plan.md`: módulo destino respetando **FF-01** (capas en `src.consultas` sin ciclos hacia `servicio`) y **FF-02** (dominio puro sin SDKs externos, `externos` ni `antes`), funciones existentes a reutilizar, firmas públicas tipadas y restricciones de las 8 compuertas (`calidad/verificar.py`).
3. `specs/${input:hu}/tasks.md`: lista ordenada de tareas atómicas (`T1` pruebas en rojo, `T2..Tn` implementación incremental una tarea a la vez, y verificación final con `calidad/verificar.py` y CI).
No escribas código de producción ni pruebas todavía; solo genera la especificación SDD.
