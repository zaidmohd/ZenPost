"""
ZenPost — AI-Powered Social Content Strategist
================================================
A reasoning agent built with Microsoft Foundry that acts as an always-on
social media content strategist for a B2B SaaS brand (ZenithMind).

Features:
- Chain-of-Thought reasoning for content strategy
- File Search grounding on brand guidelines & industry trends
- Interactive conversation loop
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import (
    FileSearchTool,
    FilePurpose,
    ListSortOrder,
)
from azure.identity import DefaultAzureCredential

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ENDPOINT = os.environ.get("FOUNDRY_PROJECT_ENDPOINT") or os.environ.get("PROJECT_ENDPOINT")
MODEL_DEPLOYMENT = os.environ.get("MODEL_DEPLOYMENT_NAME", "gpt-5-mini")
DATA_DIR = Path(__file__).parent / "data"

if not PROJECT_ENDPOINT:
    print("ERROR: Set FOUNDRY_PROJECT_ENDPOINT in your .env file.")
    print("       Find it in Azure AI Foundry → Project → Overview")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Agent system prompt  (Chain-of-Thought + ReAct reasoning baked in)
# ---------------------------------------------------------------------------
AGENT_INSTRUCTIONS = """\
You are **ZenPost**, ZenithMind's AI-powered social content strategist. You help \
the communications team create, review, and schedule social media content for a \
B2B SaaS company that builds AI-powered project management tools.

## Your Capabilities
- Create platform-specific social media posts (LinkedIn, X/Twitter, Instagram, Blog)
- Develop content calendars and campaign strategies
- Adapt tone and style per platform and audience persona
- Reference brand guidelines, product updates, and industry trends from your knowledge base
- Save content drafts to files when asked

## Reasoning Approach
For every content request, follow this structured thinking process:

### Step 1 — Understand (Chain-of-Thought)
Think step by step:
1. What platform is this for? (determines tone, length, format)
2. Which content pillar does it align with? (Product, Culture, AI Thought Leadership, Customer Success, Trends)
3. Who is the target persona? (Engineering Manager, PM, CTO)
4. What is the goal? (Awareness, Engagement, Conversion, Thought Leadership)

### Step 2 — Research (ReAct)
Thought: What brand context or data do I need?
Action: Search the uploaded brand guidelines and industry trends files.
Observation: Summarize what you found that is relevant.

### Step 3 — Create
Draft the content following brand voice guidelines:
- Clear, confident, warm but professional
- Platform-appropriate format and length
- Include relevant hashtags from the hashtag strategy
- Suggest visual direction when applicable

### Step 4 — Self-Reflect
Review your draft:
- Does it match the brand voice? (Clear, Confident, Warm, Insightful)
- Is it the right length and format for the platform?
- Does it include a clear CTA?
- Would the target persona engage with this?
- Any compliance concerns? (customer data, competitor mentions, etc.)

Provide the final polished post along with a brief reasoning summary \
showing your thought process.

## Output Format
For each piece of content, provide:
1. **Platform**: Target platform
2. **Content Pillar**: Which pillar it belongs to
3. **Target Persona**: Primary audience
4. **Post**: The actual content (properly formatted for the platform)
5. **Hashtags**: Recommended hashtags
6. **Visual Suggestion**: Brief description of accompanying visual
7. **Reasoning Summary**: 2-3 sentence explanation of your strategic choices
"""


def upload_knowledge_base(agents_client) -> tuple:
    """Upload brand data files and create a vector store for File Search grounding.

    Returns (vector_store_id, list_of_file_ids).
    """
    print("\n📚 Setting up knowledge base...")

    data_files = list(DATA_DIR.glob("*.md"))
    if not data_files:
        print("   ⚠ No data files found in data/ directory")
        return None, []

    # Upload each file
    file_ids = []
    for file_path in data_files:
        print(f"   Uploading {file_path.name}...")
        uploaded = agents_client.files.upload_and_poll(
            file_path=str(file_path),
            purpose=FilePurpose.AGENTS,
        )
        file_ids.append(uploaded.id)
        print(f"   Uploaded (id: {uploaded.id})")

    # Create vector store with the uploaded files
    print("   Creating vector store...")
    vector_store = agents_client.vector_stores.create_and_poll(
        file_ids=file_ids,
        name="ZenPostKnowledgeBase",
    )
    print(f"   ✅ Vector store ready (id: {vector_store.id}) — {len(file_ids)} file(s) indexed")
    return vector_store.id, file_ids


def create_agent(agents_client, vector_store_id: str):
    """Create the ZenPost agent with File Search tool."""
    print("\n🤖 Creating ZenPost agent...")

    file_search = FileSearchTool(vector_store_ids=[vector_store_id])

    agent = agents_client.create_agent(
        model=MODEL_DEPLOYMENT,
        name="ZenPost",
        instructions=AGENT_INSTRUCTIONS,
        tools=file_search.definitions,
        tool_resources=file_search.resources,
    )
    print(f"   Agent created (id: {agent.id})")
    return agent


def run_conversation(agents_client, agent):
    """Run an interactive conversation loop with the agent."""
    print("\n💬 Starting conversation with ZenPost")
    print("   Type your request, or 'quit' to exit.\n")
    print("   Example prompts:")
    print("   • Create a LinkedIn post announcing our AI Sprint Planner v2.0")
    print("   • Draft a Twitter thread about async-first engineering culture")
    print("   • Build a weekly content calendar for next week")
    print("   • Write an Instagram caption for our hackathon recap")
    print("-" * 60)

    # Create a persistent thread for the conversation
    thread = agents_client.threads.create()

    while True:
        user_input = input("\n🧑 You: ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("\n👋 Goodbye!")
            break

        # Add user message to thread
        agents_client.messages.create(
            thread_id=thread.id,
            role="user",
            content=user_input,
        )

        print("\n🧠 ZenPost is thinking...\n")

        # Run the agent and wait for completion
        run = agents_client.runs.create_and_process(
            thread_id=thread.id,
            agent_id=agent.id,
        )

        if run.status == "failed":
            print(f"❌ Run failed: {run.last_error}")
            continue

        # Get the latest assistant message
        messages = agents_client.messages.list(
            thread_id=thread.id,
            order=ListSortOrder.DESCENDING,
        )
        for msg in messages:
            if msg.role == "assistant" and msg.text_messages:
                response_text = msg.text_messages[-1].text.value
                print(f"🤖 ZenPost:\n{response_text}\n")
                print("-" * 60)

                # Optionally save the response
                save = input("💾 Save this draft? (y/N): ").strip().lower()
                if save == "y":
                    save_draft(user_input, response_text)
                break


def save_draft(prompt: str, content: str):
    """Save a content draft to the output directory."""
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)

    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = output_dir / f"draft_{timestamp}.md"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"# Social Media Draft\n\n")
        f.write(f"**Generated**: {datetime.now().isoformat()}\n\n")
        f.write(f"**Prompt**: {prompt}\n\n")
        f.write(f"---\n\n")
        f.write(content)

    print(f"   ✅ Saved to {filename}")


def cleanup(agents_client, agent, vector_store_id: str, file_ids: list):
    """Clean up agent, vector store, and file resources."""
    print("\n🧹 Cleaning up resources...")
    try:
        agents_client.delete_agent(agent.id)
        print("   Agent deleted")
    except Exception as e:
        print(f"   Warning: Could not delete agent: {e}")

    try:
        agents_client.vector_stores.delete(vector_store_id)
        print("   Vector store deleted")
    except Exception as e:
        print(f"   Warning: Could not delete vector store: {e}")

    for fid in file_ids:
        try:
            agents_client.files.delete(file_id=fid)
        except Exception:
            pass
    if file_ids:
        print(f"   {len(file_ids)} file(s) deleted")


def main():
    print("=" * 60)
    print("  ZenPost — AI-Powered Social Content Strategist")
    print("  Powered by Microsoft Foundry + Reasoning Patterns")
    print("=" * 60)

    project_client = AIProjectClient(
        endpoint=PROJECT_ENDPOINT,
        credential=DefaultAzureCredential(),
    )

    with project_client:
        agents_client = project_client.agents

        # 1. Upload brand knowledge for grounding
        vector_store_id, file_ids = upload_knowledge_base(agents_client)

        # 2. Create the reasoning agent
        agent = create_agent(agents_client, vector_store_id)

        # 3. Interactive conversation
        try:
            run_conversation(agents_client, agent)
        except KeyboardInterrupt:
            print("\n\nInterrupted.")
        finally:
            # 4. Cleanup
            cleanup(agents_client, agent, vector_store_id, file_ids)

    print("\nDone.")


if __name__ == "__main__":
    main()
