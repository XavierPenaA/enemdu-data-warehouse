import matplotlib.pyplot as plt
import matplotlib.patches as patches

# Create figure
fig, ax = plt.subplots(figsize=(19, 11), dpi=300)
ax.set_xlim(0, 20.5)
ax.set_ylim(0, 10.5)
ax.axis('off')

# Title
ax.text(10.25, 10.1, 'Diagrama Entidad-Relación: Esquema de Constelación (Galaxy Schema) - ENEMDU DW', 
        fontsize=16, fontweight='bold', ha='center', va='center', color='#1e293b')

def draw_table(ax, name, fields, x, y, width, height, is_fact=False):
    # Colors
    header_color = '#991b1b' if is_fact else '#1e40af'
    body_color = '#fff5f5' if is_fact else '#f0f5ff'
    border_color = '#7f1d1d' if is_fact else '#1e3a8a'
    
    # Draw header
    header_height = 0.55
    rect_hdr = patches.FancyBboxPatch((x, y + height - header_height), width, header_height, boxstyle="round,pad=0.0,rounding_size=0.05",
                                     linewidth=1.5, edgecolor=border_color, facecolor=header_color)
    ax.add_patch(rect_hdr)
    ax.text(x + width/2, y + height - header_height/2, name, fontsize=10, fontweight='bold',
            ha='center', va='center', color='white')
    
    # Draw body
    rect_body = patches.FancyBboxPatch((x, y), width, height - header_height, boxstyle="round,pad=0.0,rounding_size=0.05",
                                      linewidth=1.5, edgecolor=border_color, facecolor=body_color)
    ax.add_patch(rect_body)
    
    # Draw fields text
    for i, field in enumerate(fields):
        field_y = y + height - header_height - 0.35 - (i * 0.30)
        # Highlight PK and FK
        is_key = '[PK]' in field or '[FK]' in field
        weight = 'bold' if is_key else 'normal'
        color = '#0f172a' if not is_key else '#b91c1c' if '[FK]' in field else '#1e3a8a'
        ax.text(x + 0.15, field_y, field, fontsize=8, fontweight=weight, color=color, va='center')

# Table definitions
dim_laboral = [
    "id_laboral [PK] (INT)",
    "condicion_actividad (VARCHAR)",
    "situacion_empleo (VARCHAR)",
    "situacion_desempleo (VARCHAR)",
    "rama_actividad (VARCHAR)",
    "grupo_ocupacional (VARCHAR)",
    "sector_empleo (VARCHAR)",
    "categoria_ocupacional (VARCHAR)"
]

fact_laboral = [
    "id_geografia [FK] (INT)",
    "id_tiempo [FK] (INT)",
    "id_demografia_trabajador [FK] (INT)",
    "id_laboral [FK] (INT)",
    "cantidad_poblacion (NUMERIC)",
    "ingreso_laboral_promedio (NUM)",
    "horas_promedio_trabajadas (NUM)",
    "tiempo_promedio_busqueda (NUM)"
]

dim_geografia = [
    "id_geografia [PK] (INT)",
    "area (VARCHAR)",
    "ciudad (VARCHAR)",
    "estrato (VARCHAR)",
    "provincia (VARCHAR)"
]

dim_tiempo = [
    "id_tiempo [PK] (INT)",
    "periodo (VARCHAR)",
    "anio (INT)",
    "semestre (VARCHAR)",
    "trimestre (VARCHAR)",
    "mes (VARCHAR)"
]

dim_demografia_trabajador = [
    "id_demografia_trabajador [PK] (INT)",
    "sexo (VARCHAR)",
    "edad (INT)",
    "rango_edad (VARCHAR)",
    "nivel_instruccion (VARCHAR)",
    "estado_civil (VARCHAR)",
    "autoidentificacion_etnica (VARCHAR)"
]

dim_demografia_jefe = [
    "id_demografia_jefe [PK] (INT)",
    "sexo_jefe (VARCHAR)",
    "edad_jefe (INT)",
    "rango_edad_jefe (VARCHAR)",
    "nivel_instruccion_jefe (VARCHAR)",
    "estado_civil_jefe (VARCHAR)",
    "autoidentificacion_etnica_jefe (VARCHAR)"
]

fact_vivienda = [
    "id_geografia [FK] (INT)",
    "id_tiempo [FK] (INT)",
    "id_demografia_jefe [FK] (INT)",
    "id_infraestructura [FK] (INT)",
    "cantidad_hogares (NUMERIC)",
    "nivel_hacinamiento_cuarto (NUM)",
    "nivel_hacinamiento_dormitorio (NUM)"
]

dim_infraestructura = [
    "id_infraestructura [PK] (INT)",
    "tipo_vivienda (VARCHAR)",
    "via_acceso (VARCHAR)",
    "material_techo (VARCHAR)",
    "estado_techo (VARCHAR)",
    "material_piso (VARCHAR)",
    "estado_piso (VARCHAR)",
    "material_paredes (VARCHAR)",
    "estado_paredes (VARCHAR)",
    "num_cuartos (INT)",
    "num_dormitorios (INT)",
    "espacio_cocina (VARCHAR)",
    "material_cocinar (VARCHAR)",
    "servicio_higienico (VARCHAR)",
    "instalaciones_sanitarias (VARCHAR)",
    "fuente_agua (VARCHAR)",
    "medidor_agua (VARCHAR)",
    "junta_agua (VARCHAR)",
    "tipo_recepcion_agua (VARCHAR)",
    "servicio_ducha (VARCHAR)",
    "sistema_basura (VARCHAR)",
    "tenencia_vivienda (VARCHAR)",
    "tipo_alumbrado (VARCHAR)"
]

# Draw all tables
# Column 1
draw_table(ax, "DIM_LABORAL", dim_laboral, 0.3, 5.5, 3.2, 3.4, is_fact=False)
draw_table(ax, "DIM_DEMOGRAFIA_TRABAJADOR", dim_demografia_trabajador, 0.3, 1.2, 3.2, 3.3, is_fact=False)

# Column 2
draw_table(ax, "FACT_ESTADISTICAS_LABORALES", fact_laboral, 4.5, 3.0, 3.4, 3.4, is_fact=True)

# Column 3 (Shared dimensions)
draw_table(ax, "DIM_GEOGRAFIA", dim_geografia, 9.0, 6.0, 3.0, 2.6, is_fact=False)
draw_table(ax, "DIM_TIEMPO", dim_tiempo, 9.0, 2.0, 3.0, 2.9, is_fact=False)

# Column 4
draw_table(ax, "FACT_CONDICIONES_VIVIENDA", fact_vivienda, 13.0, 5.0, 3.4, 3.1, is_fact=True)
draw_table(ax, "DIM_DEMOGRAFIA_JEFE", dim_demografia_jefe, 13.0, 1.0, 3.4, 3.3, is_fact=False)

# Column 5
draw_table(ax, "DIM_INFRAESTRUCTURA", dim_infraestructura, 17.2, 1.0, 3.1, 8.1, is_fact=False)

# Relationship line drawing function with cardinality notation
def draw_relationship(ax, x1, y1, x2, y2, card_from="1", card_to="N", path=None):
    if path is None:
        ax.plot([x1, x2], [y1, y2], color='#475569', lw=1.2, linestyle='-')
        # Annotate cardinality
        ax.text(x1 + 0.15 * (x2 - x1), y1 + 0.15 * (y2 - y1) + 0.1, card_from, fontsize=7, color='#334155', fontweight='bold')
        ax.text(x2 - 0.15 * (x2 - x1), y2 - 0.15 * (y2 - y1) + 0.1, card_to, fontsize=7, color='#334155', fontweight='bold')
    else:
        # Segmented path: path is list of points [(x1,y1), (xi, yi), ..., (x2, y2)]
        xs = [p[0] for p in path]
        ys = [p[1] for p in path]
        ax.plot(xs, ys, color='#475569', lw=1.2, linestyle='-')
        ax.text(path[0][0] + (path[1][0]-path[0][0])*0.3, path[0][1] + (path[1][1]-path[0][1])*0.3 + 0.1, card_from, fontsize=7, color='#334155', fontweight='bold')
        ax.text(path[-1][0] - (path[-1][0]-path[-2][0])*0.3, path[-1][1] - (path[-1][1]-path[-2][1])*0.3 + 0.1, card_to, fontsize=7, color='#334155', fontweight='bold')

# Draw connections
# 1. DIM_LABORAL to FACT_ESTADISTICAS_LABORALES
draw_relationship(ax, 3.5, 5.8, 4.5, 5.8, "1", "N")

# 2. DIM_DEMOGRAFIA_TRABAJADOR to FACT_ESTADISTICAS_LABORALES
draw_relationship(ax, 3.5, 3.8, 4.5, 3.8, "1", "N")

# 3. DIM_GEOGRAFIA to FACT_ESTADISTICAS_LABORALES
draw_relationship(ax, 9.0, 7.0, 7.9, 5.8, card_from="1", card_to="N", path=[(9.0, 7.0), (8.3, 7.0), (8.3, 5.8), (7.9, 5.8)])

# 4. DIM_GEOGRAFIA to FACT_CONDICIONES_VIVIENDA
draw_relationship(ax, 12.0, 7.0, 13.0, 6.8, card_from="1", card_to="N", path=[(12.0, 7.0), (12.5, 7.0), (12.5, 6.8), (13.0, 6.8)])

# 5. DIM_TIEMPO to FACT_ESTADISTICAS_LABORALES
draw_relationship(ax, 9.0, 3.8, 7.9, 4.5, card_from="1", card_to="N", path=[(9.0, 3.8), (8.5, 3.8), (8.5, 4.5), (7.9, 4.5)])

# 6. DIM_TIEMPO to FACT_CONDICIONES_VIVIENDA
draw_relationship(ax, 12.0, 3.8, 13.0, 5.4, card_from="1", card_to="N", path=[(12.0, 3.8), (12.5, 3.8), (12.5, 5.4), (13.0, 5.4)])

# 7. DIM_DEMOGRAFIA_JEFE to FACT_CONDICIONES_VIVIENDA
draw_relationship(ax, 14.7, 4.3, 14.7, 5.0, card_from="1", card_to="N")

# 8. DIM_INFRAESTRUCTURA to FACT_CONDICIONES_VIVIENDA
draw_relationship(ax, 17.2, 6.2, 16.4, 6.2, card_from="1", card_to="N")

plt.tight_layout()
output_path = r"c:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\Trabajo_Creación_de_un_DataWarehouse\diagrama_er_constelacion.png"
plt.savefig(output_path, bbox_inches='tight', dpi=300)
print(f"ER Diagram generated at {output_path}")
