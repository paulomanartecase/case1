# PhoneCompare - PRD

## Problem Statement
Criar uma app para comparar medidas de telemóveis. Dado um telemóvel específico (ex: Xiaomi Note 9s), encontrar outros telemóveis com dimensões similares, posição das câmeras, localização dos botões, e retornar uma lista com pontuação de 1-10 de similaridade.

## User Personas
- Utilizadores que procuram capas/acessórios compatíveis
- Pessoas que querem trocar de telemóvel mantendo ergonomia similar
- Lojas de acessórios que precisam de alternativas

## Core Requirements
1. ✅ Pesquisa de telemóveis por nome/modelo/marca
2. ✅ Comparação automática com outros modelos
3. ✅ Pontuação de similaridade 1-10
4. ✅ Filtros por marca
5. ✅ Vista detalhada de comparação
6. ✅ Autocomplete na pesquisa
7. ✅ Imagens dos telemóveis

## Architecture
- **Frontend**: React 19 + Tailwind + Shadcn UI
- **Backend**: FastAPI + Motor (async MongoDB)
- **Database**: MongoDB (47 telemóveis)
- **Design**: Dark mode com Chivo + Manrope fonts

## What's Been Implemented (Jan 2025)

### Phase 1 - MVP
- ✅ Homepage com pesquisa e grid de telemóveis
- ✅ Filtros por marca (10 marcas)
- ✅ Página de resultados com telemóveis similares
- ✅ Algoritmo de similaridade (dimensões 50%, câmeras 30%, botões 20%)
- ✅ Modal de comparação detalhada
- ✅ Sistema de cores para scores

### Phase 2 - Melhorias (Jan 2025)
- ✅ Base de dados expandida: 47 telemóveis (antes 18)
- ✅ Novas marcas: Oppo, Vivo, Sony, Asus (total 14 marcas)
- ✅ Autocomplete na pesquisa com sugestões em tempo real
- ✅ Imagens nos cards dos telemóveis
- ✅ Otimização das queries MongoDB com paginação
- ✅ Navegação por teclado no autocomplete

## API Endpoints
- `GET /api/phones` - Lista telemóveis (filtros: brand, search, skip, limit)
- `GET /api/phones/{id}` - Detalhes de um telemóvel
- `GET /api/brands` - Lista de marcas (14 disponíveis)
- `GET /api/compare/{id}` - Comparação de similaridade
- `GET /api/autocomplete?q=query` - Sugestões de pesquisa

## Database Stats
- Total phones: 47
- Brands: Apple, Asus, Google, Huawei, Motorola, Nothing, OnePlus, Oppo, POCO, Realme, Samsung, Sony, Vivo, Xiaomi

## Backlog (P2/P3)
- P2: Integração com API externa (GSMArena) para dados atualizados
- P2: Sistema de favoritos/histórico
- P3: Autenticação de utilizadores
- P3: Exportar comparação em PDF

## Next Tasks
1. Adicionar mais modelos recentes (iPhone 16, Pixel 9, etc.)
2. Melhorar imagens específicas por modelo
3. Adicionar filtro por ano de lançamento
