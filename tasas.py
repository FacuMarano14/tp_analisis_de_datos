import pandas as pd

from typing import Dict, List

from utils import ANIOS, get_aglomerados, get_desagregaciones_multivariadas, MAPEO_SEXO

from graficos import grafico_de_lineas


# ---------------------------------------------------------------------------- #
#                             CONSTANTES EPH                                #
# ---------------------------------------------------------------------------- #

# Códigos de EPH para la variable ESTADO (Condición de Actividad):
OCUPADO = 1
DESOCUPADO = 2
INACTIVO = 3
MENOR_10 = 4

POBLACION_ACTIVA = [OCUPADO, DESOCUPADO]

# --- Códigos de Columnas de Tasas ---
TASA_ACTIVIDAD = 'TASA_ACTIVIDAD'
TASA_EMPLEO = 'TASA_EMPLEO'
TASA_DESOCUPACION = 'TASA_DESOCUPACION'

TASAS = [TASA_ACTIVIDAD, TASA_EMPLEO, TASA_DESOCUPACION]

# ---------------------------------------------------------------------------- #
#                             FUNCIONES DE CÁLCULO                            #
# ---------------------------------------------------------------------------- #

def calcular_tasas_desagregadas(df: pd.DataFrame, aglomerado_cod: str, columnas_agrupacion: List[str]) -> pd.DataFrame:
      """
      Calcula Tasa de Actividad, Tasa de Empleo y Tasa de Desocupación 
      para un aglomerado específico, desagregado por las columnas_agrupacion.
      Utiliza el enfoque de PANDAS groupby (más eficiente).
      """
      
      # Asegurar que las columnas existen y son numéricas
      df['ESTADO'] = pd.to_numeric(df['ESTADO'], errors="coerce")
      df['PONDERA'] = pd.to_numeric(df['PONDERA'], errors="coerce")
      df['CH06'] = pd.to_numeric(df['CH06'], errors="coerce")
      
      # Filtrar por aglomerado y por población de 10 años o más
      df_filtrado = df[
            (df['AGLOMERADO'].astype(str) == aglomerado_cod) & 
            (df['CH06'].astype(float) >= 10) # Filtrar por edad >= 10 años
      ]
      
      # Columnas de agrupación (Año, Trimestre, las variables multivariadas)
      cols_group = ['ANO4', 'TRIMESTRE'] + columnas_agrupacion
      
      # 1. Preparar la tabla de contingencia para el cálculo
      df_contingencia = df_filtrado.groupby(cols_group + ['ESTADO'])['PONDERA'].sum().unstack(fill_value=0)
      df_contingencia.columns = [f'POB_{col}' for col in df_contingencia.columns]
      df_contingencia.reset_index(inplace=True)

      # 2. Calcular Poblaciones Clave
      df_contingencia['POBLACION_REFERENCIA'] = df_contingencia.get(f'POB_{OCUPADO}', 0) + \
                                                                     df_contingencia.get(f'POB_{DESOCUPADO}', 0) + \
                                                                     df_contingencia.get(f'POB_{INACTIVO}', 0)
      
      df_contingencia['POBLACION_ACTIVA'] = df_contingencia.get(f'POB_{OCUPADO}', 0) + \
                                                               df_contingencia.get(f'POB_{DESOCUPADO}', 0)
      
      df_contingencia['POBLACION_OCUPADA'] = df_contingencia.get(f'POB_{OCUPADO}', 0)
      
      df_contingencia['POBLACION_DESOCUPADA'] = df_contingencia.get(f'POB_{DESOCUPADO}', 0)
      
      # 3. Calcular Tasas (Multiplicar por 100 para porcentaje)
      
      # Tasa de Actividad: PEA / POB_REF
      df_contingencia[TASA_ACTIVIDAD] = (df_contingencia['POBLACION_ACTIVA'] / df_contingencia['POBLACION_REFERENCIA'].replace(0, pd.NA)) * 100
      
      # Tasa de Empleo: Ocupados / POB_REF
      df_contingencia[TASA_EMPLEO] = (df_contingencia['POBLACION_OCUPADA'] / df_contingencia['POBLACION_REFERENCIA'].replace(0, pd.NA)) * 100
      
      # Tasa de Desocupación: Desocupados / PEA
      df_contingencia[TASA_DESOCUPACION] = (df_contingencia['POBLACION_DESOCUPADA'] / df_contingencia['POBLACION_ACTIVA'].replace(0, pd.NA)) * 100
      
      # Limpiar columnas de contingencia temporales y de población 
      cols_a_eliminar = [col for col in df_contingencia.columns if col.startswith('POB_') or col.startswith('POBLACION_')]
      df_tasas = df_contingencia.drop(columns=cols_a_eliminar)

      return df_tasas.fillna(0)


def calcular_todas_las_tasas(df_eph: pd.DataFrame) -> Dict[str, pd.DataFrame]:
      """
      Genera DataFrames de tasas para todas las combinaciones de desagregación.
      """
      # Se asume que df_eph ya tiene las etiquetas aplicadas por main.py (e.g., CH04_DESC)
      df_eph['ANO4'] = pd.to_numeric(df_eph['ANO4'], errors='coerce').astype('Int64')
      df_eph['TRIMESTRE'] = pd.to_numeric(df_eph['TRIMESTRE'], errors='coerce').astype('Int64')
      
      aglomerados = get_aglomerados()
      
      columnas_desagregacion_cod = get_desagregaciones_multivariadas()
      
      # Añadimos la desagregación TOTAL (lista vacía) si no está en utils.py
      if [] not in columnas_desagregacion_cod:
            columnas_desagregacion_cod.append([]) 
      
      resultados_tasas = {} 

      for cols_cod in columnas_desagregacion_cod:
            # Usamos las columnas con sufijo _DESC (descripción) para agrupar
            columnas_agrupacion = [col + '_DESC' for col in cols_cod]
            
            # La clave del diccionario
            key = '_'.join(columnas_agrupacion) if columnas_agrupacion else 'TOTAL'
            key_name = f'tasas_{key}'
            
            df_combinado = pd.DataFrame()
            
            for cod, nombre in aglomerados.items():
                  
                  columnas_existentes = [c for c in columnas_agrupacion if c in df_eph.columns]

                  if columnas_agrupacion and len(columnas_existentes) != len(columnas_agrupacion):
                           continue

                  df_tasas_agg = calcular_tasas_desagregadas(df_eph, cod, columnas_existentes)
                  df_tasas_agg['AGLOMERADO'] = cod
                  df_tasas_agg['AGLOMERADO_DESC'] = nombre
                  
                  df_combinado = pd.concat([df_combinado, df_tasas_agg], ignore_index=True)

            resultados_tasas[key_name] = df_combinado
            
      return resultados_tasas

# ---------------------------------------------------------------------------- #
#                            FUNCIONES DE GRAFICADO                     #
# ---------------------------------------------------------------------------- #

def _format_aglomerado_name(aglomerado_key: str) -> str:
      """Formatea el nombre del aglomerado para títulos de gráficos."""
      display_aglomerado = aglomerado_key.replace("_", " ")
      return display_aglomerado.upper() if aglomerado_key == "gba" else display_aglomerado.title()

def _plot_rate_comparison(df_gm: pd.DataFrame, df_gba: pd.DataFrame, tasa: str, group_cols: List[str] = []):
      """
      Función helper para graficar comparativas de una tasa entre aglomerados.
      Permite desagregación por múltiples columnas (group_cols).
      """
      
      # 1. Combinar y Preparar DF
      df_gm['AGLOMERADO_KEY'] = 'GRAN MENDOZA'
      df_gba['AGLOMERADO_KEY'] = 'GRAN BUENOS AIRES'
      
      df_combinado = pd.concat([df_gm, df_gba])
      
      # Agrupación para promedio anual
      cols_group = ['ANO4', 'AGLOMERADO_KEY'] + group_cols
      df_anual = df_combinado.groupby(cols_group)[tasa].mean().reset_index()
      df_anual.rename(columns={'ANO4': 'anio'}, inplace=True)
      
      # 2. Generar columna de Leyenda
      if group_cols:
            # Columna que combina aglomerado y el grupo (ej: GBA - Varón - Secundario completo)
            df_anual['LEYENDA'] = df_anual['AGLOMERADO_KEY'] + ' - ' + df_anual[group_cols].astype(str).agg(' - '.join, axis=1)
      else:
            # Para el total, la línea es el aglomerado
            df_anual['LEYENDA'] = df_anual['AGLOMERADO_KEY']

      # 3. Formato para grafico_de_lineas
      df_plot = pd.DataFrame({'anio': df_anual['anio'].unique()})
      datos_grafico = []
      
      # Pivoteamos para que las leyendas sean las columnas a graficar
      for col_name in df_anual['LEYENDA'].unique():
            line_data = df_anual[df_anual['LEYENDA'] == col_name][['anio', tasa]]
            
            # El nombre de la columna en el DF de plot debe ser único
            unique_col_name = f'VALOR_{col_name}'
            line_data.rename(columns={tasa: unique_col_name}, inplace=True)
            
            df_plot = df_plot.merge(line_data, on='anio', how='left')
            
            datos_grafico.append({
                  "valor": unique_col_name, 
                  "label": col_name 
            })

      # 4. Generar Título
      # CORRECCIÓN #1: Se cambia 'NIVEL' por 'NIVEL_ED' en el reemplazo del título para coincidir con la columna real y descripción.
      group_title = 'Totales' if not group_cols else 'según ' + ' y '.join(group_cols).replace('_DESC', '').replace('CH04', 'Sexo').replace('NIVEL_ED', 'Nivel Educativo').replace('PP04B_COD', 'Cat. Ocupacional')
      titulo = f"Evolución comparativa de la Tasa de {tasa.replace('TASA_', '').title().replace('_', ' ')} - {group_title} (2016-2025)"
      
      # 5. Graficar
      grafico_de_lineas(
            df_plot.sort_values('anio'), 
            titulo, 
            "Año", 
            f"Tasa (%) de {tasa.replace('TASA_', '').title().replace('_', ' ')}", 
            "anio",
            datos_grafico
      )

def graficar_tasas_aglomerado(df_aglomerado: pd.DataFrame, aglomerado: str, key_name: str, group_cols: List[str]):
      """
      Función helper para graficar las tasas desagregadas de un solo aglomerado.
      """
      aglomerado_nombre = _format_aglomerado_name(aglomerado)
      
      for tasa in TASAS:
            # 1. Agrupamos por año y las columnas de desagregación, y sacamos el promedio trimestral
            df_anual = df_aglomerado.groupby(['ANO4'] + group_cols)[tasa].mean().reset_index()
            df_anual.rename(columns={'ANO4': 'anio'}, inplace=True)
            
            # 2. Generamos la columna de Leyenda
            df_anual['LEYENDA'] = df_anual[group_cols].astype(str).agg(' - '.join, axis=1)

            # 3. Formato para grafico_de_lineas
            df_plot = pd.DataFrame({'anio': df_anual['anio'].unique()})
            datos_grafico = []
            
            # Pivoteamos para que las leyendas sean las columnas a graficar
            for col_name in df_anual['LEYENDA'].unique():
                  line_data = df_anual[df_anual['LEYENDA'] == col_name][['anio', tasa]]
                  
                  # El nombre de la columna en el DF de plot debe ser único
                  unique_col_name = f'VALOR_{col_name}'
                  line_data.rename(columns={tasa: unique_col_name}, inplace=True)
                  
                  df_plot = df_plot.merge(line_data, on='anio', how='left')
                  
                  datos_grafico.append({
                        "valor": unique_col_name, 
                        "label": col_name 
                  })

            # 4. Título
            # CORRECCIÓN #2: Se cambia 'NIVEL' por 'NIVEL_ED' en el reemplazo del título para coincidir con la columna real y descripción.
            group_title = 'según ' + ' y '.join(group_cols).replace('_DESC', '').replace('CH04', 'Sexo').replace('NIVEL_ED', 'Nivel Educativo').replace('PP04B_COD', 'Cat. Ocupacional')
            titulo = f"Evolución de la Tasa de {tasa.replace('TASA_', '').title().replace('_', ' ')} {group_title} en {aglomerado_nombre} (2016-2025)"
            
            if datos_grafico:
                  grafico_de_lineas(
                        df_plot.sort_values('anio'), 
                        titulo, 
                        "Año", 
                        f"Tasa (%) de {tasa.replace('TASA_', '').title().replace('_', ' ')}", 
                        "anio",
                        datos_grafico
                  )

# --------------------- FUNCIONES WRAPPER PARA MAIN.PY ---------------------

def graficar_tasas(df_gran_mendoza: pd.DataFrame, df_gba: pd.DataFrame):
      """
      Grafica la evolución de las Tasas Totales (sin desagregación) para la comparativa de aglomerados.
      Mantiene compatibilidad con el llamado en main.py.
      """
      print("Calculando tasas totales para comparativa (wrapper graficar_tasas)...")
      # Para obtener las tasas totales, llamamos a calcular_tasas_desagregadas con agrupacion vacía []
      
      # NOTA: Los códigos '10' y '33' provienen de utils.get_aglomerados()
      df_gm_total = calcular_tasas_desagregadas(df_gran_mendoza, '10', [])
      df_gba_total = calcular_tasas_desagregadas(df_gba, '33', [])
      
      for tasa in TASAS:
            _plot_rate_comparison(df_gm_total.copy(), df_gba_total.copy(), tasa, group_cols=[])

def graficar_tasas_segun_sexo(df_muestra: pd.DataFrame, aglomerado: str):
      """
      Grafica la evolución de las Tasas según Sexo (CH04_DESC) para un solo aglomerado.
      Mantiene compatibilidad con el llamado en main.py.
      """
      aglomerado_cod = '33' if aglomerado == 'gba' else '10'
      group_cols = ['CH04_DESC']
      
      print(f"Calculando tasas según Sexo para {_format_aglomerado_name(aglomerado)} (wrapper graficar_tasas_segun_sexo)...")
      
      # Calculamos las tasas desagregadas por Sexo (CH04_DESC)
      df_tasas_sexo = calcular_tasas_desagregadas(df_muestra, aglomerado_cod, group_cols)
      
      # Usamos la nueva función helper para graficar
      graficar_tasas_aglomerado(df_tasas_sexo, aglomerado, 'tasas_CH04_DESC', group_cols)

# ---------------------------------------------------------------------------- #
#                     NUEVO PUNTO DE ENTRADA MULTIVARIADO                      #
# ---------------------------------------------------------------------------- #

def generar_y_graficar_tasas_completas(df_gran_mendoza: pd.DataFrame, df_gba: pd.DataFrame):
      """
      Punto de entrada unificado para generar y graficar todas las tasas:
      1. Totales (comparativa GBA vs GM)
      2. Por Sexo (CH04_DESC) por aglomerado.
      3. Multivariadas (Todas las demás desagregaciones).
      """
      
      # 1. Generamos todos los resultados una sola vez
      print("\n--- Calculando todas las desagregaciones (Totales, Univariadas y Multivariadas) ---")
      resultados_tasas_gm = calcular_todas_las_tasas(df_gran_mendoza.copy())
      resultados_tasas_gba = calcular_todas_las_tasas(df_gba.copy())
      
      # 2. Identificar las claves para graficar (excluir TOTAL y CH04_DESC, que ya tienen sus wrappers)
      all_keys = set(resultados_tasas_gm.keys()) & set(resultados_tasas_gba.keys())
      
      # Excluir las que ya están cubiertas por los wrappers o no tienen desagregación
      keys_to_plot_univariado_multivariado = [
            k for k in all_keys 
            if 'TOTAL' not in k and 'CH04_DESC' not in k
      ]

      print("\n--- Generando Gráficos de Tasas Totales (Reutilizando Wrapper) ---")
      # Tasa Total (wrapper graficar_tasas)
      df_gm_total = resultados_tasas_gm['tasas_TOTAL']
      df_gba_total = resultados_tasas_gba['tasas_TOTAL']
      for tasa in TASAS:
            _plot_rate_comparison(df_gm_total.copy(), df_gba_total.copy(), tasa, group_cols=[])
      
      print("\n--- Generando Gráficos de Tasas según Sexo (Reutilizando Wrapper) ---")
      # Tasas por Sexo (wrapper graficar_tasas_segun_sexo)
      df_sexo_gm = resultados_tasas_gm['tasas_CH04_DESC']
      df_sexo_gba = resultados_tasas_gba['tasas_CH04_DESC']
      graficar_tasas_aglomerado(df_sexo_gba.copy(), "gba", 'tasas_CH04_DESC', ['CH04_DESC'])
      graficar_tasas_aglomerado(df_sexo_gm.copy(), "gran_mendoza", 'tasas_CH04_DESC', ['CH04_DESC'])

      print("\n--- Generando Gráficos Multivariados (NIVEL_ED, PP04B_COD y combinaciones) ---")
      # Graficar las demás desagregaciones (comparativas)
      for key in keys_to_plot_univariado_multivariado:
            df_gm = resultados_tasas_gm[key]
            df_gba = resultados_tasas_gba[key]
            
            # Las columnas de agrupación son las que vienen después de 'tasas_'
            key_content = key.replace('tasas_', '')
            
            # CORRECCIÓN #3 (SOLUCIÓN FINAL): Reconstruir las columnas descriptivas
            # Buscamos qué columnas descriptivas están en la clave
            original_cols = ['CH04', 'NIVEL_ED', 'PP04B_COD'] # Columnas base de utils.py
            group_cols = []
            
            for col in original_cols:
                  desc_col = f'{col}_DESC'
                  if desc_col in key_content:
                        group_cols.append(desc_col)
            
            if not group_cols and key_content:
               # Fallback en caso de que la clave no siga el patrón esperado
               print(f"⚠️ Aviso: Fallback usando split para clave: {key}")
               group_cols = key_content.split('_')


            for tasa in TASAS:
                  _plot_rate_comparison(df_gm.copy(), df_gba.copy(), tasa, group_cols=group_cols)
      
      print("--- Todos los gráficos de tasas (Totales, Univariados y Multivariados) han sido generados. ---")