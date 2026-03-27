# PostgreSQL Autonomous Control Plane MCP (PG-ACP)

An intelligent PostgreSQL operations engine that monitors, diagnoses, and safely executes database actions using Model Context Protocol (MCP).

## Features

- 🔍 Real-time database monitoring
- 🧠 Intelligent diagnostics with rule-based + LLM analysis
- 🛡️ Safe action execution with rollback support
- 💾 Incident memory for learning from past issues
- ⚡ Production-grade resilience (circuit breaker, caching, connection pooling)
- 🔧 MCP server interface for AI assistant integration

## Quick Start

### 1. Setup Environment

\`\`\`bash
# Clone/create project
cd pg-acp

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your PostgreSQL credentials
\`\`\`

### 2. Run MCP Server

\`\`\`bash
python app/main.py
\`\`\`

### 3. Test Connection

\`\`\`bash
python scripts/test_connection.py
\`\`\`

## Architecture

See [docs/architecture.md](docs/architecture.md) for detailed architecture overview.

## API Documentation

See [docs/api.md](docs/api.md) for MCP tool descriptions and usage examples.

## Development

\`\`\`bash
# Run tests
pytest tests/

# Format code
black app/
isort app/

# Type checking
mypy app/
\`\`\`

## License

MIT
