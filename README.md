# Research Portal

Research Portal is a Python-based research intelligence platform for collecting, organizing, and analyzing online content. It combines web scraping, NLP, large language model workflows, semantic search, and reporting APIs to help surface relevant insights from large volumes of data.

## What this project does

- Collects and processes articles, media content, and research-related data from multiple sources
- Stores structured records in MongoDB for retrieval and reporting
- Uses LLM-based prompts and retrieval workflows to extract themes, topics, and summaries
- Provides API routes for reports and analysis workflows
- Supports experimental research pipelines for clustering, topic mapping, and trend monitoring

## Technologies used

### Backend and application framework
- Python 3
- FastAPI
- Uvicorn
- Pydantic
- Starlette

### Data storage and retrieval
- MongoDB
- PyMongo
- Milvus vector database
- LangChain Milvus integration

### AI and NLP
- OpenAI API
- LangChain
- LangGraph
- LangChain OpenAI
- LangChain Hugging Face
- Sentence Transformers
- Transformers
- PyTorch
- PEFT
- scikit-learn
- NumPy
- Pandas

### Web scraping and content collection
- Playwright
- Selenium
- Requests
- BeautifulSoup
- Instaloader
- yt-dlp
- youtube-transcript-api

### Utilities and tooling
- Python-dotenv
- pytest
- Jinja2
- python-docx
- PyMuPDF
- Matplotlib
- Redis
- SQLAlchemy

## Project structure

- `ai_ops/` contains chain definitions and prompt logic for AI workflows
- `db/` contains MongoDB integration code
- `routes/` contains API endpoints and operations handlers
- `scripts/` contains research pipeline and data-processing scripts
- `utils/` contains shared helpers and trend system logic

## Getting started

1. Create a Python environment and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Configure the required environment values in `config.ini` or `config_template.ini`.
3. Run the relevant scripts or API routes based on your workflow.

## Notes

This repository is intended for research and experimentation workflows rather than a production-ready SaaS application. The codebase includes utilities for scraping, embedding, vector search, and report generation.

