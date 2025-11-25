# import geopandas as gpd
# import pandas as pd
# from enum import Enum
# import numpy as np
# import os
# # Importamos la función de pre-procesamiento para el análisis multivariado
# from utils import ANIOS, agregar_columnas_descriptivas 
# from typing import TypedDict, List

# # Reemplazamos las funciones univariadas de tasas e ingresos por las nuevas unificadas
# from ingresos import generar_y_graficar_ingresos_completos
# from tasas import generar_y_graficar_tasas_completas 

# from modelado import imputar_ingresos
# from graficos import graficar_distribucion_ingreso
# from geo import graficar_gba_con_ingresos, graficar_aglomerado_con_ingresos

# # ------------------------ enumeradores y diccionarios ----------------------- #
# class CategoriasEPH(Enum):
#     HOGAR = "hogar"
#     INVIVIDUAL = "individual"


# # -------------------------------- constantes -------------------------------- #
# AGLOMERADO = {"gran_mendoza":"10", "gba":"33"}

# def init():
#     # precargar datos si aun no lo estan
#     if not os.path.exists("periodos/parquet"):
#         print("Microdatos no precargados.")
#         precargar_microdatos_eph("gran_mendoza");
#         precargar_microdatos_eph("gba");

# def precargar_microdatos_eph(aglomerado: str):
#     # precargo los datos en bruto y los transformo al formato Parquet (mas rapido)

#     print("Iniciando precarga de datos.")

#     # creo directorios
#     os.makedirs(f"periodos/parquet/{aglomerado}/hogar", exist_ok=True)
#     os.makedirs(f"periodos/parquet/{aglomerado}/individual", exist_ok=True)

#     for año in ANIOS:
#         print(f"\n--{año}--")

#         for t in range(4):
#             try:
#                 # obtengo df de cada trimestre (hogar e individual)
#                 df_hogar = pd.read_csv(f"periodos/raw/hogar/usu_hogar_T{t + 1}{año - 2000}.txt", sep=";", encoding="latin1", dtype=str, low_memory=False)
#                 df_individual = pd.read_csv(f"periodos/raw/individual/usu_individual_T{t + 1}{año - 2000}.txt", sep=";", encoding="latin1", dtype=str, low_memory=False)

#                 # filtro segun aglomerado
#                 df_hogar_filtrado = df_hogar.loc[df_hogar.AGLOMERADO == AGLOMERADO[aglomerado]]
#                 df_individual_filtrado = df_individual.loc[df_individual.AGLOMERADO == AGLOMERADO[aglomerado]]

#                 # almaceno df en formato parquet
#                 df_hogar_filtrado.to_parquet(f"periodos/parquet/{aglomerado}/hogar/usu_hogar_T{t + 1}{año - 2000}.parquet", index=False)
#                 df_individual_filtrado.to_parquet(f"periodos/parquet/{aglomerado}/individual/usu_individual_T{t + 1}{año - 2000}.parquet", index=False)

#                 print(f"✅ Microdatos del trimestre {t + 1} del año {año} agregado.")
#             except FileNotFoundError:
#                 print(f"❌ Microdatos del trimestre {t + 1} del año {año} no encontrado.")
#             except Exception as e:
#                 print(f"⚠️ Error al procesar datos: {e}")
        

#     print("\nDatos EPH precargados exitosamente!")

# def obtener_datos_aual_trimestral(aglomerado: str, año: int, trimestre: int):
#     if(año < 2016 or año > 2025): return print("Año fuera de rango.")
#     if(trimestre < 0 or trimestre > 4): return print("Trimestre fuera de rango.")

#     try:    
#         df_trimestral = pd.read_parquet(f"periodos/parquet/{aglomerado}/{CategoriasEPH.INVIVIDUAL.value}/usu_{CategoriasEPH.INVIVIDUAL.value}_T{trimestre}{año - 2000}.parquet")

#         return df_trimestral
#     except FileNotFoundError:
#         print(f"❌ Microdatos del trimestre {trimestre} del año {año} no encontrado.")
                
#         return None
    
# def obtener_datos_anual(aglomerado: str, año: int):
#     if(año < 2016 or año > 2025): return print("Año fuera de rango.")

#     df = pd.DataFrame();

#     for t in range(4):
#         df_trimestral = obtener_datos_aual_trimestral(aglomerado, año, t + 1)

#         # si se obtuvieron los datos concateno el df con los trimestres anteriores
#         if isinstance(df_trimestral, pd.DataFrame):
#             df = pd.concat([df, df_trimestral])
        
#     return df

# def obtener_datos(aglomerado: str) -> pd.DataFrame:
#     df_total = pd.DataFrame()

#     for año in ANIOS:
#         df_anual = obtener_datos_anual(aglomerado, año)
#         df_total = pd.concat([df_total, df_anual])
        
#     return df_total

# init()
# # obtengo datos de cada aglomerado
# df_gba = obtener_datos("gba")
# df_gran_mendoza = obtener_datos("gran_mendoza")

# # ---------------------------------------------------------------------------- #
# #                *** LÍNEAS AGREGADAS PARA DEBUGGEAR EL KEYERROR *** #
# # ---------------------------------------------------------------------------- #
# print("\n--- Columnas en df_gba antes de agregar descriptivas ---")
# print(df_gba.columns)
# # Puedes imprimir también las columnas de df_gran_mendoza si lo necesitas:
# # print("\n--- Columnas en df_gran_mendoza antes de agregar descriptivas ---")
# # print(df_gran_mendoza.columns)
# # ---------------------------------------------------------------------------- #

# # ---------------------------------------------------------------------------- #
# #                PASO CLAVE: AGREGAR COLUMNAS DESCRIPTIVAS                     #
# # ---------------------------------------------------------------------------- #
# print("\n--- Agregando columnas descriptivas para análisis multivariado ---")
# df_gba = agregar_columnas_descriptivas(df_gba)
# df_gran_mendoza = agregar_columnas_descriptivas(df_gran_mendoza)
# print("--- Columnas descriptivas añadidas exitosamente ---")


# # ---------------------------------------------------------------------------- #
# #          MUESTRO GRÁFICOS (Ahora usando las funciones unificadas)            #
# # ---------------------------------------------------------------------------- #

# # 1. Análisis de Tasas (Totales, Univariado y Multivariado)
# generar_y_graficar_tasas_completas(df_gran_mendoza, df_gba)

# # 2. Análisis de Ingresos (Totales, Univariado y Multivariado)
# generar_y_graficar_ingresos_completos(df_gran_mendoza, df_gba)


# # ---------------------------------------------------------------------------- #
# #                               MODELADO Y GEO                                 #
# # ---------------------------------------------------------------------------- #
# # Obtención de datos del trimestre actual (Q2 2025) para modelado
# df_gba_2_2025 = obtener_datos_aual_trimestral("gba", 2025, 2)
# df_gran_mendoza_2_2025 = obtener_datos_aual_trimestral("gran_mendoza", 2025, 2)

# if (isinstance(df_gba_2_2025, pd.DataFrame) and not df_gba_2_2025.empty):
#     # Imputación para GBA
#     df_gba_imputado = imputar_ingresos(df_gba_2_2025.copy(), "GBA")
#     # Graficar distribución de ingreso para GBA
#     graficar_distribucion_ingreso(df_gba_2_2025.copy(), df_gba_imputado, "GBA")

# if (isinstance(df_gran_mendoza_2_2025, pd.DataFrame) and not df_gran_mendoza_2_2025.empty):
#     # Imputación para Gran Mendoza
#     df_gran_mendoza_inputado = imputar_ingresos(df_gran_mendoza_2_2025.copy(), "Gran Mendoza")
#     # Graficar distribución de ingreso para Gran Mendoza
#     graficar_distribucion_ingreso(df_gran_mendoza_2_2025.copy(), df_gran_mendoza_inputado, "Gran Mendoza")

# # 4. Visualización Georreferenciada (Gran Mendoza)
# graficar_aglomerado_con_ingresos(df_gran_mendoza, "Gran Mendoza")
import geopandas as gpd
import pandas as pd
from enum import Enum
import numpy as np
import os
# [MODIFICACIÓN] Importamos las nuevas constantes y la función del cuadro comparativo
from utils import ANIOS, agregar_columnas_descriptivas, METRICAS_GBA, METRICAS_MZA, mostrar_cuadro_metricas_comparado 
from typing import TypedDict, List

# Reemplazamos las funciones univariadas de tasas e ingresos por las nuevas unificadas
from ingresos import generar_y_graficar_ingresos_completos
from tasas import generar_y_graficar_tasas_completas 

from modelado import imputar_ingresos
from graficos import graficar_distribucion_ingreso
from geo import graficar_gba_con_ingresos, graficar_aglomerado_con_ingresos

# ------------------------ enumeradores y diccionarios ----------------------- #
class CategoriasEPH(Enum):
    HOGAR = "hogar"
    INVIVIDUAL = "individual"


# -------------------------------- constantes -------------------------------- #
AGLOMERADO = {"gran_mendoza":"10", "gba":"33"}

def init():
    # precargar datos si aun no lo estan
    if not os.path.exists("periodos/parquet"):
        print("Microdatos no precargados.")
        precargar_microdatos_eph("gran_mendoza");
        precargar_microdatos_eph("gba");

def precargar_microdatos_eph(aglomerado: str):
    # precargo los datos en bruto y los transformo al formato Parquet (mas rapido)

    print("Iniciando precarga de datos.")

    # creo directorios
    os.makedirs(f"periodos/parquet/{aglomerado}/hogar", exist_ok=True)
    os.makedirs(f"periodos/parquet/{aglomerado}/individual", exist_ok=True)

    for año in ANIOS:
        print(f"\n--{año}--")

        for t in range(4):
            try:
                # obtengo df de cada trimestre (hogar e individual)
                df_hogar = pd.read_csv(f"periodos/raw/hogar/usu_hogar_T{t + 1}{año - 2000}.txt", sep=";", encoding="latin1", dtype=str, low_memory=False)
                df_individual = pd.read_csv(f"periodos/raw/individual/usu_individual_T{t + 1}{año - 2000}.txt", sep=";", encoding="latin1", dtype=str, low_memory=False)

                # filtro segun aglomerado
                df_hogar_filtrado = df_hogar.loc[df_hogar.AGLOMERADO == AGLOMERADO[aglomerado]]
                df_individual_filtrado = df_individual.loc[df_individual.AGLOMERADO == AGLOMERADO[aglomerado]]

                # almaceno df en formato parquet
                df_hogar_filtrado.to_parquet(f"periodos/parquet/{aglomerado}/hogar/usu_hogar_T{t + 1}{año - 2000}.parquet", index=False)
                df_individual_filtrado.to_parquet(f"periodos/parquet/{aglomerado}/individual/usu_individual_T{t + 1}{año - 2000}.parquet", index=False)

                print(f"✅ Microdatos del trimestre {t + 1} del año {año} agregado.")
            except FileNotFoundError:
                print(f"❌ Microdatos del trimestre {t + 1} del año {año} no encontrado.")
            except Exception as e:
                print(f"⚠️ Error al procesar datos: {e}")
        

    print("\nDatos EPH precargados exitosamente!")

def obtener_datos_aual_trimestral(aglomerado: str, año: int, trimestre: int):
    if(año < 2016 or año > 2025): return print("Año fuera de rango.")
    if(trimestre < 0 or trimestre > 4): return print("Trimestre fuera de rango.")

    try:     
        df_trimestral = pd.read_parquet(f"periodos/parquet/{aglomerado}/{CategoriasEPH.INVIVIDUAL.value}/usu_{CategoriasEPH.INVIVIDUAL.value}_T{trimestre}{año - 2000}.parquet")

        return df_trimestral
    except FileNotFoundError:
        print(f"❌ Microdatos del trimestre {trimestre} del año {año} no encontrado.")
                
        return None
    
def obtener_datos_anual(aglomerado: str, año: int):
    if(año < 2016 or año > 2025): return print("Año fuera de rango.")

    df = pd.DataFrame();

    for t in range(4):
        df_trimestral = obtener_datos_aual_trimestral(aglomerado, año, t + 1)

        # si se obtuvieron los datos concateno el df con los trimestres anteriores
        if isinstance(df_trimestral, pd.DataFrame):
            df = pd.concat([df, df_trimestral])
        
    return df

def obtener_datos(aglomerado: str) -> pd.DataFrame:
    df_total = pd.DataFrame()

    for año in ANIOS:
        df_anual = obtener_datos_anual(aglomerado, año)
        df_total = pd.concat([df_total, df_anual])
        
    return df_total

init()
# obtengo datos de cada aglomerado
df_gba = obtener_datos("gba")
df_gran_mendoza = obtener_datos("gran_mendoza")

# ---------------------------------------------------------------------------- #
#             *** LÍNEAS AGREGADAS PARA DEBUGGEAR EL KEYERROR *** #
# ---------------------------------------------------------------------------- #
print("\n--- Columnas en df_gba antes de agregar descriptivas ---")
print(df_gba.columns)
# Puedes imprimir también las columnas de df_gran_mendoza si lo necesitas:
# print("\n--- Columnas en df_gran_mendoza antes de agregar descriptivas ---")
# print(df_gran_mendoza.columns)
# ---------------------------------------------------------------------------- #

# ---------------------------------------------------------------------------- #
#             PASO CLAVE: AGREGAR COLUMNAS DESCRIPTIVAS                      #
# ---------------------------------------------------------------------------- #
print("\n--- Agregando columnas descriptivas para análisis multivariado ---")
df_gba = agregar_columnas_descriptivas(df_gba)
df_gran_mendoza = agregar_columnas_descriptivas(df_gran_mendoza)
print("--- Columnas descriptivas añadidas exitosamente ---")


# ---------------------------------------------------------------------------- #
#          MUESTRO GRÁFICOS (Ahora usando las funciones unificadas)             #
# ---------------------------------------------------------------------------- #

# 1. Análisis de Tasas (Totales, Univariado y Multivariado)
generar_y_graficar_tasas_completas(df_gran_mendoza, df_gba)

# 2. Análisis de Ingresos (Totales, Univariado y Multivariado)
generar_y_graficar_ingresos_completos(df_gran_mendoza, df_gba)


# ---------------------------------------------------------------------------- #
#                               MODELADO Y GEO                                 #
# ---------------------------------------------------------------------------- #
# Obtención de datos del trimestre actual (Q2 2025) para modelado
df_gba_2_2025 = obtener_datos_aual_trimestral("gba", 2025, 2)
df_gran_mendoza_2_2025 = obtener_datos_aual_trimestral("gran_mendoza", 2025, 2)

if (isinstance(df_gba_2_2025, pd.DataFrame) and not df_gba_2_2025.empty):
    # Imputación para GBA
    df_gba_imputado = imputar_ingresos(df_gba_2_2025.copy(), "GBA")
    # Graficar distribución de ingreso para GBA
    graficar_distribucion_ingreso(df_gba_2_2025.copy(), df_gba_imputado, "GBA")

if (isinstance(df_gran_mendoza_2_2025, pd.DataFrame) and not df_gran_mendoza_2_2025.empty):
    # Imputación para Gran Mendoza
    df_gran_mendoza_inputado = imputar_ingresos(df_gran_mendoza_2_2025.copy(), "Gran Mendoza")
    # Graficar distribución de ingreso para Gran Mendoza
    graficar_distribucion_ingreso(df_gran_mendoza_2_2025.copy(), df_gran_mendoza_inputado, "Gran Mendoza")

# 4. Visualización Georreferenciada (Gran Mendoza)
graficar_aglomerado_con_ingresos(df_gran_mendoza, "Gran Mendoza")


# ---------------------------------------------------------------------------- #
#                         📊 CUADRO DE MÉTRICAS COMPARADAS (AÑADIDO)           #
# ---------------------------------------------------------------------------- #
print("\n--- Generando Cuadro Comparativo de Métricas GBA vs Mendoza ---")
# Llamamos a la nueva función usando las constantes que ahora están en utils
mostrar_cuadro_metricas_comparado(**METRICAS_GBA, **METRICAS_MZA)
print("--- Visualización de métricas precalculadas completada. ---")