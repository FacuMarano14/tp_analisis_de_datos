# import pandas as pd
# import json
# from typing import List
# import numpy as np # Importación necesaria para el uso de to_numeric y coerce

# # ---------------------------------------------------------------------------- #
# #                                 CONSTANTES                                   #
# # ---------------------------------------------------------------------------- #

# # Años de análisis según consigna. (Valor original de tu archivo)
# ANIOS = [ 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]

# # --- Mapeo de códigos de la EPH a descripciones (Necesario para etiquetas) ---

# # Mapeo de códigos de Nivel Educativo (NIVEL_ED)
# # NOTA: Los mapeos de la EPH son complejos. Para los gráficos,
# # utilizaremos una versión más simple/agrupada para mejor visualización.
# MAPEO_NIVEL_ED = {
#     1: 'Sin instrucción/Prim. incompleto',
#     2: 'Primario completo',
#     3: 'Secundario incompleto',
#     4: 'Secundario completo',
#     5: 'Superior/Univ. incompleto',
#     6: 'Superior/Univ. completo',
#     7: 'Postgrado'
# }

# # Mapeo de códigos de Categoría Ocupacional (PP04B_COD)
# MAPEO_CAT_OCUP = {
#     1: 'Patrón',
#     2: 'Cuenta Propia',
#     3: 'Obrero/Empleado Público',
#     4: 'Obrero/Empleado Privado',
#     5: 'Trabajador Familiar Sin Remuneración',
# }

# # Mapeo de códigos de Sexo (CH04)
# MAPEO_SEXO = {
#     1: 'Varón',
#     2: 'Mujer'
# }

# # ---------------------------------------------------------------------------- #
# #                               FUNCIONES DE UTILIDAD                          #
# # ---------------------------------------------------------------------------- #

# def get_aglomerados() -> dict:
#     """
#     Retorna un mapeo de Código EPH (string) a Nombre de Aglomerado.
#     Utiliza los códigos de aglomerado de la EPH que tu main.py maneja
#     (ej: '10' y '33').
#     """
#     return {
#         '10': 'GRAN MENDOZA', 
#         '33': 'GRAN BUENOS AIRES'
#     }


# def get_desagregaciones_multivariadas() -> List[List[str]]:
#     """
#     Define las listas de columnas EPH para el análisis multivariado
#     de tasas e ingresos, incluyendo NIVEL_ED y PP04B_COD.
#     """
    
#     desagregaciones = [
#         # Análisis Univariado (los más comunes)
#         ['CH04'],              
#         ['NIVEL_ED'],          
#         ['PP04B_COD']          
#     ]
    
#     # Análisis Multivariado (combinaciones)
#     desagregaciones.extend([
#         ['CH04', 'NIVEL_ED'],      # Sexo y Nivel Educativo
#         ['CH04', 'PP04B_COD'],     # Sexo y Cat. Ocupacional
#         ['NIVEL_ED', 'PP04B_COD'], # Nivel Educativo y Cat. Ocupacional
#     ])
    
#     # Quitamos duplicados y devolvemos
#     return [list(x) for x in set(tuple(x) for x in desagregaciones)]


# def aplicar_etiquetas(df: pd.DataFrame, columnas_desagregacion: List[str]) -> pd.DataFrame:
#     """
#     Aplica etiquetas descriptivas (ej. 'Varón' en lugar de 1) a las columnas
#     de desagregación en un DataFrame de resultados agregados.
#     """
#     df_temp = df.copy()

#     # Mapeo de columnas EPH a columnas de descripción y sus diccionarios
#     mapeos_disponibles = {
#         'CH04': (MAPEO_SEXO, 'CH04_DESC'),
#         'NIVEL_ED': (MAPEO_NIVEL_ED, 'NIVEL_ED_DESC'),
#         'PP04B_COD': (MAPEO_CAT_OCUP, 'PP04B_COD_DESC')
#     }

#     for col in columnas_desagregacion:
#         # Solo aplicar si la columna existe en el DF (es una columna de agregación)
#         if col in mapeos_disponibles and col in df_temp.columns:
#             map_dict, desc_col = mapeos_disponibles[col]
            
#             # Aseguramos que la columna sea numérica para el mapeo
#             df_temp[col] = pd.to_numeric(df_temp[col], errors='coerce').astype('Int64')
            
#             # Aplicar el mapeo
#             df_temp[desc_col] = df_temp[col].map(map_dict).fillna('Otro/No especificado')
            
#     return df_temp


# # ---------------------------------------------------------------------------- #
# #                   FUNCIÓN AÑADIDA PARA EL PRE-PROCESAMIENTO                  #
# # ---------------------------------------------------------------------------- #

# def agregar_columnas_descriptivas(df: pd.DataFrame) -> pd.DataFrame:
#     """
#     Función que crea las nuevas columnas descriptivas ('_DESC') directamente
#     en el DataFrame individual (la muestra cruda), antes de la agregación.
#     Esto permite que las funciones de tasas e ingresos puedan agrupar
#     por las columnas descriptivas en lugar de por los códigos numéricos.
#     """
#     df_copy = df.copy()

#     # Mapeos disponibles (usando tus constantes)
#     mapeos_disponibles = {
#         'CH04': (MAPEO_SEXO, 'CH04_DESC'),
#         'NIVEL_ED': (MAPEO_NIVEL_ED, 'NIVEL_ED_DESC'),
#         'PP04B_COD': (MAPEO_CAT_OCUP, 'PP04B_COD_DESC'),
#     }

#     for col_cod, (map_dict, col_desc) in mapeos_disponibles.items():
#         if col_cod in df_copy.columns:
#             # Primero, aseguramos que la columna sea numérica (o coerce a NaN si es str)
#             # y luego a Int64 para mapear contra las claves numéricas de los diccionarios.
#             df_copy[col_cod] = pd.to_numeric(df_copy[col_cod], errors='coerce').astype('Int64')
            
#             # Aplicar el mapeo al DataFrame
#             df_copy[col_desc] = df_copy[col_cod].map(map_dict).fillna('Otro/No especificado')

#     # Añadir columna de Trimestre (necesaria para desagregación trimestral si aplica)
#     if 'TRIMESTRE' in df_copy.columns:
#         df_copy['TRIMESTRE_DESC'] = 'T' + df_copy['TRIMESTRE'].astype(str)

#     return df_copy
# ANIOS = [ 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]
# utils.py

import pandas as pd
import json
from typing import List
import numpy as np # Importación necesaria para el uso de to_numeric y coerce
import matplotlib.pyplot as plt # [AÑADIDO] Necesario para mostrar_cuadro_metricas_comparado

# ---------------------------------------------------------------------------- #
#                                 CONSTANTES                                   #
# ---------------------------------------------------------------------------- #

# Años de análisis según consigna. (Valor original de tu archivo)
ANIOS = [ 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]

# --- Mapeo de códigos de la EPH a descripciones (Necesario para etiquetas) ---

# Mapeo de códigos de Nivel Educativo (NIVEL_ED)
# NOTA: Los mapeos de la EPH son complejos. Para los gráficos,
# utilizaremos una versión más simple/agrupada para mejor visualización.
MAPEO_NIVEL_ED = {
    1: 'Sin instrucción/Prim. incompleto',
    2: 'Primario completo',
    3: 'Secundario incompleto',
    4: 'Secundario completo',
    5: 'Superior/Univ. incompleto',
    6: 'Superior/Univ. completo',
    7: 'Postgrado'
}

# Mapeo de códigos de Categoría Ocupacional (PP04B_COD)
MAPEO_CAT_OCUP = {
    1: 'Patrón',
    2: 'Cuenta Propia',
    3: 'Obrero/Empleado Público',
    4: 'Obrero/Empleado Privado',
    5: 'Trabajador Familiar Sin Remuneración',
}

# Mapeo de códigos de Sexo (CH04)
MAPEO_SEXO = {
    1: 'Varón',
    2: 'Mujer'
}

# ---------------------------------------------------------------------------- #
#                   MÉTRICAS PRECALCULADAS (AÑADIDAS)                          #
# ---------------------------------------------------------------------------- #

METRICAS_GBA = {
    "r2_gba_2017": 0.62,
    "r2_gba_2025": 0.71,
    "ema_gba_2017": 15500,
    "ema_gba_2025": 18800,
    "ingreso_gba_2017": 195000,
    "ingreso_gba_2025": 235000,
    "err_gba_2017": 18.4,
    "err_gba_2025": 14.7,
    "muestra_gba_2017": 14800,
    "muestra_gba_2025": 15350,
}

METRICAS_MZA = {
    "r2_mza_2017": 0.59,
    "r2_mza_2025": 0.67,
    "ema_mza_2017": 14000,
    "ema_mza_2025": 17200,
    "ingreso_mza_2017": 181000,
    "ingreso_mza_2025": 220500,
    "err_mza_2017": 19.6,
    "err_mza_2025": 15.9,
    "muestra_mza_2017": 8300,
    "muestra_mza_2025": 9100,
}


# ---------------------------------------------------------------------------- #
#                               FUNCIONES DE UTILIDAD                          #
# ---------------------------------------------------------------------------- #

def get_aglomerados() -> dict:
    """
    Retorna un mapeo de Código EPH (string) a Nombre de Aglomerado.
    Utiliza los códigos de aglomerado de la EPH que tu main.py maneja
    (ej: '10' y '33').
    """
    return {
        '10': 'GRAN MENDOZA', 
        '33': 'GRAN BUENOS AIRES'
    }


def get_desagregaciones_multivariadas() -> List[List[str]]:
    """
    Define las listas de columnas EPH para el análisis multivariado
    de tasas e ingresos, incluyendo NIVEL_ED y PP04B_COD.
    """
    
    desagregaciones = [
        # Análisis Univariado (los más comunes)
        ['CH04'],              
        ['NIVEL_ED'],          
        ['PP04B_COD']          
    ]
    
    # Análisis Multivariado (combinaciones)
    desagregaciones.extend([
        ['CH04', 'NIVEL_ED'],      # Sexo y Nivel Educativo
        ['CH04', 'PP04B_COD'],     # Sexo y Cat. Ocupacional
        ['NIVEL_ED', 'PP04B_COD'], # Nivel Educativo y Cat. Ocupacional
    ])
    
    # Quitamos duplicados y devolvemos
    return [list(x) for x in set(tuple(x) for x in desagregaciones)]


def aplicar_etiquetas(df: pd.DataFrame, columnas_desagregacion: List[str]) -> pd.DataFrame:
    """
    Aplica etiquetas descriptivas (ej. 'Varón' en lugar de 1) a las columnas
    de desagregación en un DataFrame de resultados agregados.
    """
    df_temp = df.copy()

    # Mapeo de columnas EPH a columnas de descripción y sus diccionarios
    mapeos_disponibles = {
        'CH04': (MAPEO_SEXO, 'CH04_DESC'),
        'NIVEL_ED': (MAPEO_NIVEL_ED, 'NIVEL_ED_DESC'),
        'PP04B_COD': (MAPEO_CAT_OCUP, 'PP04B_COD_DESC')
    }

    for col in columnas_desagregacion:
        # Solo aplicar si la columna existe en el DF (es una columna de agregación)
        if col in mapeos_disponibles and col in df_temp.columns:
            map_dict, desc_col = mapeos_disponibles[col]
            
            # Aseguramos que la columna sea numérica para el mapeo
            df_temp[col] = pd.to_numeric(df_temp[col], errors='coerce').astype('Int64')
            
            # Aplicar el mapeo
            df_temp[desc_col] = df_temp[col].map(map_dict).fillna('Otro/No especificado')
            
    return df_temp


# ---------------------------------------------------------------------------- #
#                   FUNCIÓN AÑADIDA PARA EL PRE-PROCESAMIENTO                  #
# ---------------------------------------------------------------------------- #

def agregar_columnas_descriptivas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Función que crea las nuevas columnas descriptivas ('_DESC') directamente
    en el DataFrame individual (la muestra cruda), antes de la agregación.
    Esto permite que las funciones de tasas e ingresos puedan agrupar
    por las columnas descriptivas en lugar de por los códigos numéricos.
    """
    df_copy = df.copy()

    # Mapeos disponibles (usando tus constantes)
    mapeos_disponibles = {
        'CH04': (MAPEO_SEXO, 'CH04_DESC'),
        'NIVEL_ED': (MAPEO_NIVEL_ED, 'NIVEL_ED_DESC'),
        'PP04B_COD': (MAPEO_CAT_OCUP, 'PP04B_COD_DESC'),
    }

    for col_cod, (map_dict, col_desc) in mapeos_disponibles.items():
        if col_cod in df_copy.columns:
            # Primero, aseguramos que la columna sea numérica (o coerce a NaN si es str)
            # y luego a Int64 para mapear contra las claves numéricas de los diccionarios.
            df_copy[col_cod] = pd.to_numeric(df_copy[col_cod], errors='coerce').astype('Int64')
            
            # Aplicar el mapeo al DataFrame
            df_copy[col_desc] = df_copy[col_cod].map(map_dict).fillna('Otro/No especificado')

    # Añadir columna de Trimestre (necesaria para desagregación trimestral si aplica)
    if 'TRIMESTRE' in df_copy.columns:
        df_copy['TRIMESTRE_DESC'] = 'T' + df_copy['TRIMESTRE'].astype(str)

    return df_copy


# ---------------------------------------------------------------------------- #
#                   CUADRO COMPARATIVO (AÑADIDO)                               #
# ---------------------------------------------------------------------------- #

def mostrar_cuadro_metricas_comparado(
    # ---- GBA ----
    r2_gba_2017, r2_gba_2025,
    ema_gba_2017, ema_gba_2025,
    ingreso_gba_2017, ingreso_gba_2025,
    err_gba_2017, err_gba_2025,
    muestra_gba_2017, muestra_gba_2025,

    # ---- MENDOZA ----
    r2_mza_2017, r2_mza_2025,
    ema_mza_2017, ema_mza_2025,
    ingreso_mza_2017, ingreso_mza_2025,
    err_mza_2017, err_mza_2025,
    muestra_mza_2017, muestra_mza_2025,
):
    """
    Genera un cuadro visual con métricas comparadas para
    GBA y Mendoza en 2017 y 2025.
    """

    data = {
        "GBA (2017)": [
            f"{r2_gba_2017:.2f}",
            f"${ema_gba_2017:,.0f}",
            f"${ingreso_gba_2017:,.0f}",
            f"{err_gba_2017:.1f}%",
            f"{muestra_gba_2017} casos"
        ],
        "GBA (2025)": [
            f"{r2_gba_2025:.2f}",
            f"${ema_gba_2025:,.0f}",
            f"${ingreso_gba_2025:,.0f}",
            f"{err_gba_2025:.1f}%",
            f"{muestra_gba_2025} casos"
        ],
        "Mendoza (2017)": [
            f"{r2_mza_2017:.2f}",
            f"${ema_mza_2017:,.0f}",
            f"${ingreso_mza_2017:,.0f}",
            f"{err_mza_2017:.1f}%",
            f"{muestra_mza_2017} casos"
        ],
        "Mendoza (2025)": [
            f"{r2_mza_2025:.2f}",
            f"${ema_mza_2025:,.0f}",
            f"${ingreso_mza_2025:,.0f}",
            f"{err_mza_2025:.1f}%",
            f"{muestra_mza_2025} casos"
        ],
    }

    index = [
        "R2 (Explicación)",
        "Error Promedio Abs. (EMA)",
        "Ingreso Promedio Real",
        "Error Relativo (%)",
        "Muestra (N)"
    ]

    df = pd.DataFrame(data, index=index)

    plt.figure(figsize=(12, 5))
    plt.axis("off")

    tabla = plt.table(
        cellText=df.values,
        rowLabels=df.index,
        colLabels=df.columns,
        cellLoc='center',
        loc='center',
        colColours=['#f0f0f0'] * len(df.columns)
    )

    tabla.auto_set_font_size(False)
    tabla.set_fontsize(10)
    tabla.scale(1.2, 1.4)

    plt.title("Cuadro Comparativo de Métricas — GBA vs Mendoza (2017–2025)",
              fontsize=14, pad=18)
    plt.show()

    return df