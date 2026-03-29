# Guia Rápido de Acesso e Utilização do Dashboard

## 1) Como aceder

- Aceder através do link: **https://anadi-dashboard.streamlit.app**

## 2) Navegação geral

Na barra lateral esquerda existem 3 menus:

1. **Visão Global e KPIs**
2. **Geo-Análise**
3. **Simulador de Carga para Veículos Elétricos (VE)**

Também pode:

- Trocar idioma no topo (PT/EN).
- Filtrar por **Distrito** e **Concelho**.
- Usar **Limpar Filtros** para voltar à vista nacional.

## 3) O que existe em cada menu

### A) Visão Global e KPIs

Mostra os principais indicadores da rede:

- Número de PTDs.
- Capacidade total instalada.
- Potência libertada com transição para LED.
- Folga atual de rede.

Gráficos incluídos:

- **Perfil de Carga Noturna (24h):** compara carga atual vs carga após LED ao longo do dia.
- **Participação por Tecnologia de Lâmpada (%):** percentagem de potência por tipo de lâmpada.
- **Top 10 Concelhos com Maior Potência Ineficiente:** ranking dos concelhos com mais potência ineficiente (kW).
- **Treemap de Capacidade por Região:** distribuição da capacidade por distrito/concelho.
- **Boxplot de Viabilidade por Concelho:** distribuição do saldo de viabilidade (D) por distrito.

### B) Geo-Análise

- **Mapa interativo dos PTDs** (pontos no mapa):
  - Cor do ponto = nível de utilização (%).
  - Tamanho do ponto = potência instalada (kVA).
- Permite zoom (scroll), arrastar mapa e ver detalhes ao passar o rato.

### C) Simulador de Carga VE

Permite testar cenários de carregamento VE (22 kW):

- Ajuste de **carregadores por PTD**.
- Ajuste do **fator de simultaneidade (%)**.

Resultados mostrados:

- **Carga VE simulada (MW)**.
- **Capacidade disponível (MW)**.
- Estado do cenário: **Viável**, **Atenção** ou **Crítico**.

Gráficos incluídos:

- **Capacidade disponível vs carga VE (MW):** comparação direta.
- **Ocupação da capacidade por nº de carregadores (%):** sensibilidade de 1 a 10 carregadores por PTD, com linha de limite de 100%.

## 4) Como interpretar rapidamente

- Se a carga VE simulada for menor ou igual à capacidade disponível, o cenário é **viável**.
- Se estiver perto do limite, aparece **atenção**.
- Se ultrapassar a capacidade, o cenário é **crítico**.

---