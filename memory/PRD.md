# Isoc Pallet - PRD

## Overview
App mobile per autotrasportatori per la gestione dei bancali con tracciamento carico/scarico, gestione clienti, reportistica con export PDF, numero di viaggio come riferimento principale.

## Features
- **Autenticazione**: JWT login/registrazione con email/password
- **Dashboard**: Panoramica con conteggi, saldo bancali per tipo, movimenti recenti, azioni rapide
- **Movimenti**: Registrazione carico/scarico con:
  - **Numero di Viaggio** come riferimento principale
  - Supporto **multi-bancale** (EPAL + EUR + A PERDERE in un singolo movimento)
  - **Data personalizzabile** (Oggi/Ieri/data custom DD/MM/YYYY)
  - **Ricerca** per numero di viaggio o nome cliente
- **Scarico intelligente**: Banner con saldo disponibile per tipo bancale
- **Clienti**: Rubrica clienti con CRUD completo
- **Statistiche**: Report per periodo con breakdown per tipo e per cliente
- **Export PDF**: Report PDF e Scarico completo movimenti mensili con **raggruppamento per N. Viaggio** (carico e scarico sulla stessa riga, saldo per tipo bancale)
- **Tipi bancali**: EPAL, EUR, A PERDERE

## Tech Stack
- Frontend: React Native Expo (SDK 54), expo-router, lucide-react-native
- Backend: FastAPI, Motor (MongoDB), ReportLab (PDF)
- Database: MongoDB
- Auth: JWT con bcrypt

## API Endpoints
- `POST /api/auth/register` / `POST /api/auth/login`
- `GET/POST/PUT/DELETE /api/clients`
- `GET/POST/DELETE /api/movements` (con search e filtri)
- `POST /api/movements/batch` (multi-bancale con trip_number + date)
- `GET /api/movements/balance` (saldo per tipo)
- `GET /api/movements/export-pdf` (PDF mensile completo)
- `GET /api/dashboard/stats`
- `GET /api/reports` / `GET /api/reports/pdf`
