# Gestione Bancali - PRD

## Overview
App mobile per autotrasportatori per la gestione dei bancali con tracciamento carico/scarico, gestione clienti e reportistica.

## Features
- **Autenticazione**: JWT login/registrazione con email/password
- **Dashboard**: Panoramica con conteggi, saldo bancali per tipo, movimenti recenti, azioni rapide
- **Movimenti**: Registrazione carico/scarico con supporto **multi-bancale** (EPAL + EUR + A PERDERE in un singolo movimento)
- **Clienti**: Rubrica clienti con CRUD completo (nome, P.IVA, indirizzo, contatto, telefono, email)
- **Statistiche**: Report per periodo (settimana/mese/anno) con breakdown per tipo e per cliente
- **Tipi bancali**: EPAL, EUR, A PERDERE

## Tech Stack
- **Frontend**: React Native Expo (SDK 54), expo-router, lucide-react-native
- **Backend**: FastAPI, Motor (MongoDB async driver)
- **Database**: MongoDB
- **Auth**: JWT con bcrypt

## API Endpoints
- `POST /api/auth/register` - Registrazione
- `POST /api/auth/login` - Login
- `GET/POST/PUT/DELETE /api/clients` - CRUD clienti
- `GET/POST/DELETE /api/movements` - CRUD movimenti singoli
- `POST /api/movements/batch` - Creazione batch multi-bancale
- `GET /api/dashboard/stats` - Statistiche dashboard
- `GET /api/reports` - Report con filtri periodo/cliente
