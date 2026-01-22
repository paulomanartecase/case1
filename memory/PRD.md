# PhoneCase Finder - PRD

## Problem Statement
Ferramenta para lojas de capas de telemóveis. Quando um cliente quer uma capa para um modelo específico que não está em stock, a app encontra capas de outros modelos que são fisicamente compatíveis.

## User Personas
- Vendedores de lojas de acessórios de telemóveis
- Lojas online de capas

## Architecture
- **Frontend**: React 19 + Tailwind + Shadcn UI
- **Backend**: FastAPI + Motor (async MongoDB)
- **Database**: MongoDB (62 telemóveis, 15 marcas)
- **External**: GSMArena Web Scraper

## Core Features Implemented

### 1. Algoritmo de Compatibilidade de Capas ✅
- **Tolerâncias físicas:**
  - Altura: ±2mm
  - Largura: ±1.5mm  
  - Espessura: ±1mm
  
- **Verificações de compatibilidade:**
  - Dimensões (35% do score)
  - Recorte das câmeras (45% - crítico!)
  - Recorte dos botões (20%)

- **Níveis de compatibilidade:**
  - `excellent`: Capa vai servir perfeitamente (score ≥8)
  - `good`: Capa vai servir bem (score ≥6)
  - `partial`: Pode servir com ajustes
  - `incompatible`: Não vai servir

### 2. Posições de Câmeras por Marca ✅
- Apple: Square (15%, 8%) - canto superior esquerdo
- Google Pixel: Horizontal (50%, 6%) - barra central
- Samsung: Vertical (15%, 6%) - lado esquerdo
- Huawei/Motorola: Circular (50%, 12%) - centro
- Xiaomi/POCO: Varia por modelo

### 3. UI para Loja ✅
- Homepage: "Encontre capas compatíveis"
- Pesquisa com autocomplete
- Filtro por marca
- Toggle "Só compatíveis"
- Contadores: X compatíveis, Y parciais
- Cards com ✓/✗ para cada critério
- Modal de análise detalhada com silhuetas

## API Endpoints
- `GET /api/compare/{id}` - Encontra capas compatíveis
  - `compatible_only=true` - Só mostra compatíveis
  - Retorna: `compatible_count`, `partial_count`
  - Detalhes: `dimension_details`, `camera_details`, `button_details`
- `POST /api/phones/update-positions` - Atualiza posições
- `POST /api/gsmarena/import` - Importa do GSMArena

## Database Stats
- 62 telemóveis
- 15 marcas
- Posições atualizadas para 59 modelos

## Exemplo de Uso
**Cliente pede capa para iPhone 15:**
- iPhone 16: 10.0 - Compatível (mesmas dimensões!)
- iPhone 14: 9.8 - Compatível (Δ -0.9mm altura)
- iPhone 13: 9.7 - Compatível
- Total: 10 capas compatíveis

## Next Tasks
1. Adicionar mais telemóveis via GSMArena
2. Melhorar detecção de layout de câmeras por imagem
3. Adicionar gestão de inventário de capas
