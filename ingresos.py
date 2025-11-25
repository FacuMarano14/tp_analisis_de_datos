import pandas as pd
from typing import Dict, List
from ipc_mensual import inflacion_mensual
from utils import ANIOS, get_desagregaciones_multivariadas, get_aglomerados
from graficos import grafico_de_lineas

INFLACION_MENSUAL = pd.DataFrame(inflacion_mensual)

# ---------------------------------------------------------------------------- #
#                FUNCIONES DE CÁLCULO IPC           #
# ---------------------------------------------------------------------------- #

def obtener_ipc_trimestral() -> pd.DataFrame: 
   """Calcula la inflación trimestral compuesta a partir de la inflación mensual."""
   ipc_trimestrales = []
   trimestre = 1

   # Asegurar que el tamaño sea divisible por 3 (meses por trimestre)
   num_trimestres = len(INFLACION_MENSUAL) // 3

   for i in range(num_trimestres):
      try:
         ipc_trimestral = 1
         # Multiplicación de los factores de crecimiento mensual (1 + ipc/100)
         for j in range(3):
            # El IPC mensual está en porcentaje, se convierte a factor de crecimiento.
            ipc_trimestral *= (INFLACION_MENSUAL.loc[i*3 + j, "ipc"]) / 100 + 1

         ipc_trimestral -= 1 # Restamos 1 para obtener la variación trimestral
         
         # El año es el del primer mes del trimestre
         anio = int(INFLACION_MENSUAL.loc[i*3, "anio"]) 
         
         ipc_trimestrales.append({
            "anio": anio, 
            "trimestre": trimestre,           
            "ipc": float(ipc_trimestral) * 100 # Guardamos como porcentaje
         })

         if trimestre < 4:
            trimestre += 1
         else:
            trimestre = 1
      except Exception as e:
         # print(f"Error en cálculo IPC: {e}")
         continue

   return pd.DataFrame(ipc_trimestrales)

def obtener_ipc_trimestral_acumulada() -> pd.DataFrame:
   """
   Calcula el factor de ajuste acumulado desde el inicio de la serie, 
   normalizado para que el primer trimestre de la serie tenga un factor de 1.0.
   """
   df_ipc_trimestral = obtener_ipc_trimestral()
   
   # Convertimos el IPC (en porcentaje) a factor de crecimiento (1 + ipc/100)
   df_ipc_trimestral['factor_crecimiento'] = 1 + (df_ipc_trimestral['ipc'] / 100)
   
   # Acumulamos el producto para el factor acumulado (base: inicio de la serie)
   df_ipc_trimestral["ipc_acumulado"] = df_ipc_trimestral["factor_crecimiento"].cumprod()
   
   # Normalizamos para que el primer trimestre sea el período base (factor 1.0)
   factor_normalizador = df_ipc_trimestral.loc[0, 'ipc_acumulado']
   df_ipc_trimestral["ipc_acumulado"] = df_ipc_trimestral["ipc_acumulado"] / factor_normalizador

   # Nos quedamos con las columnas clave
   return df_ipc_trimestral.drop(columns=['factor_crecimiento', 'ipc'])


def calcular_ingreso_medio_desagregado(df_muestra: pd.DataFrame, columnas_agrupacion: List[str]) -> pd.DataFrame:
   """
   Calcula la media ponderada del ingreso total individual (P47T) por trimestre,
   desagregado por las columnas especificadas.
   """
   # 1. Asegurar tipos y filtrar datos válidos
   df_muestra['ANO4'] = pd.to_numeric(df_muestra['ANO4'], errors='coerce').astype('Int64')
   df_muestra['TRIMESTRE'] = pd.to_numeric(df_muestra['TRIMESTRE'], errors='coerce').astype('Int64')
   df_muestra['P47T'] = pd.to_numeric(df_muestra['P47T'], errors="coerce")
   df_muestra['PONDERA'] = pd.to_numeric(df_muestra['PONDERA'], errors="coerce")
   
   # Filtrar ingresos nulos/cero y ponderadores válidos
   df_filtrado = df_muestra[
      (df_muestra['P47T'].notna()) & 
      (df_muestra['P47T'] > 0) & 
      (df_muestra['PONDERA'].notna()) & 
      (df_muestra['PONDERA'] > 0)
   ].copy()

   # Columnas de agrupación (Año, Trimestre, las variables multivariadas)
   cols_group = ['ANO4', 'TRIMESTRE'] + columnas_agrupacion
   
   # 2. Calcular numerador (Ingreso * Pondera) y denominador (Pondera)
   df_filtrado['INGRESO_PONDERADO'] = df_filtrado['P47T'] * df_filtrado['PONDERA']
   
   # Agrupación y suma
   df_agregado = df_filtrado.groupby(cols_group).agg(
      Suma_Ingreso_Ponderado=('INGRESO_PONDERADO', 'sum'),
      Suma_Pondera=('PONDERA', 'sum')
   ).reset_index()
   
   # 3. Calcular la media ponderada
   # Usamos .replace(0, pd.NA) para evitar ZeroDivisionWarning si Suma_Pondera es 0
   df_agregado['INGRESO_MEDIO_NOMINAL'] = df_agregado['Suma_Ingreso_Ponderado'] / df_agregado['Suma_Pondera'].replace(0, pd.NA)
   
   return df_agregado.rename(columns={'ANO4': 'anio', 'TRIMESTRE': 'trimestre'}).drop(columns=['Suma_Ingreso_Ponderado', 'Suma_Pondera']).fillna(0)


def obtener_ingreso_real_desagregado(df_ingreso_nominal: pd.DataFrame) -> pd.DataFrame:
   """
   Calcula el ingreso real dividiendo el ingreso nominal por el factor 
   IPC acumulado trimestral.
   """
   df_ipc_trimestral_acumulada = obtener_ipc_trimestral_acumulada()
   
   # La fusión se hace en 'anio' y 'trimestre' y respeta las demás columnas de desagregación.
   # Usamos how='left' para mantener todas las combinaciones de ingreso nominal.
   df = df_ingreso_nominal.merge(df_ipc_trimestral_acumulada, on=["anio", "trimestre"], how='left')
   
   # Calcular el ingreso real
   # df["ipc_acumulado"] es el factor deflactor, normalizado a 1.0 en el primer trimestre.
   df["ingreso_media_real"] = df["INGRESO_MEDIO_NOMINAL"] / df["ipc_acumulado"]

   # Devolvemos solo las columnas de desagregación, año, trimestre e ingreso real.
   return df.drop(columns=['ipc_acumulado']).fillna(0) # Quitamos el factor IPC


# ---------------------------------------------------------------------------- #
#                GENERACIÓN COMPLETA               #
# ---------------------------------------------------------------------------- #

def generar_todos_los_ingresos(df_eph: pd.DataFrame) -> Dict[str, pd.DataFrame]:
   """
   Genera DataFrames de ingreso real para todas las combinaciones de desagregación (TOTAL, univariadas, multivariadas).
   """
   
   # Aseguramos que la columna AGLOMERADO esté en formato string
   if 'AGLOMERADO' in df_eph.columns:
      df_eph['AGLOMERADO'] = df_eph['AGLOMERADO'].astype(str)
      aglomerados = get_aglomerados()
   else:
      aglomerados = {}
      print("ADVERTENCIA: No se encontró la columna 'AGLOMERADO' en el DataFrame.")
      return {}
   
   columnas_desagregacion_cod = get_desagregaciones_multivariadas()
   
   # Añadimos la desagregación TOTAL (lista vacía)
   if [] not in columnas_desagregacion_cod:
      columnas_desagregacion_cod.append([]) 
   
   resultados_ingresos = {} 

   # Asumimos que los DF de entrada ya tienen las columnas *DESC* creadas en main.py
   for cols_cod in columnas_desagregacion_cod:
      # Usamos las columnas con sufijo _DESC (descripción) para agrupar
      columnas_agrupacion = [col + '_DESC' for col in cols_cod if col + '_DESC' in df_eph.columns]
      
      # La clave del diccionario
      key_parts = [col.replace('_DESC', '') for col in columnas_agrupacion]
      key = '_'.join(key_parts) if key_parts else 'TOTAL'
      key_name = f'ingresos_{key}'
      
      # Iterar sobre el único aglomerado en la muestra (ya que df_eph es de un solo aglomerado)
      if df_eph['AGLOMERADO'].empty:
         continue
         
      aglomerado_en_muestra = df_eph['AGLOMERADO'].iloc[0]
      aglomerado_nombre = aglomerados.get(aglomerado_en_muestra, 'DESCONOCIDO')
      
      # 1. Calcular Ingreso Nominal (desagregado)
      df_ingreso_nom = calcular_ingreso_medio_desagregado(df_eph, columnas_agrupacion)
      
      # 2. Calcular Ingreso Real
      df_ingreso_real = obtener_ingreso_real_desagregado(df_ingreso_nom)

      # 3. Añadir info del aglomerado
      df_ingreso_real['AGLOMERADO'] = aglomerado_en_muestra
      df_ingreso_real['AGLOMERADO_DESC'] = aglomerado_nombre
      
      resultados_ingresos[key_name] = df_ingreso_real
         
   return resultados_ingresos

# ---------------------------------------------------------------------------- #
#                FUNCIONES DE GRAFICADO             #
# ---------------------------------------------------------------------------- #

def _format_aglomerado_name(aglomerado_key: str) -> str:
   """Formatea el nombre del aglomerado para títulos de gráficos."""
   display_aglomerado = aglomerado_key.replace("_", " ")
   return display_aglomerado.upper() if aglomerado_key == "gba" else display_aglomerado.title()

def _plot_income_comparison(df_gm: pd.DataFrame, df_gba: pd.DataFrame, group_cols: List[str] = []):
   """
   Función helper para graficar comparativas de Ingreso Real entre aglomerados,
   permitiendo desagregación por múltiples columnas (group_cols).
   """
   
   # 1. Combinar y Preparar DF
   df_gm['AGLOMERADO_KEY'] = 'GRAN MENDOZA'
   df_gba['AGLOMERADO_KEY'] = 'GRAN BUENOS AIRES'
   
   # Solo necesitamos las columnas para el gráfico
   cols_to_keep = ['anio', 'ingreso_media_real', 'AGLOMERADO_KEY'] + group_cols
   df_combinado = pd.concat([df_gm[cols_to_keep], df_gba[cols_to_keep]])
   
   # Agrupación para promedio anual
   cols_group = ['anio', 'AGLOMERADO_KEY'] + group_cols
   df_anual = df_combinado.groupby(cols_group)['ingreso_media_real'].mean().reset_index()
   
   # 2. Generar columna de Leyenda
   if group_cols:
      # Columna que combina aglomerado y el grupo 
      # Convertimos las columnas de desagregación a string para unirlas
      df_anual['LEYENDA'] = df_anual['AGLOMERADO_KEY'] + ' - ' + df_anual[group_cols].astype(str).agg(' - '.join, axis=1)
   else:
      # Para el total, la línea es el aglomerado
      df_anual['LEYENDA'] = df_anual['AGLOMERADO_KEY']

   # 3. Formato para grafico_de_lineas
   df_plot = pd.DataFrame({'anio': df_anual['anio'].unique()})
   datos_grafico = []
   
   # Pivoteamos para que las leyendas sean las columnas a graficar
   for i, col_name in enumerate(df_anual['LEYENDA'].unique()):
      line_data = df_anual[df_anual['LEYENDA'] == col_name][['anio', 'ingreso_media_real']]
      
      # Creamos un nombre de columna único y seguro
      unique_col_name = f'VALOR_{i}' # Usamos un índice para garantizar unicidad, ya que el nombre de la leyenda puede ser largo o tener caracteres especiales.
      line_data.rename(columns={'ingreso_media_real': unique_col_name}, inplace=True)
      
      df_plot = df_plot.merge(line_data, on='anio', how='left')
      
      datos_grafico.append({
         "valor": unique_col_name, 
         "label": col_name 
      })

   # 4. Generar Título
   # Mapa para un título legible de desagregación
   mapping = {
      'CH04': 'Sexo', 
      'NIVEL_ED': 'Nivel Educativo', # Corregido: antes era NIVEL
      'PP04B_COD': 'Cat. Ocupacional', # Corregido: antes era PP04B
      'CH06_TRAMO': 'Tramo de Edad' # Corregido: Agregado para futuras desagregaciones
   }
   
   if not group_cols:
      group_title = 'Total'
   else:
      # Reemplazar los códigos cortos (ej: 'CH04_DESC') por nombres legibles
      readable_cols = [mapping.get(col.replace('_DESC', ''), col.replace('_DESC', '')) for col in group_cols]
      group_title = 'según ' + ' y '.join(readable_cols)

   titulo = f"Evolución comparativa del Ingreso Medio Real - {group_title} (2016-2025)"
   
   # 5. Graficar
   if datos_grafico and not df_plot.empty:
      grafico_de_lineas(
         df_plot.sort_values('anio'), 
         titulo, 
         "Año", 
         "Ingreso Real (Base Primer Trimestre)", 
         "anio",
         datos_grafico
      )

# --------------------- FUNCIONES WRAPPER PARA MAIN.PY ---------------------
# Estas funciones se adaptan para llamar a la nueva lógica de desagregación
# y mantener compatibilidad con el código de main.py.

def graficar_ingreso_real(df_gran_mendoza: pd.DataFrame, df_gba: pd.DataFrame):
   """
   Grafica la evolución del Ingreso Real Total (sin desagregación) para la comparativa.
   Mantiene compatibilidad con el llamado en main.py.
   """
   print("Calculando Ingreso Real Total para comparativa (wrapper graficar_ingreso_real)...")
   
   # Calcular el ingreso nominal y real TOTAL (sin desagregación [])
   df_nom_gm = calcular_ingreso_medio_desagregado(df_gran_mendoza.copy(), [])
   df_real_gm = obtener_ingreso_real_desagregado(df_nom_gm)

   df_nom_gba = calcular_ingreso_medio_desagregado(df_gba.copy(), [])
   df_real_gba = obtener_ingreso_real_desagregado(df_nom_gba)

   _plot_income_comparison(df_real_gm, df_real_gba, group_cols=[])


def graficar_ingreso_real_por_sexo(df_muestra: pd.DataFrame, aglomerado: str):
   """
   Grafica la evolución del Ingreso Real según Sexo (CH04_DESC) para un solo aglomerado.
   Mantiene compatibilidad con el llamado en main.py.
   """
   group_cols = ['CH04_DESC']
   aglomerado_nombre = _format_aglomerado_name(aglomerado)
   
   print(f"Calculando Ingreso Real según Sexo para {aglomerado_nombre} (wrapper graficar_ingreso_real_por_sexo)...")
   
   # 1. Calcular Ingreso Nominal desagregado por sexo
   df_ingreso_nom = calcular_ingreso_medio_desagregado(df_muestra, group_cols)
   
   # 2. Calcular Ingreso Real
   df_ingreso_real = obtener_ingreso_real_desagregado(df_ingreso_nom)

   # Agrupar anualmente
   df_plot = df_ingreso_real.groupby(['anio'] + group_cols)['ingreso_media_real'].mean().reset_index()
   
   # 3. Pivotar para tener Hombre/Mujer como columnas (asumiendo etiquetas 'Varón'/'Mujer' en CH04_DESC)
   df_plot_pivot = df_plot.pivot(index='anio', columns='CH04_DESC', values='ingreso_media_real').reset_index()
   
   # 4. Renombrar a 'hombre' y 'mujer' para ser compatible con el ploteo anterior
   column_mapping = {
      'Varón': 'hombre',
      'Mujer': 'mujer'
   }
   df_plot_pivot.rename(columns={k: v for k, v in column_mapping.items() if k in df_plot_pivot.columns}, inplace=True)
   
   # 5. Preparar la lista de datos para el gráfico
   datos_grafico = []
   if 'mujer' in df_plot_pivot.columns:
      datos_grafico.append({"valor": "mujer", "label": "Mujer"})
   if 'hombre' in df_plot_pivot.columns:
      datos_grafico.append({"valor": "hombre", "label": "Hombre"})
   
   if datos_grafico:
      grafico_de_lineas(
         df_plot_pivot, 
         f"Evolución comparativa del Ingreso Medio Real según sexo en {aglomerado_nombre} (2016-2025)", 
         "Años", 
         "Ingreso Real (Base Primer Trimestre)", 
         "anio",
         datos_grafico
      )

# ---------------------------------------------------------------------------- #
#            NUEVO PUNTO DE ENTRADA MULTIVARIADO          #
# ---------------------------------------------------------------------------- #

def generar_y_graficar_ingresos_completos(df_gran_mendoza: pd.DataFrame, df_gba: pd.DataFrame):
   """
   Punto de entrada unificado para generar y graficar todos los ingresos 
   (Totales, Univariados y Multivariados con comparativa Gran Mendoza vs GBA).
   """
   
   # 1. Generamos todos los resultados una sola vez
   print("\n--- Calculando todas las desagregaciones de Ingreso Real (Totales, Univariadas y Multivariadas) ---")
   resultados_ingresos_gm = generar_todos_los_ingresos(df_gran_mendoza.copy())
   resultados_ingresos_gba = generar_todos_los_ingresos(df_gba.copy())
   
   # 2. Identificar las claves para graficar (intersección de resultados)
   all_keys = set(resultados_ingresos_gm.keys()) & set(resultados_ingresos_gba.keys())
   
   print("\n--- Generando Gráficos de Ingreso Medio Real (Comparativa de todas las desagregaciones) ---")
   
   # Columnas base correctas (de utils.py)
   original_cols_base = ['CH04', 'NIVEL_ED', 'PP04B_COD', 'CH06_TRAMO'] 

   for key in all_keys:
      df_gm = resultados_ingresos_gm[key]
      df_gba = resultados_ingresos_gba[key]
      
      # Las columnas de agrupación son las que vienen después de 'ingresos_'
      key_content = key.replace('ingresos_', '')
      
      # Caso TOTAL
      if key_content == 'TOTAL' or not key_content: 
         group_cols = []
      else:
         # Lógica de corrección: Reconstruir group_cols usando los nombres base para evitar el KeyError
         group_cols = []
         for col in original_cols_base:
            # Buscamos si la clave contiene la versión "sin DESC" (ej: NIVEL_ED)
            if col in key_content:
               group_cols.append(f'{col}_DESC')
      
      # Generar gráfico
      # Si hay inconsistencia, intentamos la lógica original (fallback), aunque la anterior es más segura
      if not group_cols and key_content != 'TOTAL':
         # Fallback a la lógica original que está fallando (pero con el split corregido)
         group_cols = [col + '_DESC' for col in key_content.split('_') if col]
         
      _plot_income_comparison(df_gm.copy(), df_gba.copy(), group_cols=group_cols)
   
   print("--- Todos los gráficos de Ingreso Medio Real (Totales, Univariados y Multivariados) han sido generados. ---")