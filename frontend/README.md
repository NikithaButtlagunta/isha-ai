# Isha AI - Frontend

This directory contains the React-based user interface for Isha AI, a locally running personal AI assistant.

The frontend communicates with the Python FastAPI backend and provides an interface for interacting with the AI assistant.

## Technology Stack

- React
- JavaScript
- CSS
- Vite

## Requirements

- Node.js
- npm
- Running Isha AI backend
- Ollama running with the Llama 3.2 model

## Installation

From the project root:

    cd frontend
    npm install

## Development

Start the Vite development server:

    npm run dev

Open the local URL displayed by Vite. The default address is:

http://localhost:5173

## Production Build

Create an optimized production build:

    npm run build

The generated production files are placed in the `dist/` directory.

To preview the production build locally:

    npm run preview

## Backend Connection

The frontend communicates with the FastAPI backend running at:

http://localhost:8000

Start the backend separately from the project root:

    uvicorn backend.main:app --reload --port 8000

## Development Checks

Run the frontend linter:

    npm run lint

Run the production build:

    npm run build

## Project

Isha AI is a personal AI assistant developed using locally hosted language models, persistent memory, and document retrieval.

Main project documentation: [Root README](../README.md)