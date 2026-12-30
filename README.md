# Pobreza monetaria, servicios básicos y educación en Cusco

UNSAAC · Facultad de Economía · Análisis de Datos Económicos  
Andersson Huarancca Huanca y Aridni Gabriela Huallpa Cutipa — Unidad III.

## Primero: abrir el informe

- `reportes/Huarancca_Huallpa.pdf` es el informe listo para revisar.
- `reportes/Huarancca_Huallpa_final.html` es la versión HTML autónoma.
- `informe.qmd` es el documento reproducible de Quarto.
- `presentacion/guion.md` contiene el orden de exposición de 12 a 15 minutos.

## Reproducibilidad

1. Colocar los siguientes tres archivos en `datos_raw/` sin descomprimirlos:
   - `Huarancca_Huallpa_PROYECTO.zip` (respaldo de la segunda entrega).
   - `1031-Modulo04.zip` (ENAHO 2025, salud).
   - `1031-Modulo05.zip` (ENAHO 2025, empleo e ingresos).

   Fuentes: [Microdatos INEI](https://proyectos.inei.gob.pe/microdatos/). Los módulos originales, fichas técnicas y diccionarios se encuentran dentro de los ZIP. Se excluyen del repositorio por tamaño y para no publicar microdatos. Las series agregadas MTPE y los límites provinciales ya están incluidos.

2. En la terminal de VS Code, desde la raíz del proyecto:

   ```powershell
   python -m pip install -r requirements.txt
   quarto render informe.qmd
   ```

   Si ya se cuenta con las dependencias, basta el segundo comando. Quarto guarda el HTML en `reportes/informe.html`.

3. Alternativa para ejecutar por separado y regenerar el PDF y HTML portátiles:

   ```powershell
   python scripts/analisis.py
   python scripts/caso_laboral.py
   python scripts/pronostico.py
   python scripts/exportar.py
   ```

Los códigos producen resultados numéricos, gráficos y archivos locales de trabajo. Los ZIP y microdatos limpios están excluidos de Git mediante `.gitignore`. No agregar manualmente esos archivos al commit. Los CSV agregados y mapas sí se versionan.

## Alcance

- ENAHO 2024 y 2025: pobreza monetaria, servicios, educación, factores de expansión, contraste de medias, regresión lineal y logit de pobreza.
- Fase 2 del caso 1: empleo, informalidad aproximada, brechas de ingreso, Lorenz y Gini, comparación por educación y sexo, mapa de provincias, contraste y regresión salarial ponderados.
- Fase 3: 132 meses de empleo formal privado regional del MTPE (2015–2025), descomposición, validación con 2025 retenido y tres modelos para 2026. Se usa MTPE en vez de una serie regional BCRPData no localizada y se contrasta con contexto macroeconómico del BCRP. El detalle de las limitaciones y fuentes figura en el informe.

## Estructura

- `datos_raw/`: series públicas, cartografía y fuentes; colocar aquí los tres ZIP originales (excluidos de Git).
- `datos_clean/`: bases procesadas generadas localmente (excluidas de Git).
- `scripts/`: procesamiento, modelos, pronósticos y contenido del reporte.
- `resultados/`: tablas agregadas generadas.
- `graficos/`: imágenes generadas.
- `reportes/`: informe final HTML y PDF.
- `presentacion/`: guion de exposición.
- `diccionario_variables.xlsx`: variables, unidades y definiciones.

## Contribuciones del equipo

### Andersson Huarancca
- Recopilación, limpieza y procesamiento de las bases de datos.
- Desarrollo de scripts, modelos estadísticos y pronósticos.
- Generación de tablas y gráficos para el análisis.
- Organización y gestión del repositorio en GitHub.

### Gabriela Huallpa
- Revisión de fuentes de información y contexto macroeconómico.
- Análisis e interpretación de los resultados y gráficos.
- Redacción de conclusiones y revisión del informe final.
- Elaboración del guion para la exposición.

### Trabajo conjunto
- Definición de los objetivos de investigación.
- Discusión y validación de los resultados obtenidos.
- Revisión del informe final y preparación de la presentación.
- Coordinación y entrega del proyecto final.
