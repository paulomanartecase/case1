# PhoneCompare - PRD

## Problem Statement
Criar uma app para comparar medidas de telemóveis. Dado um telemóvel específico, encontrar outros com dimensões similares, posição das câmeras, localização dos botões, e retornar uma lista com pontuação de 1-10 de similaridade.

## Architecture
- **Frontend**: React 19 + Tailwind + Shadcn UI
- **Backend**: FastAPI + Motor (async MongoDB)
- **Database**: MongoDB (62 telemóveis, 15 marcas)
- **External**: GSMArena Web Scraper (com cache e retry)

## What's Been Implemented (Jan 2025)

### Phase 1-2 - MVP + Melhorias ✅
- Homepage com pesquisa e autocomplete
- Filtros por marca
- Algoritmo de similaridade
- Modal de comparação detalhada

### Phase 3 - Integração GSMArena ✅
- Web scraper com cache e retry
- Importação individual e em massa
- Página de administração (/admin)

### Phase 4 - Parsing Melhorado ✅
- **Posições de câmeras por marca/modelo:**
  - Apple: Square (15%, 8%) - canto superior esquerdo
  - Google Pixel: Horizontal (50%, 6%) - barra central no topo
  - Samsung: Vertical (15%, 6%) - lado esquerdo
  - Huawei/Motorola: Circular (50%, 12%) - centro
  - Nothing: Vertical (50%, 12%) - centro com LED
  - Xiaomi Note 9S/POCO X3: Square (50%, 12%) - centro
  
- **Posições de botões por marca:**
  - Apple: Power=50%, Volume=40%
  - Google: Power=45%, Volume=55% (ambos no lado direito)
  - Samsung: Power=45%, Volume=40%
  - Xiaomi/POCO: Power=42%, Volume=35%
  
- **Visualização SVG das silhuetas:**
  - Componente PhoneSilhouette com câmeras e botões
  - Comparação visual lado a lado no modal
  - Legenda de cores (Power=azul, Volume=roxo)

## API Endpoints
- `GET /api/phones` - Lista telemóveis
- `GET /api/compare/{id}` - Comparação
- `GET /api/autocomplete?q=query` - Sugestões
- `GET /api/gsmarena/search?q=query` - Pesquisa GSMArena
- `POST /api/gsmarena/import?url=` - Importar telemóvel
- `POST /api/phones/update-positions` - Atualizar posições

## Database Stats
- Total phones: 62
- Brands: 15 (Apple, Asus, Google, Huawei, Motorola, Nothing, OnePlus, Oppo, POCO, Realme, Samsung, Sony, Vivo, Xiaomi, ZTE)

## Next Tasks
1. Melhorar detecção automática de layout por imagem
2. Adicionar mais marcas/modelos
3. Cache Redis para GSMArena requests
