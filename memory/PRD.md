# PhoneCompare - PRD

## Problem Statement
Criar uma app para comparar medidas de telemóveis. Dado um telemóvel específico (ex: Xiaomi Note 9s), encontrar outros telemóveis com dimensões similares, posição das câmeras, localização dos botões, e retornar uma lista com pontuação de 1-10 de similaridade.

## User Personas
- Utilizadores que procuram capas/acessórios compatíveis
- Pessoas que querem trocar de telemóvel mantendo ergonomia similar
- Lojas de acessórios que precisam de alternativas

## Core Requirements
1. Pesquisa de telemóveis por nome/modelo/marca
2. Comparação automática com outros modelos
3. Pontuação de similaridade 1-10
4. Filtros por marca
5. Vista detalhada de comparação

## Architecture
- **Frontend**: React 19 + Tailwind + Shadcn UI
- **Backend**: FastAPI + Motor (async MongoDB)
- **Database**: MongoDB (18 telemóveis pré-carregados)
- **Design**: Dark mode com Chivo + Manrope fonts

## What's Been Implemented (Jan 2025)
- ✅ Homepage com pesquisa e grid de telemóveis
- ✅ Filtros por marca (10 marcas disponíveis)
- ✅ Página de resultados com telemóveis similares
- ✅ Algoritmo de similaridade (dimensões 50%, câmeras 30%, botões 20%)
- ✅ Modal de comparação detalhada
- ✅ Sistema de cores para scores (verde 8-10, amarelo 5-7, vermelho 1-4)
- ✅ Design dark mode premium

## API Endpoints
- `GET /api/phones` - Lista telemóveis (filtros: brand, search)
- `GET /api/phones/{id}` - Detalhes de um telemóvel
- `GET /api/brands` - Lista de marcas
- `GET /api/compare/{id}` - Comparação de similaridade

## Backlog (P1/P2)
- P1: Adicionar mais telemóveis à base de dados
- P1: Integração com API externa (GSMArena)
- P2: Sistema de favoritos/histórico
- P2: Autenticação de utilizadores
- P2: Adicionar imagens reais dos telemóveis

## Next Tasks
1. Adicionar mais modelos de telemóveis
2. Melhorar algoritmo de similaridade
3. Adicionar sugestão automática na pesquisa
