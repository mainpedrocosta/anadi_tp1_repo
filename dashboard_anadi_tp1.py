import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# ==========================================
# 0. INICIALIZAÇÃO DE ESTADOS E CONFIGURAÇÃO
# ==========================================
st.set_page_config(page_title="e-REDES | Smart Grids", layout="wide", initial_sidebar_state="expanded")

# Variáveis de sessão
if 'lang' not in st.session_state:
    st.session_state.lang = 'PT'
if 'active_page' not in st.session_state:
    st.session_state.active_page = 0
if 'filter_distrito' not in st.session_state:
    st.session_state.filter_distrito = "Nacional (Todos)"
if 'filter_concelho' not in st.session_state:
    st.session_state.filter_concelho = "Todos os Concelhos"

def _(pt, en):
    return pt if st.session_state.lang == 'PT' else en

def reset_filters():
    st.session_state.filter_distrito = _("Nacional (Todos)", "National (All)")
    st.session_state.filter_concelho = _("Todos os Concelhos", "All Municipalities")

# ==========================================
# 1. CSS SEGURO (Corrige Menus e Textos Invisíveis)
# ==========================================
def inject_custom_css():
    is_dark = True
    
    bg_main = "#0e1117" if is_dark else "#f8f9fa"
    bg_card = "#1c1f26" if is_dark else "#ffffff"
    text_color = "#ffffff" if is_dark else "#1a1a1a"
    text_muted = "#9ba1ad" if is_dark else "#6c757d"
    border_color = "#2d3139" if is_dark else "#e9ecef"
    accent_color = "#00e676" if is_dark else "#00c853"
    
    css = f"""
        <style>
        /* Manter header visível para permitir recolher/expandir sidebar */
        header[data-testid="stHeader"] {{ background: transparent; }}
        .block-container {{ padding-top: 2rem !important; padding-bottom: 2rem !important; max-width: 95%; }}
        #MainMenu {{visibility: hidden;}} footer {{visibility: hidden;}}
        
        /* Cores de Fundo Globais */
        [data-testid="stAppViewContainer"] {{ background-color: {bg_main}; }}
        [data-testid="stSidebar"] {{ background-color: {bg_card}; border-right: 1px solid {border_color}; }}
        [data-testid="stSidebar"] [data-testid="stImage"] img {{
            background-color: #ffffff;
            border-radius: 10px;
            padding: 8px;
        }}
        
        /* Forçar Cor do Texto Apenas Onde é Seguro (Evita estragar os selects e botões internos) */
        .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 {{
            color: {text_color} !important;
        }}
        
        /* Labels dos Radio Buttons, Selectboxes e Sliders */
        .stRadio label, .stSelectbox label, .stSlider label {{
            color: {text_color} !important;
        }}
        
        /* Ajustar a cor do texto das opções dos Radio Buttons */
        div[role="radiogroup"] div {{
            color: {text_color} !important;
        }}

        /* ==========================================================
           PILLS (BADGES) PARA OS CARDS KPI
           ========================================================== */
        .pill {{
            display: inline-block; padding: 4px 10px; border-radius: 20px; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px;
        }}
        .pill-primary {{ background-color: rgba(33, 150, 243, 0.15); color: #2196f3; border: 1px solid #2196f3; }}
        .pill-success {{ background-color: rgba(0, 230, 118, 0.15); color: {accent_color}; border: 1px solid {accent_color}; }}
        .pill-warning {{ background-color: rgba(255, 152, 0, 0.15); color: #ff9800; border: 1px solid #ff9800; }}
        </style>
    """
    st.markdown(css, unsafe_allow_html=True)
    return bg_card, text_color, text_muted, border_color

bg_card, text_color, text_muted, border_color = inject_custom_css()
plotly_template = "plotly_dark"
map_style = "carto-darkmatter"

# ==========================================
# 2. FUNÇÃO DE CARREGAMENTO E ETL
# ==========================================
@st.cache_data
def load_and_process_data():
    try:
        df_ip = pd.read_excel('IP_data.xlsx')
        df_ptd = pd.read_excel('PTD_data.xlsx')
    except Exception:
        df_ip = pd.read_csv('IP_data.xlsx - Feuil1.csv')
        df_ptd = pd.read_csv('PTD_data.xlsx - Feuil1.csv')
    
    df_ip['Is_Ineficiente'] = df_ip['Tipo de Lâmpada'].apply(lambda x: 1 if x in ['Sódio', 'Mercúrio'] else 0)
    df_ip['Potencia_kW'] = df_ip['Potência Instalada Total (W)'] / 1000
    df_ip['Potencia_Inef_kW'] = df_ip['Potencia_kW'] * df_ip['Is_Ineficiente']
    
    df_ip_grouped = df_ip.groupby('CodDistritoConcelho').agg(
        P_IP_Total=('Potencia_kW', 'sum'), P_IP_Inef=('Potencia_Inef_kW', 'sum')
    ).reset_index()
    
    mapeamento = df_ip[['CodDistritoConcelho', 'Distrito', 'Concelho']].drop_duplicates()
    
    # Alinhado com o notebook: usar o limite superior de intervalos do tipo "60%-79%".
    # Valores como "N/D", "<20" ou formatos fora deste padrão permanecem NaN.
    df_ptd['Util_Decimal'] = (
        df_ptd['Nível de Utilização [%]']
        .astype(str)
        .str.extract(r'-(\d+)%', expand=False)
        .astype(float) / 100
    )
    df_ptd['Potência instalada [kVA]'] = pd.to_numeric(df_ptd['Potência instalada [kVA]'], errors='coerce')
    
    coord_split = df_ptd['Coordenadas Geográficas'].str.split(',', expand=True)
    df_ptd['lat'] = pd.to_numeric(coord_split[0], errors='coerce')
    df_ptd['lon'] = pd.to_numeric(coord_split[1], errors='coerce')
    
    df_ptd_grouped = df_ptd.groupby('CodDistritoConcelho').agg(
        Cap_PTD=('Potência instalada [kVA]', 'sum'), Util_Media=('Util_Decimal', 'mean'), N_PTDs=('CodDistritoConcelho', 'count')
    ).reset_index()
    
    df_final = pd.merge(df_ip_grouped, df_ptd_grouped, on='CodDistritoConcelho', how='inner')
    df_final = pd.merge(df_final, mapeamento, on='CodDistritoConcelho', how='left')
    df_final['Delta_P_LED'] = df_final['P_IP_Inef'] * 0.65
    df_final['P_Folga'] = (df_final['Cap_PTD'] * 0.92) * (1 - df_final['Util_Media'])
    # Variáveis adicionais do notebook para manter consistência metodológica.
    df_final['P_VE'] = df_final['N_PTDs'] * 22 * 0.60
    df_final['D'] = df_final['P_Folga'] + df_final['Delta_P_LED'] - df_final['P_VE']
    df_final['Rate_Ineficiencia'] = np.where(df_final['P_IP_Total'] > 0, df_final['P_IP_Inef'] / df_final['P_IP_Total'], np.nan)

    # Garante coluna Distrito em df_ptd para uso no mapa/hover mesmo quando a origem não a inclui.
    if 'Distrito' not in df_ptd.columns:
        distrito_map = mapeamento[['CodDistritoConcelho', 'Distrito']].drop_duplicates()
        df_ptd = pd.merge(df_ptd, distrito_map, on='CodDistritoConcelho', how='left')
    
    return df_final, df_ptd, df_ip

df_final, df_ptd, df_ip = load_and_process_data()

# ==========================================
# 2.1 SELETOR DE IDIOMA (TOPO DIREITO)
# ==========================================
top_spacer_col, top_lang_col = st.columns([14, 2])
with top_lang_col:
    lang_pt_col, lang_en_col = st.columns(2, gap="small")
    with lang_pt_col:
        if st.button(
            "🇵🇹",
            key="lang_pt_button",
            use_container_width=True,
            type="primary" if st.session_state.lang == 'PT' else "secondary"
        ):
            if st.session_state.lang != 'PT':
                st.session_state.lang = 'PT'
                reset_filters()
                st.rerun()

    with lang_en_col:
        if st.button(
            "🇬🇧",
            key="lang_en_button",
            use_container_width=True,
            type="primary" if st.session_state.lang == 'EN' else "secondary"
        ):
            if st.session_state.lang != 'EN':
                st.session_state.lang = 'EN'
                reset_filters()
                st.rerun()

# ==========================================
# 3. SIDEBAR E NAVEGAÇÃO
# ==========================================
with st.sidebar:
    st.image("e-redes-logo.svg", use_container_width=True)
    st.markdown("<br>", unsafe_allow_html=True)

    menu_opcoes = [
        _("📊 Visão Global e KPIs", "📊 Global Overview and KPIs"),
        _("🗺️ Geo-Análise", "🗺️ Geo-Analysis"),
        _("🔌 Simulador de Carga para Veículos Elétricos (VE)", "🔌 Electric Vehicle (EV) Load Simulator")
    ]

    st.markdown("<hr style='margin: 15px 0; opacity: 0.2;'>", unsafe_allow_html=True)

    # 3.2 - Navegação por Botões na Sidebar
    st.markdown(f"**{_('Navegação', 'Navigation')}**")
    for idx, opcao in enumerate(menu_opcoes):
        is_active = st.session_state.active_page == idx
        button_label = f"{('● ' if is_active else '')}{opcao}"
        if st.button(
            button_label,
            key=f"nav_page_{idx}",
            use_container_width=True,
            type="primary" if is_active else "secondary"
        ):
            if st.session_state.active_page != idx:
                st.session_state.active_page = idx
                st.rerun()

    st.caption(f"{_('Página ativa', 'Active page')}: {menu_opcoes[st.session_state.active_page]}")

    st.markdown("<hr style='margin: 15px 0; opacity: 0.2;'>", unsafe_allow_html=True)

    # 3.3 - Filtros
    st.markdown(f"**{_('Filtros Geográficos', 'Geographic Filters')}**")
    str_todos = _("Nacional (Todos)", "National (All)")
    
    distrito_list = [str_todos] + sorted(df_final['Distrito'].dropna().unique().tolist())
    st.selectbox(_("Distrito", "District"), distrito_list, key='filter_distrito')
    
    if st.session_state.filter_distrito != str_todos:
        df_filtrado = df_final[df_final['Distrito'] == st.session_state.filter_distrito]
        str_todos_conc = _("Todos os Concelhos", "All Municipalities")
        concelho_list = [str_todos_conc] + sorted(df_filtrado['Concelho'].dropna().unique().tolist())
        st.selectbox(_("Concelho", "Municipality"), concelho_list, key='filter_concelho')
        
        if st.session_state.filter_concelho != str_todos_conc:
            df_filtrado = df_filtrado[df_filtrado['Concelho'] == st.session_state.filter_concelho]
    else:
        df_filtrado = df_final.copy()
        
    st.markdown("<br>", unsafe_allow_html=True)
    st.button(_("🔄 Limpar Filtros", "🔄 Reset Filters"), use_container_width=True, on_click=reset_filters)
    
    ptd_mapa = df_ptd[df_ptd['CodDistritoConcelho'].isin(df_filtrado['CodDistritoConcelho'])]
    ip_graficos = df_ip[df_ip['CodDistritoConcelho'].isin(df_filtrado['CodDistritoConcelho'])]

# ==========================================
# 4. FUNÇÃO CRIADORA DE CARTÕES KPI COM PILLS
# ==========================================
def render_kpi_card(title, value, pill_text="", pill_class="pill-primary"):
    pill_html = f'<div style="margin-top: 15px;"><span class="pill {pill_class}">{pill_text}</span></div>' if pill_text else ""
    
    html = f"""
    <div style="background-color: {bg_card}; border: 1px solid {border_color}; padding: 1.5rem; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); height: 100%; display: flex; flex-direction: column; justify-content: space-between;">
        <div>
            <p style="margin: 0; font-size: 0.85rem; color: {text_muted} !important; font-weight: 600; text-transform: uppercase;">{title}</p>
            <h2 style="margin: 5px 0 0 0; font-size: 2.2rem; color: {text_color} !important; font-weight: 700;">{value}</h2>
        </div>
        {pill_html}
    </div>
    """
    return html

def render_sim_metric_card(title, value):
    html = f"""
    <div style="background-color: {bg_card}; border: 1px solid {border_color}; padding: 0.75rem 0.9rem; border-radius: 10px; height: 100%;">
        <p style="margin: 0; font-size: 0.74rem; color: {text_muted} !important; font-weight: 700; text-transform: uppercase; letter-spacing: 0.3px;">{title}</p>
        <p style="margin: 0.2rem 0 0 0; font-size: 1.35rem; line-height: 1.2; color: {text_color} !important; font-weight: 700; white-space: normal; word-break: break-word;">{value}</p>
    </div>
    """
    return html

def render_sim_control_label(text):
    html = f"""
    <div style="height: 44px; display: flex; align-items: flex-end; margin-bottom: 10px;">
        <p style="margin: 0; font-size: 0.95rem; line-height: 1.15; color: {text_muted} !important; font-weight: 600;">{text}</p>
    </div>
    """
    return html

# Função helper para garantir que as fontes do Plotly ficam bem visíveis
def apply_plotly_fonts(fig):
    fig.update_layout(
        template=plotly_template, 
        plot_bgcolor='rgba(0,0,0,0)', 
        paper_bgcolor='rgba(0,0,0,0)', 
        font=dict(color=text_color),
        margin=dict(l=20, r=40, t=50, b=30)
    )
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    fig.update_traces(cliponaxis=False, selector=dict(type='bar'))
    return fig

# ==========================================
# 5. RENDERIZAÇÃO DA PÁGINA (Baseado no Menu)
# ==========================================
st.title(_("Gestão de Ocupação da Rede e Expansão VE", "Grid Load Management & EV Expansion"))
st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------
# PÁGINA 1: VISÃO GLOBAL
# ---------------------------------------------------------
if st.session_state.active_page == 0:
    st.markdown(f"### {_('Visão Global da Rede e Indicadores-Chave de Desempenho', 'Global Grid Overview and Key Performance Indicators')}")
    
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(render_kpi_card(_("Postos de Transformação de Distribuição (PTD)", "Distribution Transformer Stations (PTD)"), f"{df_filtrado['N_PTDs'].sum():,.0f}".replace(',', ' ')), unsafe_allow_html=True)
    with c2:
        st.markdown(render_kpi_card(_("Capacidade Total", "Total Capacity"), f"{df_filtrado['Cap_PTD'].sum() / 1000:,.1f} MVA", _("100% Instalado", "100% Installed"), "pill-primary"), unsafe_allow_html=True)
    with c3:
        st.markdown(render_kpi_card(_("Potência Libertada pela Transição para Lâmpadas LED", "Power Released by LED Transition"), f"{df_filtrado['Delta_P_LED'].sum():,.1f} kW", _("+ Eficiência", "+ Efficiency"), "pill-success"), unsafe_allow_html=True)
    with c4:
        st.markdown(render_kpi_card(_("Folga de Rede Atual", "Current Grid Slack"), f"{df_filtrado['P_Folga'].sum() / 1000:,.1f} MW", _("Disponível", "Available"), "pill-success"), unsafe_allow_html=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown(f"#### {_('Perfil de Carga Noturna da Iluminação Pública (24h)', 'Night Public Lighting Load Profile (24h)')}")
        st.caption(_("Métrica: consumo horário estimado de iluminação pública (kW).", "Metric: estimated hourly public lighting consumption (kW)."))
        horas = list(range(24))
        perfil_on_off = [1 if (h < 7 or h >= 18) else 0 for h in horas]
        consumo_antes = [df_filtrado['P_IP_Total'].sum() * status for status in perfil_on_off]
        consumo_depois = [(df_filtrado['P_IP_Total'].sum() - df_filtrado['Delta_P_LED'].sum()) * status for status in perfil_on_off]
        
        fig_perfil = go.Figure()
        fig_perfil.add_trace(go.Scatter(x=horas, y=consumo_antes, mode='lines+markers', name=_('Carga Atual', 'Current Load'), line=dict(color='#ff3366', width=3)))
        fig_perfil.add_trace(go.Scatter(x=horas, y=consumo_depois, mode='lines+markers', name=_('Após LED', 'After LED'), line=dict(color='#00e676', width=3)))
        fig_perfil.update_layout(xaxis=dict(title=_("Hora do Dia", "Hour of Day"), dtick=2), yaxis=dict(title=_("Consumo (kW)", "Consumption (kW)")))
        st.plotly_chart(apply_plotly_fonts(fig_perfil), use_container_width=True)

    with col_g2:
        st.markdown(f"#### {_('Participação da Potência Instalada por Tecnologia (%)', 'Installed Power Share by Lamp Technology (%)')}")
        st.caption(_("Métrica: percentagem da potência instalada total (kW) por tipo de lâmpada.", "Metric: percentage of total installed power (kW) by lamp type."))
        tipo_lampada = ip_graficos.groupby('Tipo de Lâmpada')['Potência Instalada Total (W)'].sum().reset_index()
        tipo_lampada['Potencia_kW'] = tipo_lampada['Potência Instalada Total (W)'] / 1000
        total_potencia = tipo_lampada['Potencia_kW'].sum()
        if total_potencia > 0:
            tipo_lampada['Participacao_pct'] = (tipo_lampada['Potencia_kW'] / total_potencia) * 100
        else:
            tipo_lampada['Participacao_pct'] = 0
        tipo_lampada = tipo_lampada.sort_values('Participacao_pct', ascending=False)

        fig_mix = px.bar(
            tipo_lampada,
            x='Tipo de Lâmpada',
            y='Participacao_pct',
            text='Participacao_pct',
            color='Tipo de Lâmpada',
            labels={'Participacao_pct': _('Participação (%)', 'Share (%)'), 'Tipo de Lâmpada': _('Tipo', 'Type')}
        )
        fig_mix.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        max_pct = tipo_lampada['Participacao_pct'].max() if not tipo_lampada.empty else 100
        fig_mix.update_layout(showlegend=False, yaxis=dict(range=[0, max(100, max_pct * 1.15)]))
        st.plotly_chart(apply_plotly_fonts(fig_mix), use_container_width=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"#### {_('Top 10 Concelhos com Maior Potência Ineficiente', 'Top 10 Municipalities with Highest Inefficient Power')}")
    st.caption(_("Métrica: soma de potência ineficiente (kW) por concelho.", "Metric: total inefficient installed power (kW) by municipality."))
    df_top_inef = df_filtrado.sort_values(by='P_IP_Inef', ascending=False).head(10)
    fig_bar_inef = px.bar(
        df_top_inef.sort_values('P_IP_Inef', ascending=True),
        x='P_IP_Inef',
        y='Concelho',
        orientation='h',
        text='P_IP_Inef',
        color='P_IP_Inef',
        color_continuous_scale='Oranges',
        labels={'P_IP_Inef': _('Potência ineficiente (kW)', 'Inefficient power (kW)'), 'Concelho': _('Concelho', 'Municipality')}
    )
    fig_bar_inef.update_traces(texttemplate='%{text:.1f}', textposition='outside')
    max_inef = df_top_inef['P_IP_Inef'].max() if not df_top_inef.empty else 1
    fig_bar_inef.update_layout(showlegend=False, xaxis=dict(range=[0, max_inef * 1.15]))
    st.plotly_chart(apply_plotly_fonts(fig_bar_inef), use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"#### {_('Análises Adicionais da Rede', 'Additional Grid Analyses')}")
    st.markdown(f"##### {_('Mapa em Árvore da Capacidade por Região', 'Capacity Treemap by Region')}")
    st.caption(_(
        "Métrica: capacidade instalada (kVA) distribuída por distrito e concelho no filtro atual.",
        "Metric: installed capacity (kVA) split by district and municipality under current filters."
    ))
    df_tree = df_filtrado[['Distrito', 'Concelho', 'Cap_PTD']].dropna().copy()
    if df_tree.empty:
        st.info(_("Sem dados suficientes para treemap.", "Not enough data for treemap."))
    else:
        fig_tree = px.treemap(
            df_tree,
            path=['Distrito', 'Concelho'],
            values='Cap_PTD',
            color='Cap_PTD',
            color_continuous_scale='Blues',
            labels={'Cap_PTD': _('Capacidade (kVA)', 'Capacity (kVA)')}
        )
        fig_tree.update_traces(textinfo='label+percent parent')
        fig_tree.update_layout(height=560)
        st.plotly_chart(apply_plotly_fonts(fig_tree), use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"#### {_('Estado de Viabilidade por Concelho (Boxplot)', 'Municipality Viability Distribution (Boxplot)')}")
    st.caption(_(
        "Métrica: distribuição do saldo de viabilidade D = Folga da rede + Potência libertada por LED - Carga de veículos elétricos (kW), sem outliers (regra IQR por distrito).",
        "Metric: distribution of viability balance D = Grid slack + Power released by LED - Electric vehicle load (kW), without outliers (district-level IQR rule)."
    ))
    df_d_box = df_filtrado[['Distrito', 'D']].dropna().copy()
    if not df_d_box.empty:
        q1 = df_d_box.groupby('Distrito')['D'].transform(lambda s: s.quantile(0.25))
        q3 = df_d_box.groupby('Distrito')['D'].transform(lambda s: s.quantile(0.75))
        iqr = q3 - q1
        df_d_box_sem_outliers = df_d_box[(df_d_box['D'] >= (q1 - 1.5 * iqr)) & (df_d_box['D'] <= (q3 + 1.5 * iqr))]

        fig_d_box = px.box(
            df_d_box_sem_outliers,
            x='Distrito',
            y='D',
            color='Distrito',
            points=False,
            labels={'Distrito': _('Distrito', 'District'), 'D': _('Saldo de Viabilidade (kW)', 'Viability Balance (kW)')}
        )
        fig_d_box.update_layout(showlegend=False)
        fig_d_box.update_xaxes(tickangle=-35)
        st.plotly_chart(apply_plotly_fonts(fig_d_box), use_container_width=True)
    else:
        st.info(_("Sem dados suficientes para boxplot de viabilidade.", "Not enough data for viability boxplot."))

# ---------------------------------------------------------
# PÁGINA 2: GEO-ANÁLISE E CORRELAÇÃO
# ---------------------------------------------------------
elif st.session_state.active_page == 1:
    st.markdown(f"### {_('Análise de Localização e Capacidade', 'Location and Capacity Analysis')}")
    st.markdown(f"#### {_('Mapa Interativo dos Postos de Transformação de Distribuição (PTD)', 'Interactive Map of Distribution Transformer Stations (PTD)')}")
    st.caption(_(
        "Métrica: cada ponto representa um PTD; cor = utilização (%), tamanho = capacidade instalada (kVA).",
        "Metric: each point is one PTD; color = utilization (%), size = installed capacity (kVA)."
    ))
    st.caption(_(
        "Use scroll para zoom e arraste com o rato para mover o mapa.",
        "Use scroll to zoom and drag with the mouse to move the map."
    ))

    ptd_mapa_clean = ptd_mapa.dropna(subset=['lat', 'lon']).copy()
    ptd_mapa_clean['Potência instalada [kVA]'] = pd.to_numeric(ptd_mapa_clean['Potência instalada [kVA]'], errors='coerce').fillna(0)

    if ptd_mapa_clean.empty:
        st.info(_(
            "Sem coordenadas válidas para os filtros selecionados.",
            "No valid coordinates for the selected filters."
        ))
    else:
        hover_data_cfg = {
            'Potência instalada [kVA]': ':.1f',
            'Util_Decimal': ':.2f',
            'lat': False,
            'lon': False
        }
        if 'Distrito' in ptd_mapa_clean.columns:
            hover_data_cfg['Distrito'] = True

        fig_map = px.scatter_mapbox(
            ptd_mapa_clean,
            lat='lat',
            lon='lon',
            color='Util_Decimal',
            size='Potência instalada [kVA]',
            size_max=22,
            color_continuous_scale='Turbo',
            range_color=[0, 1],
            hover_name='Concelho',
            hover_data=hover_data_cfg,
            zoom=7 if st.session_state.filter_distrito != str_todos else 5.5,
            mapbox_style=map_style,
            height=720
        )
        fig_map.update_layout(
            margin={"r": 0, "t": 0, "l": 0, "b": 0},
            dragmode='pan',
            font=dict(color=text_color)
        )
        st.plotly_chart(
            fig_map,
            use_container_width=True,
            config={"scrollZoom": True, "displaylogo": False, "responsive": True}
        )

# ---------------------------------------------------------
# PÁGINA 3: SIMULADOR VE
# ---------------------------------------------------------
elif st.session_state.active_page == 2:
    st.markdown(f"### {_('Estudo de Impacto: Carregadores para Veículos Elétricos (VE) de 22 kW', 'Impact Study: 22 kW Electric Vehicle (EV) Chargers')}")
    st.write(_("Ajuste os parâmetros abaixo para simular o impacto da instalação de infraestrutura de carregamento na folga disponível da rede.", 
               "Adjust the parameters below to simulate the impact of charging infrastructure installation on available grid slack."))
    st.markdown(_(
        """
        **Como interpretar este simulador:**
        - Cada carregador tem potência nominal de **22 kW**.
        - O **fator de simultaneidade** indica a percentagem de carregadores em uso ao mesmo tempo.
        - A **capacidade disponível** usada na comparação é: **Folga da rede + potência libertada com LED**.
        - O estado final (viável/atenção/crítico) compara diretamente a carga VE simulada com essa capacidade.
        """,
        """
        **How to interpret this simulator:**
        - Each charger has nominal power of **22 kW**.
        - The **simultaneity factor** indicates the share of chargers used at the same time.
        - **Available capacity** is computed as: **grid slack + power released with LED transition**.
        - Final status (viable/warning/critical) directly compares simulated EV load to that capacity.
        """
    ))
    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
    
    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.1, 1.1, 1, 1])

    with ctrl1:
        st.markdown(
            render_sim_control_label(
                _("Carregadores (22 kW) por Posto de Transformação de Distribuição (PTD)", "22 kW chargers per distribution transformer station (PTD)")
            ),
            unsafe_allow_html=True
        )
        num_carregadores = st.slider(_("Carregadores (22 kW) por Posto de Transformação de Distribuição (PTD)", "22 kW Chargers per Distribution Transformer Station (PTD)"), 1, 10, 2, label_visibility="collapsed")
    with ctrl2:
        st.markdown(render_sim_control_label(_("Fator de simultaneidade (%)", "Simultaneity factor (%)")), unsafe_allow_html=True)
        fator_simultaneidade = st.slider(_("Simultaneidade (%)", "Simultaneity (%)"), 10, 100, 60, step=5, label_visibility="collapsed") / 100

    carga_ve_total = df_filtrado['N_PTDs'].sum() * 22 * num_carregadores * fator_simultaneidade
    capacidade_disponivel = df_filtrado['P_Folga'].sum() + df_filtrado['Delta_P_LED'].sum()
    taxa_ocupacao = (carga_ve_total / capacidade_disponivel) * 100 if capacidade_disponivel > 0 else 100

    with ctrl3:
        st.markdown(
            render_sim_metric_card(
                _("Carga VE Simulada", "Simulated EV Load"),
                f"{carga_ve_total/1000:,.1f} MW".replace(',', ' ')
            ),
            unsafe_allow_html=True
        )
    with ctrl4:
        st.markdown(
            render_sim_metric_card(
                _("Capacidade Disponível", "Available Capacity"),
                f"{capacidade_disponivel/1000:,.1f} MW".replace(',', ' ')
            ),
            unsafe_allow_html=True
        )

    if carga_ve_total <= capacidade_disponivel:
        st.success(_("Ação Viável. A rede tem capacidade para acomodar a carga simulada.", "Viable action. The grid has capacity to accommodate the simulated load."))
    elif carga_ve_total <= (capacidade_disponivel * 1.1):
        st.warning(_("Atenção. A carga simulada aproxima-se dos limites de segurança.", "Warning. Simulated load approaches safety limits."))
    else:
        st.error(_("Crítico. A carga excede a capacidade física disponível nos transformadores.", "Critical. Load exceeds available physical capacity."))

    comparacao_df = pd.DataFrame({
        _('Métrica', 'Metric'): [
            _('Capacidade Disponível', 'Available Capacity'),
            _('Carga VE Simulada', 'Simulated EV Load')
        ],
        'MW': [capacidade_disponivel / 1000, carga_ve_total / 1000]
    })

    cenarios = pd.DataFrame({'carregadores': list(range(1, 11))})
    cenarios['taxa_ocupacao'] = cenarios['carregadores'].apply(
        lambda n: ((df_filtrado['N_PTDs'].sum() * 22 * n * fator_simultaneidade) / capacidade_disponivel) * 100 if capacidade_disponivel > 0 else 100
    )
    cenarios['Status'] = np.where(
        cenarios['taxa_ocupacao'] <= 80,
        _('Confortável', 'Comfortable'),
        np.where(cenarios['taxa_ocupacao'] <= 100, _('Atenção', 'Warning'), _('Crítico', 'Critical'))
    )

    g1, g2 = st.columns(2)

    with g1:
        st.markdown(f"#### {_('Capacidade Disponível vs Carga de Veículos Elétricos (MW)', 'Available Capacity vs Electric Vehicle Load (MW)')}")
        st.caption(_("Métrica: comparação direta entre carga simulada de veículos elétricos e capacidade disponível (MW).", "Metric: direct comparison between simulated electric vehicle load and available capacity (MW)."))
        fig_comp = px.bar(
            comparacao_df,
            x=_("Métrica", "Metric"),
            y='MW',
            text='MW',
            color=_("Métrica", "Metric"),
            labels={'MW': _('Potência (MW)', 'Power (MW)')}
        )
        fig_comp.update_traces(texttemplate='%{text:.2f}', textposition='outside')
        max_comp = comparacao_df['MW'].max() if not comparacao_df.empty else 1
        fig_comp.update_layout(showlegend=False, yaxis=dict(range=[0, max_comp * 1.15]), height=480)
        st.plotly_chart(apply_plotly_fonts(fig_comp), use_container_width=True)

    with g2:
        st.markdown(f"#### {_('Ocupação da Capacidade por Número de Carregadores (%)', 'Capacity Occupation by Number of Chargers (%)')}")
        st.caption(_("Métrica: percentagem de ocupação da capacidade disponível para cada cenário de carregadores por posto de transformação de distribuição.", "Metric: occupation percentage of available capacity for each chargers-per-distribution-transformer-station scenario."))
        fig_sens = px.bar(
            cenarios,
            x='carregadores',
            y='taxa_ocupacao',
            text='taxa_ocupacao',
            color='Status',
            color_discrete_map={
                _('Confortável', 'Comfortable'): '#00e676',
                _('Atenção', 'Warning'): '#ff9800',
                _('Crítico', 'Critical'): '#f44336'
            },
            labels={'carregadores': _('Carregadores por PTD', 'Chargers per PTD'), 'taxa_ocupacao': _('Ocupação (%)', 'Occupation (%)')}
        )
        fig_sens.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig_sens.add_hline(y=100, line_dash='dash', line_color='#ff3366', annotation_text=_('Limite 100%', '100% limit'))
        max_occ = cenarios['taxa_ocupacao'].max() if not cenarios.empty else 100
        fig_sens.update_layout(yaxis=dict(range=[0, max(110, max_occ * 1.15)]), legend_title_text='', height=480)
        st.plotly_chart(apply_plotly_fonts(fig_sens), use_container_width=True)