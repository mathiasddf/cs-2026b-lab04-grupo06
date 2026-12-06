# E6 — Mini experimento de productividad (RutaSIT Arequipa)

En el diseño cruzado sobre dos tareas puras equivalentes (`T-A` y `T-B`), el trabajo **con IA** promedió **15.0 min** (14 min Paul en `T-A` con 2 iteraciones; 16 min Mathias en `T-B` con 3 iteraciones) frente a **20.5 min sin IA** (19 min Paul en `T-B`; 22 min Mathias en `T-A`), una reducción aparente de 5.5 min (~27 %).
Sin embargo, las compuertas al primer intento fueron similares (`6/7` y `7/7` con IA vs. `6/7` y `5/7` sin IA) y el uso de IA dejó **3 defectos en revisión** (2 en `T-A`, 1 en `T-B`) frente a **2 defectos sin IA**, confirmando que la revisión humana y las compuertas siguen siendo indispensables.
Ambos integrantes declararon comprender el 100 % del código final (`si`), pero solo tras dedicar iteraciones explícitas a corregir y revisar lo generado.
Estos resultados coinciden parcialmente con **DORA 2025**: aunque ~90 % adopta IA y >80 % percibe ganancia de productividad, la IA actúa como un amplificador de las prácticas existentes (buenas con TDD y compuertas, o malas sin ellas), y cerca de ~30 % reporta baja confianza en el código generado sin verificación.
En contraste con **METR 2025** —donde 16 desarrolladores experimentados en 246 tareas esperaban ahorrar 24 % del tiempo, tardaron en realidad 19 % más y aun así percibieron ir 20 % más rápido—, nuestras tareas fueron pequeñas, aisladas y con contexto fresco, lo que redujo el costo de integrar el código en un repositorio complejo.
Aun así, en `T-B` la ventaja con IA fue de apenas 3 min (16 vs. 19 min) debido a las 3 iteraciones de ajuste, lo que refleja cómo el tiempo de corregir y validar puede diluir la ganancia inicial.
Reconocemos explícitamente **3 limitaciones** metodológicas que impiden generalizar estos números:
1. **Muestra pequeña:** solo participaron 2 personas y 2 tareas (4 mediciones totales), sin potencia estadística.
2. **Tareas distintas entre sí:** aunque `T-A` y `T-B` se diseñaron equivalentes, su dificultad real y casos borde no son idénticos.
3. **Efecto de aprendizaje:** haber trabajado previamente sobre el mismo módulo y pruebas en E1–E5 facilitó la segunda ejecución independientemente del modo.
En conclusión, la IA aceleró el borrador inicial, pero la calidad final dependió de mantener TDD, revisión humana y compuertas automatizadas.
