# Sustentación — 12 a 15 minutos

| Minutos | Parte | Qué explicar |
|---|---|---|
| 1 | Tema y pregunta | Relación entre servicios, educación y pobreza monetaria en Cusco. |
| 1 | Datos y pesos | ENAHO 2024–2025, 2 451 hogares regionales. FACTOR07 hogares, FACTOR07 × MIEPERHO personas, FAC500A ocupados. |
| 2 | Pobreza y servicios | 18,54% a 18,78%; brecha y severidad disminuyen. Gini de gasto 0,294 a 0,298. El saneamiento tiene la menor cobertura. |
| 2 | Hipótesis y econometría | Diferencia de pobreza 11,26 pp y 7,91 pp, significativas bajo varianza aproximada. En 2 450 hogares, tres servicios se asocian con −7,22 pp; logit OR 0,582. No es un efecto causal. |
| 2 | Informalidad y brechas | Estimación aproximada 82,43% en Cusco frente a 73,25% en Perú. Entre perceptores, brecha bruta 21,62% y Gini laboral ≈0,578. |
| 1 | Modelo salarial y mapa | Modelo log-lineal ponderado: informalidad asociada a −63,63% de ingreso; educación +11,09% por año. Mujer −11,02%, no significativa al 5%. Mapa exploratorio, no tasa oficial. |
| 2 | Serie temporal | Planilla MTPE 2015–2025, 132 observaciones. Caída en 2020 y recuperación. Tendencia-ciclo, estacionalidad e irregularidad. |
| 2 | Pronósticos | Entrenamiento 2015–24, validación 2025. Holt-Winters gana: RMSE 4 472, MAPE 4,93%. Pronóstico Q1 2026 85 640 y Q4 92 824 trabajadores/puestos. No es pronóstico oficial. |
| 1 | Recomendaciones | Saneamiento, educación, acceso a formalización y seguimiento de indicadores. Mencionar límites, mostrar código y repositorio. |

## Preguntas posibles

- ¿Por qué se pondera? La encuesta tiene probabilidades desiguales de selección. El factor de expansión representa a los hogares o personas de la población.
- ¿Se ha demostrado causalidad? No. Se identifican asociaciones condicionadas a las variables incluidas.
- ¿Por qué usar una regresión lineal y un logit? La lineal permite interpretar puntos porcentuales; el logit acota las probabilidades.
- ¿Por qué logaritmo del ingreso? Distribución asimétrica e interpretación de diferencias porcentuales. El efecto de una dummy es 100 × (exp(β) − 1).
- ¿Por qué no es una estimación oficial de informalidad? La regla operacional usa registro SUNAT y seguro del empleador, y puede diferir de la metodología completa del INEI.
- ¿Cómo se validó el pronóstico? Se retuvieron los 12 meses de 2025 completos, se compararon RMSE/MAPE y luego se ajustó el modelo elegido sobre la serie 2015–2025.
- ¿Qué mide el MAPE? Error absoluto relativo medio en porcentaje.
- ¿Por qué MTPE y no BCRPData? Se consiguió el periodo completo para Cusco en los anuarios y reportes de MTPE. El BCRP aporta contexto nacional, no una previsión directamente comparable de la misma variable regional.
