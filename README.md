# AIVOA Complaint Management System

An AI-powered customer complaint management system that automatically extracts complaint information, performs risk assessment, and stores complaint records in PostgreSQL.

## Project Overview

The system allows users to enter customer complaints manually or upload a PDF complaint document.

AI is used to extract structured complaint information and classify the complaint based on category, severity, and priority.

## Features

- Customer complaint intake
- AI-powered complaint information extraction
- Automatic form population
- AI-based risk assessment
- Complaint categorization
- Severity assessment
- Priority assessment
- PDF complaint analysis
- PostgreSQL complaint storage
- REST APIs using FastAPI
- React frontend
- LangGraph workflow
- Groq LLM integration

## Tech Stack

### Frontend
- React
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- Pydantic
- Uvicorn

### AI
- Groq LLM
- LangGraph

### Database
- PostgreSQL
- SQLAlchemy

### Document Processing
- PyPDF

## System Architecture

```text
User
 |
 v
React Frontend
 |
 v
FastAPI Backend
 |
 v
LangGraph Workflow
 |
 +--------------------+
 |                    |
 v                    v
Information       Risk Assessment
Extraction             |
 |                     |
 +----------+----------+
            |
            v
       Structured JSON
            |
            v
       React Form
            |
            v
       PostgreSQL