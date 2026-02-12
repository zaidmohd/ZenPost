# 📣 ZenPost — AI-Powered Social Content Strategist

**ZenPost** is a reasoning agent built with Microsoft Foundry that acts as an always-on social media content strategist for a B2B SaaS company (ZenithMind). It ingests brand guidelines, product launches, and industry trends, then uses structured reasoning to generate platform-optimized, brand-aligned social posts in seconds — turning a full day's content work into a 5-minute conversation.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                      ZenPost                         │
│                                                      │
│  ┌──────────┐  ┌───────────┐  ┌──────────────────┐  │
│  │ Chain-of- │  │  ReAct    │  │ Self-Reflection  │  │
│  │ Thought   │  │ Reasoning │  │                  │  │
│  └──────────┘  └───────────┘  └──────────────────┘  │
│                                                      │
│  ┌──────────────────────────────────────────────┐    │
│  │         Microsoft Foundry Agent Service       │    │
│  │         Model: gpt-5-mini                     │    │
│  └──────────────────────────────────────────────┘    │
│                                                      │
│  ┌──────────────────┐  ┌────────────────────────┐    │
│  │  File Search Tool │  │  Local File Saving     │    │
│  │  (Vector Store)   │  │  (Draft output)        │    │
│  └──────────────────┘  └────────────────────────┘    │
│         │                                            │
│   ┌─────┴──────────────────┐                         │
│   │  Brand Guidelines .md  │                         │
│   │  Industry Trends .md   │                         │
│   └────────────────────────┘                         │
└─────────────────────────────────────────────────────┘
```

## Features

| Feature | Description |
|---------|-------------|
| **Reasoning Patterns** | Chain-of-Thought, ReAct, and Self-Reflection built into the agent's instructions |
| **Grounded Knowledge** | File Search over synthetic brand guidelines and industry trend data |
| **Multi-Platform** | Generates content tailored for LinkedIn, X/Twitter, Instagram, and Blog |
| **Draft Saving** | Save generated content as timestamped Markdown files |
| **Interactive & Demo modes** | Chat loop (`agent.py`) or single-shot demo (`agent_demo.py`) |

## Prerequisites

- Python 3.10+
- Azure subscription with a deployed model in Microsoft Foundry
- Azure CLI installed and logged in (`az login`)
- Required roles: **Azure AI Owner** on your Foundry resource, **Storage Blob Data Contributor** on the project's storage

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your Foundry project endpoint and model deployment name
```

Your `.env` should contain:
```
PROJECT_ENDPOINT=https://<your-project>.services.ai.azure.com/api/projects/<project-name>
MODEL_DEPLOYMENT_NAME=gpt-5-mini
```

### 3. Login to Azure

```bash
az login
```

### 4. Run the agent

**Interactive mode** (chat loop):
```bash
python agent.py
```

**Demo mode** (generates sample content automatically):
```bash
python agent_demo.py
```

**Single prompt mode**:
```bash
python agent_demo.py "Create a LinkedIn post about our new Workload Heatmap feature"
```

## Project Structure

```
ZenPost/
├── agent.py              # Main interactive agent with conversation loop
├── agent_demo.py         # Single-shot demo / testing script
├── data/
│   ├── brand_guidelines.md   # Synthetic brand voice, audience, visual guidelines
│   └── industry_trends.md    # Market trends, competitive landscape, testimonials
├── output/               # Generated content drafts (auto-created, git-ignored)
├── requirements.txt
├── .env.example          # Template — copy to .env and fill in your endpoint
├── .gitignore
└── README.md
```

## Reasoning Patterns Used

### Chain-of-Thought
The agent breaks down every content request into structured steps:
1. **Understand** — Identify platform, content pillar, persona, goal
2. **Research** — Search brand knowledge base for relevant context
3. **Create** — Draft content following brand voice rules
4. **Self-Reflect** — Review against quality criteria before presenting

### ReAct (Reasoning + Acting)
The agent interleaves thinking with File Search actions:
```
Thought: I need product details about the AI Sprint Planner v2.0
Action: Search brand_guidelines.md for "AI Sprint Planner"
Observation: Found — 92% accuracy, uses historical velocity data
Thought: I should lead with the stat for LinkedIn engagement
```

### Self-Reflection
The agent validates its own output against brand guidelines before presenting:
- Brand voice alignment (Clear, Confident, Warm, Insightful)
- Platform-appropriate length and format
- Compliance with posting guidelines
- CTA effectiveness

## Example Prompts

| Prompt | What It Tests |
|--------|---------------|
| "Create a LinkedIn post announcing AI Sprint Planner v2.0" | Product update + persona targeting |
| "Write a Twitter thread about async-first culture" | Multi-post format + thought leadership |
| "Draft a content calendar for next week" | Strategic planning + multi-platform |
| "Write an Instagram caption for our hackathon" | Visual + casual tone |
| "Compare our approach to competitors for a blog post" | Competitive intelligence + compliance |

## Extending the Agent

### Add More Data Sources
Drop additional `.md` files into the `data/` directory — they'll be automatically uploaded to the vector store on next run.

### Add MCP Tools
The agent architecture supports MCP server integration. You can connect:
- **Filesystem MCP server** for structured file management
- **Microsoft Learn MCP server** for pulling documentation references
- **Custom MCP servers** for social media API integration

### Multi-Agent Extension
Consider splitting into specialized agents:
- **Ideation Agent** — brainstorms content ideas based on trends
- **Creator Agent** — writes the actual posts
- **Reviewer Agent** — checks brand compliance and quality
- **Scheduler Agent** — plans and queues content

## Security

- No API keys or secrets are committed to this repository
- Authentication uses `DefaultAzureCredential` (Azure CLI, Managed Identity, etc.)
- All configuration is via environment variables (`.env` is in `.gitignore`)
- Customer testimonials in data files are synthetic/fictional

## Built With

- [Microsoft Foundry Agent Service](https://learn.microsoft.com/azure/ai-foundry/agents/overview)
- [Azure AI Projects SDK](https://pypi.org/project/azure-ai-projects/)
- [Azure Identity SDK](https://pypi.org/project/azure-identity/)
