# AI Enterprise Assistant

## Overview

AI Enterprise Assistant is an intelligent document-based question-answering application designed to help employees quickly access information from company documents.

The application uses **Retrieval-Augmented Generation (RAG)** to retrieve relevant information from uploaded documents and generate contextual answers using Large Language Models (LLMs).

It combines semantic search and keyword-based retrieval through a hybrid search approach to improve information retrieval accuracy. The assistant also provides source citations, including document names and page numbers, so users can verify the information behind generated answers.

## Key Features

- **Document Management:** Upload, view, and delete PDF, DOCX, and TXT documents.
- **Document Processing:** Extract text, split documents into chunks, and generate embeddings.
- **Hybrid Search:** Combine semantic search and PostgreSQL full-text keyword search using Reciprocal Rank Fusion (RRF).
- **AI-Powered Responses:** Generate answers using retrieved document context.
- **Query Rewriting:** Convert natural-language questions into optimized search queries.
- **Conversation Management:** Maintain chat history and contextual conversations.
- **Source Citations:** Display source documents, relevant page numbers, and document references.
- **General Conversation:** Handle greetings and general questions separately from enterprise document queries.

## Technology Stack

**Backend**
- Python
- FastAPI
- SQLAlchemy
- PostgreSQL

**AI and RAG**
- Ollama
- Llama 3.2 (1B)
- Sentence Transformers
- all-MiniLM-L6-v2
- Semantic Search
- PostgreSQL Full-Text Search
- Reciprocal Rank Fusion (RRF)

**Frontend**
- React
- Vite
- JavaScript

## How It Works

1. Users upload company documents.
2. The application extracts text and divides it into smaller chunks.
3. Sentence Transformers generates embeddings for each chunk.
4. The embeddings and document information are stored in PostgreSQL.
5. When an employee asks a question, the system rewrites the query and performs semantic and keyword searches.
6. Hybrid retrieval identifies relevant document chunks.
7. The LLM generates an answer using the retrieved context.
8. The assistant displays the answer along with source documents and page references.

## Project Objective

The objective is to build a practical enterprise AI assistant that simplifies access to organizational knowledge, reduces manual document searching, and demonstrates the application of RAG, LLMs, semantic search, and full-stack development in a real-world scenario.

## Future Enhancements

- AWS Bedrock integration
- Improved intent classification
- Advanced document filtering
- AI agent capabilities
- Enhanced security and authentication
- RAG evaluation and performance optimization
- Docker-based deployment