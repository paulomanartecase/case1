# PhoneCompare - PRD

## Problem Statement
Criar uma app para comparar medidas de telemóveis. Dado um telemóvel específico (ex: Xiaomi Note 9s), encontrar outros telemóveis com dimensões similares, posição das câmeras, localização dos botões, e retornar uma lista com pontuação de 1-10 de similaridade.

## User Personas
- Utilizadores que procuram capas/acessórios compatíveis
- Pessoas que querem trocar de telemóvel mantendo ergonomia similar
- Lojas de acessórios que precisam de alternativas

## Architecture
- **Frontend**: React 19 + Tailwind + Shadcn UI
- **Backend**: FastAPI + Motor (async MongoDB)
- **Database**: MongoDB (50+ telemóveis)
- **External**: GSMArena Web Scraper
- **Design**: Dark mode com Chivo + Manrope fonts

## What's Been Implemented (Jan 2025)

### Phase 1 - MVP ✅
- Homepage com pesquisa e grid de telemóveis
- Filtros por marca
- Página de resultados com telemóveis similares
- Algoritmo de similaridade (dimensões 50%, câmeras 30%, botões 20%)
- Modal de comparação detalhada
- Sistema de cores para scores

### Phase 2 - Melhorias ✅
- Base de dados expandida: 50 telemóveis
- 15 marcas disponíveis
- Autocomplete na pesquisa
- Imagens nos cards dos telemóveis
- Otimização das queries MongoDB

### Phase 3 - Integração GSMArena ✅
- Web scraper para GSMArena
- Pesquisa de telemóveis no GSMArena
- Importação individual de telemóveis
- Importação em massa por marca
- Página de administração (/admin)
- Parsing automático de especificações

## API Endpoints
- `GET /api/phones` - Lista telemóveis
- `GET /api/phones/{id}` - Detalhes
- `GET /api/brands` - Lista de marcas
- `GET /api/compare/{id}` - Comparação
- `GET /api/autocomplete?q=query` - Sugestões
- `GET /api/gsmarena/search?q=query` - Pesquisa GSMArena
- `POST /api/gsmarena/import?url=` - Importar telemóvel
- `POST /api/gsmarena/import-brand?brand=` - Importar marca
- `GET /api/gsmarena/brands` - Marcas disponíveis

## Database Stats
- Total phones: 50
- Brands: Apple, Asus, Google, Huawei, Motorola, Nothing, OnePlus, Oppo, POCO, Realme, Samsung, Sony, Vivo, Xiaomi, ZTE

## Backlog
- P2: Filtro por ano de lançamento
- P2: Exportar comparação em PDF
- P3: Autenticação de utilizadores
- P3: API rate limiting para GSMArena

## Next Tasks
1. Importar mais modelos via GSMArena
2. Melhorar parsing de especificações
3. Adicionar cache para requests GSMArena
