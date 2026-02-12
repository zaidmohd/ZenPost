"""
ZenPost — Single-Shot Demo Mode
================================
Use this script to generate content in one shot (useful for demos, CI, or testing).
Pass a prompt as a command-line argument or use the built-in demo prompts.

Usage:
    python agent_demo.py
    python agent_demo.py "Create a LinkedIn post about our SOC 2 certification"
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
    AgentThreadCreationOptions,
    ThreadMessageOptions,
)
from azure.identity import DefaultAzureCredential

# Reuse shared pieces from the main agent
from agent import AGENT_INSTRUCTIONS, save_draft, DATA_DIR

load_dotenv()

PROJECT_ENDPOINT = os.environ.get("FOUNDRY_PROJECT_ENDPOINT") or os.environ.get("PROJECT_ENDPOINT")
MODEL_DEPLOYMENT = os.environ.get("MODEL_DEPLOYMENT_NAME", "gpt-5-mini")

DEMO_PROMPTS = [
    "Create a LinkedIn post announcing the launch of AI Sprint Planner v2.0. "
    "Highlight the 92% accuracy stat and target Engineering Managers.",

    "Write a concise Twitter/X thread (3-4 tweets) about why async standups "
    "are better than daily meetings, weaving in ZenithMind's Async Standup Bot.",

    "Draft a content calendar for next week (Mon-Fri) across LinkedIn and X/Twitter. "
    "Mix product updates, thought leadership, and engagement posts.",
]


def main():
    prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else None

    if not PROJECT_ENDPOINT:
        print("ERROR: Set FOUNDRY_PROJECT_ENDPOINT in your .env file.")
        sys.exit(1)

    project_client = AIProjectClient(
        endpoint=PROJECT_ENDPOINT,
        credential=DefaultAzureCredential(),
    )

    with project_client:
        agents_client = project_client.agents

        # Upload files & create vector store
        print("\n📚 Setting up knowledge base...")
        data_files = list(DATA_DIR.glob("*.md"))
        file_ids = []
        for fp in data_files:
            print(f"   Uploading {fp.name}...")
            uploaded = agents_client.files.upload_and_poll(
                file_path=str(fp), purpose=FilePurpose.AGENTS,
            )
            file_ids.append(uploaded.id)

        vector_store = agents_client.vector_stores.create_and_poll(
            file_ids=file_ids, name="ZenPostDemoKB",
        )
        print(f"   ✅ Vector store ready (id: {vector_store.id})")

        # Create agent
        file_search = FileSearchTool(vector_store_ids=[vector_store.id])
        agent = agents_client.create_agent(
            model=MODEL_DEPLOYMENT,
            name="ZenPostDemo",
            instructions=AGENT_INSTRUCTIONS,
            tools=file_search.definitions,
            tool_resources=file_search.resources,
        )
        print(f"   🤖 Agent created (id: {agent.id})")

        # Run each prompt
        prompts = [prompt] if prompt else DEMO_PROMPTS

        for i, p in enumerate(prompts, 1):
            print(f"\n{'='*60}")
            print(f"  Demo {i}/{len(prompts)}")
            print(f"{'='*60}")
            print(f"\n📝 Prompt: {p}\n")

            run = agents_client.create_thread_and_process_run(
                agent_id=agent.id,
                thread=AgentThreadCreationOptions(
                    messages=[ThreadMessageOptions(role="user", content=p)]
                ),
            )

            if run.status == "failed":
                print(f"❌ Run failed: {run.last_error}")
                continue

            # Get the response
            messages = agents_client.messages.list(
                thread_id=run.thread_id,
                order=ListSortOrder.ASCENDING,
            )
            for msg in messages:
                if msg.role == "assistant" and msg.text_messages:
                    response_text = msg.text_messages[-1].text.value
                    print(f"🤖 Response:\n\n{response_text}\n")
                    save_draft(p, response_text)

        # Cleanup
        print("\n🧹 Cleaning up...")
        agents_client.delete_agent(agent.id)
        agents_client.vector_stores.delete(vector_store.id)
        for fid in file_ids:
            try:
                agents_client.files.delete(file_id=fid)
            except Exception:
                pass

    print("\n✅ Demo complete.")


if __name__ == "__main__":
    main()
