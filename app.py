import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
import numpy as np

# Configuração da página
st.set_page_config(
    page_title="Analisador de Folha de Pagamento",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos customizados
st.markdown("""
    <style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
        border-left: 4px solid #1f77b4;
    }
    .metric-title {
        font-size: 14px;
        color: #666;
        font-weight: bold;
    }
    .metric-value {
        font-size: 28px;
        color: #1f77b4;
        font-weight: bold;
        margin-top: 10px;
    }
    </style>
""", unsafe_allow_html=True)

# Função para carregar dados com cache
@st.cache_data
def load_excel_file(uploaded_file):
    """Carrega arquivo XLSX e retorna DataFrame"""
    try:
        df = pd.read_excel(uploaded_file)
        return df
    except Exception as e:
        st.error(f"Erro ao ler arquivo: {e}")
        return None

def format_currency(value):
    """Formata valor como moeda brasileira"""
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def calculate_kpis(df):
    """Calcula KPIs principais"""
    total_salario_base = df['SALARIO_BASE'].sum()
    total_valor_liq = df['VALOR_LIQ'].sum()
    total_registros = len(df)
    
    # Índice de Encargos e Descontos
    ied = ((total_salario_base - total_valor_liq) / total_salario_base * 100) if total_salario_base > 0 else 0
    
    # Custo Médio por Funcionário
    cmf = total_valor_liq / total_registros if total_registros > 0 else 0
    
    return {
        'total_salario_base': total_salario_base,
        'total_valor_liq': total_valor_liq,
        'total_registros': total_registros,
        'ied': ied,
        'cmf': cmf
    }

def display_kpi_cards(kpis):
    """Exibe cards com KPIs principais"""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">💰 Custo Total (Valor Líquido)</div>
                <div class="metric-value">{format_currency(kpis['total_valor_liq'])}</div>
            </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">📊 Índice de Encargos e Descontos</div>
                <div class="metric-value">{kpis['ied']:.2f}%</div>
            </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">👤 Custo Médio por Funcionário</div>
                <div class="metric-value">{format_currency(kpis['cmf'])}</div>
            </div>
        """, unsafe_allow_html=True)

# Título principal
st.title("📊 Analisador de Folha de Pagamento")
st.markdown("Sistema de análise interativa de dados de pessoal e remuneração")

# Sidebar para upload
st.sidebar.header("📁 Upload de Arquivo")
uploaded_file = st.sidebar.file_uploader(
    "Selecione um arquivo XLSX",
    type=['xlsx', 'xls'],
    help="Envie um arquivo Excel com as colunas: VINCULO, SECRETARIA, FUNCAO, SALARIO_BASE, VALOR_LIQ"
)

# Verificar se arquivo foi carregado
if uploaded_file is not None:
    df = load_excel_file(uploaded_file)
    
    if df is not None:
        # Validar colunas obrigatórias
        colunas_obrigatorias = ['VINCULO', 'SECRETARIA', 'FUNCAO', 'SALARIO_BASE', 'VALOR_LIQ']
        colunas_faltantes = [col for col in colunas_obrigatorias if col not in df.columns]
        
        if colunas_faltantes:
            st.error(f"❌ Colunas faltantes no arquivo: {', '.join(colunas_faltantes)}")
            st.info("O arquivo deve conter as seguintes colunas: VINCULO, SECRETARIA, FUNCAO, SALARIO_BASE, VALOR_LIQ")
        else:
            # Converter colunas numéricas
            df['SALARIO_BASE'] = pd.to_numeric(df['SALARIO_BASE'], errors='coerce')
            df['VALOR_LIQ'] = pd.to_numeric(df['VALOR_LIQ'], errors='coerce')
            
            # Remover linhas com valores nulos nas colunas numéricas
            df = df.dropna(subset=['SALARIO_BASE', 'VALOR_LIQ'])
            
            # Criar abas
            tab1, tab2, tab3 = st.tabs(["📈 Visualização", "🔍 Consulta", "📊 Dashboard"])
            
            # ==================== TAB 1: VISUALIZAÇÃO ====================
            with tab1:
                st.header("Visualização da Base de Dados")
                
                # Calcular KPIs
                kpis = calculate_kpis(df)
                
                # Exibir KPIs
                st.subheader("Indicadores Principais")
                display_kpi_cards(kpis)
                
                # Informações adicionais
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Total de Registros", f"{kpis['total_registros']:,}")
                with col2:
                    st.metric("Soma Salário Base", format_currency(kpis['total_salario_base']))
                
                # Grid de visualização
                st.subheader("Primeiros Registros da Base")
                st.dataframe(
                    df[colunas_obrigatorias].head(20),
                    use_container_width=True,
                    height=400
                )
                
                # Opção para baixar dados
                csv = df.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label="📥 Baixar Dados em CSV",
                    data=csv,
                    file_name="folha_pagamento.csv",
                    mime="text/csv"
                )
            
            # ==================== TAB 2: CONSULTA ====================
            with tab2:
                st.header("Consulta Filtrada de Dados")
                
                # Filtros
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    vinculos_unicos = ['Todos'] + sorted(df['VINCULO'].unique().astype(str).tolist())
                    vinculo_selecionado = st.selectbox("Selecione Vínculo", vinculos_unicos, key="vinculo_consulta")
                
                with col2:
                    secretarias_unicas = ['Todos'] + sorted(df['SECRETARIA'].unique().astype(str).tolist())
                    secretaria_selecionada = st.selectbox("Selecione Secretaria", secretarias_unicas, key="secretaria_consulta")
                
                with col3:
                    funcoes_unicas = ['Todos'] + sorted(df['FUNCAO'].unique().astype(str).tolist())
                    funcao_selecionada = st.selectbox("Selecione Função", funcoes_unicas, key="funcao_consulta")
                
                # Aplicar filtros
                df_filtrado = df.copy()
                
                if vinculo_selecionado != 'Todos':
                    df_filtrado = df_filtrado[df_filtrado['VINCULO'].astype(str) == vinculo_selecionado]
                
                if secretaria_selecionada != 'Todos':
                    df_filtrado = df_filtrado[df_filtrado['SECRETARIA'].astype(str) == secretaria_selecionada]
                
                if funcao_selecionada != 'Todos':
                    df_filtrado = df_filtrado[df_filtrado['FUNCAO'].astype(str) == funcao_selecionada]
                
                # Calcular KPIs filtrados
                kpis_filtrados = calculate_kpis(df_filtrado)
                
                # Exibir KPIs filtrados
                st.subheader("Indicadores da Consulta")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Registros Encontrados", f"{kpis_filtrados['total_registros']:,}")
                with col2:
                    st.metric("Soma Salário Base", format_currency(kpis_filtrados['total_salario_base']))
                with col3:
                    st.metric("Soma Valor Líquido", format_currency(kpis_filtrados['total_valor_liq']))
                
                # Grid de resultados
                st.subheader("Resultados da Consulta")
                st.dataframe(
                    df_filtrado[colunas_obrigatorias],
                    use_container_width=True,
                    height=400
                )
                
                # Opções de exportação
                col1, col2 = st.columns(2)
                
                with col1:
                    csv_filtrado = df_filtrado.to_csv(index=False, encoding='utf-8-sig')
                    st.download_button(
                        label="📥 Baixar Resultado em CSV",
                        data=csv_filtrado,
                        file_name="consulta_folha_pagamento.csv",
                        mime="text/csv"
                    )
                
                with col2:
                    st.info("💡 Use o botão de impressão do navegador (Ctrl+P ou Cmd+P) para imprimir ou gerar PDF")
            
            # ==================== TAB 3: DASHBOARD ====================
            with tab3:
                st.header("Dashboard Analítico")
                
                # Filtros para dashboard
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    vinculos_unicos_dash = ['Todos'] + sorted(df['VINCULO'].unique().astype(str).tolist())
                    vinculo_dash = st.selectbox("Vínculo", vinculos_unicos_dash, key="vinculo_dash")
                
                with col2:
                    secretarias_unicas_dash = ['Todos'] + sorted(df['SECRETARIA'].unique().astype(str).tolist())
                    secretaria_dash = st.selectbox("Secretaria", secretarias_unicas_dash, key="secretaria_dash")
                
                with col3:
                    funcoes_unicas_dash = ['Todos'] + sorted(df['FUNCAO'].unique().astype(str).tolist())
                    funcao_dash = st.selectbox("Função", funcoes_unicas_dash, key="funcao_dash")
                
                # Aplicar filtros ao dashboard
                df_dash = df.copy()
                
                if vinculo_dash != 'Todos':
                    df_dash = df_dash[df_dash['VINCULO'].astype(str) == vinculo_dash]
                
                if secretaria_dash != 'Todos':
                    df_dash = df_dash[df_dash['SECRETARIA'].astype(str) == secretaria_dash]
                
                if funcao_dash != 'Todos':
                    df_dash = df_dash[df_dash['FUNCAO'].astype(str) == funcao_dash]
                
                # Gráfico 1: Distribuição de Salário Base por Secretaria (Barras)
                st.subheader("Distribuição de Salário Base por Secretaria")
                df_secretaria = df_dash.groupby('SECRETARIA')['SALARIO_BASE'].sum().reset_index().sort_values('SALARIO_BASE', ascending=False)
                
                fig1 = px.bar(
                    df_secretaria,
                    x='SECRETARIA',
                    y='SALARIO_BASE',
                    title='Soma do Salário Base por Secretaria',
                    labels={'SALARIO_BASE': 'Salário Base (R$)', 'SECRETARIA': 'Secretaria'},
                    color='SALARIO_BASE',
                    color_continuous_scale='Blues'
                )
                fig1.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig1, use_container_width=True)
                
                # Gráfico 2: Comparativo Salário Base vs Valor Líquido por Função (Barras Agrupadas)
                st.subheader("Comparativo: Salário Base vs Valor Líquido por Função")
                df_funcao = df_dash.groupby('FUNCAO')[['SALARIO_BASE', 'VALOR_LIQ']].sum().reset_index()
                df_funcao = df_funcao.sort_values('SALARIO_BASE', ascending=False).head(10)
                
                fig2 = px.bar(
                    df_funcao,
                    x='FUNCAO',
                    y=['SALARIO_BASE', 'VALOR_LIQ'],
                    title='Salário Base vs Valor Líquido por Função',
                    labels={'value': 'Valor (R$)', 'FUNCAO': 'Função'},
                    barmode='group',
                    color_discrete_map={'SALARIO_BASE': '#1f77b4', 'VALOR_LIQ': '#ff7f0e'}
                )
                fig2.update_layout(height=400, xaxis_tickangle=-45)
                st.plotly_chart(fig2, use_container_width=True)
                
                # Gráfico 3: Distribuição de Pessoal por Vínculo (Pizza)
                st.subheader("Distribuição de Pessoal por Tipo de Vínculo")
                df_vinculo_count = df_dash['VINCULO'].value_counts().reset_index()
                df_vinculo_count.columns = ['VINCULO', 'Quantidade']
                
                fig3 = px.pie(
                    df_vinculo_count,
                    values='Quantidade',
                    names='VINCULO',
                    title='Proporção de Pessoal por Vínculo',
                    hole=0.3
                )
                fig3.update_layout(height=400)
                st.plotly_chart(fig3, use_container_width=True)
                
                # Gráfico 4: Evolução de Custo por Secretaria (Linha)
                st.subheader("Custo Líquido Acumulado por Secretaria")
                df_secretaria_liq = df_dash.groupby('SECRETARIA')['VALOR_LIQ'].sum().reset_index().sort_values('VALOR_LIQ', ascending=False)
                
                fig4 = px.bar(
                    df_secretaria_liq,
                    x='SECRETARIA',
                    y='VALOR_LIQ',
                    title='Soma do Valor Líquido por Secretaria',
                    labels={'VALOR_LIQ': 'Valor Líquido (R$)', 'SECRETARIA': 'Secretaria'},
                    color='VALOR_LIQ',
                    color_continuous_scale='Greens'
                )
                fig4.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig4, use_container_width=True)
                
                # Tabela resumida
                st.subheader("Resumo por Secretaria")
                df_resumo = df_dash.groupby('SECRETARIA').agg({
                    'SALARIO_BASE': 'sum',
                    'VALOR_LIQ': 'sum',
                    'VINCULO': 'count'
                }).reset_index()
                df_resumo.columns = ['Secretaria', 'Salário Base', 'Valor Líquido', 'Quantidade de Pessoal']
                df_resumo = df_resumo.sort_values('Valor Líquido', ascending=False)
                
                st.dataframe(df_resumo, use_container_width=True)

else:
    # Tela inicial sem arquivo
    st.info("👈 Por favor, carregue um arquivo XLSX na barra lateral para começar a análise.")
    
    st.markdown("""
    ### 📋 Como usar este aplicativo:
    
    1. **Upload do Arquivo**: Clique em "Selecione um arquivo XLSX" na barra lateral
    2. **Visualização**: Veja os dados em um grid e os KPIs principais
    3. **Consulta**: Filtre os dados por Vínculo, Secretaria e Função
    4. **Dashboard**: Analise os dados com gráficos interativos
    
    ### 📊 Colunas Obrigatórias:
    - **VINCULO**: Tipo de vínculo empregatício
    - **SECRETARIA**: Órgão ou secretaria de lotação
    - **FUNCAO**: Cargo ou função exercida
    - **SALARIO_BASE**: Valor do salário base
    - **VALOR_LIQ**: Valor líquido a receber
    
    ### 🎯 KPIs Monitorados:
    - **Custo Total (Valor Líquido)**: Gasto total efetivo com pessoal
    - **Índice de Encargos e Descontos**: Proporção de encargos sobre o salário base
    - **Custo Médio por Funcionário**: Custo médio por pessoa na folha
    """)
