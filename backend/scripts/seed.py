"""Seed the database with targeted source groups and sources for daily AI monitoring."""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

from app.database import async_session
from app.models.agent import Agent
from app.models.source import Source
from app.models.source_group import SourceGroup


def x_account(name: str, username: str, *, keywords: str | None = None, max_total: int = 40):
    config: dict[str, str | int] = {
        "username": username,
        "max_total": max_total,
    }
    if keywords:
        config["keywords"] = keywords
    return {
        "name": name,
        "source_type": "x_account",
        "config": config,
    }


def x_search(name: str, query: str, *, max_total: int = 60):
    return {
        "name": name,
        "source_type": "x_search",
        "config": {
            "query": query,
            "max_total": max_total,
        },
    }


def arxiv_query(
    name: str,
    query: str,
    *,
    categories: list[str],
    query_mode: str = "manual",
    max_total: int = 40,
):
    return {
        "name": name,
        "source_type": "arxiv_query",
        "config": {
            "query": query,
            "query_mode": query_mode,
            "categories": ",".join(categories),
            "monitor_sort_by": "submittedDate",
            "max_total": max_total,
        },
    }


SEED_DATA = [
    {
        "group": {
            "name": "Agentic AI Radar",
            "description": (
                "High-signal agent builders, tool-use systems, coding agents, "
                "browser/computer-use products, and orchestration frameworks."
            ),
        },
        "sources": [
            x_account(
                "Andrej Karpathy",
                "karpathy",
                keywords="agent OR agents OR coding OR reasoning OR tool OR browser OR computer",
            ),
            x_account(
                "Anthropic",
                "AnthropicAI",
                keywords="agent OR computer use OR tool OR Claude OR MCP",
            ),
            x_account(
                "OpenAI Developers",
                "OpenAIDevs",
                keywords="agent OR agents OR tool OR MCP OR Codex OR workflow",
            ),
            x_account(
                "Yohei Nakajima",
                "yoheinakajima",
                keywords="agent OR agents OR workflow OR automation OR copilots",
            ),
            x_search(
                "Agentic AI Search",
                '("AI agent" OR "agentic AI" OR "coding agent" OR "browser agent" OR '
                '"computer use" OR "tool use") -is:retweet -is:reply lang:en',
            ),
            x_search(
                "MCP / Agent Frameworks Search",
                '("Model Context Protocol" OR MCP OR "agent framework" OR "multi-agent") '
                "-is:retweet -is:reply lang:en",
                max_total=50,
            ),
            arxiv_query(
                "Agentic AI Papers",
                '(all:"language agent" OR all:"AI agent" OR all:"tool use" OR '
                'all:"computer use" OR all:"browser agent" OR all:"code agent" OR '
                'all:"multi-agent")',
                categories=["cs.AI", "cs.CL", "cs.LG"],
            ),
        ],
    },
    {
        "group": {
            "name": "Reasoning & RL Radar",
            "description": (
                "Reasoning models, reinforcement learning, test-time compute, "
                "planning, search, and post-training methods."
            ),
        },
        "sources": [
            x_account(
                "Nathan Lambert",
                "NathanLambert",
                keywords="reasoning OR RLHF OR GRPO OR reinforcement OR benchmark OR post-training",
            ),
            x_account(
                "Aidan McLaughlin",
                "aidan_mclau",
                keywords="reasoning OR agent OR search OR benchmark OR post-training",
            ),
            x_account(
                "OpenAI",
                "OpenAI",
                keywords="reasoning OR research OR benchmark OR reinforcement OR deep research",
            ),
            x_account(
                "Google DeepMind",
                "GoogleDeepMind",
                keywords="reasoning OR reinforcement OR planning OR world model OR benchmark",
            ),
            x_search(
                "Reasoning / RL Search",
                '("reasoning model" OR "test-time scaling" OR "inference-time compute" OR '
                'RLHF OR GRPO OR "reinforcement learning") -is:retweet -is:reply lang:en',
            ),
            x_search(
                "Planning / Search Search",
                '("deep research" OR "research agent" OR "tree search" OR "AI planning" OR '
                '"agent planning" OR "LLM planning" OR "planning agent" OR '
                '"reasoning benchmark" OR self-play) -is:retweet -is:reply lang:en',
                max_total=50,
            ),
            arxiv_query(
                "Reasoning & RL Papers",
                '(all:"reinforcement learning" OR all:"reasoning model" OR '
                'all:"test-time scaling" OR all:"inference-time compute" OR '
                'all:"search-based inference" OR all:"RLHF" OR all:"GRPO")',
                categories=["cs.LG", "stat.ML", "cs.AI"],
            ),
        ],
    },
    {
        "group": {
            "name": "Embodied & Multimodal Radar",
            "description": (
                "World models, VLA systems, robotics foundation models, "
                "multimodal reasoning, and embodied agents."
            ),
        },
        "sources": [
            x_account(
                "Jim Fan",
                "DrJimFan",
                keywords="robotics OR world model OR agent OR VLA OR embodied OR multimodal",
            ),
            x_account(
                "Physical Intelligence",
                "physical_int",
                keywords="robot OR robotics OR policy OR world model OR agent",
            ),
            x_account(
                "Figure",
                "Figure_robot",
                keywords="robot OR robotics OR autonomy OR VLA OR agent",
            ),
            x_account(
                "Agility Robotics",
                "agilityrobotics",
                keywords="robot OR robotics OR autonomy OR policy",
            ),
            x_search(
                "Embodied Agents Search",
                '("world model" OR "vision-language-action" OR "robot policy" OR '
                '"robot foundation model" OR "embodied agent") -is:retweet -is:reply lang:en',
            ),
            x_search(
                "Multimodal Reasoning Search",
                '("multimodal reasoning" OR "vision-language model" OR VLA OR sim2real) '
                "-is:retweet -is:reply lang:en",
                max_total=50,
            ),
            arxiv_query(
                "Embodied & Multimodal Papers",
                '(all:"world model" OR all:"vision-language-action" OR '
                'all:"robot policy" OR all:"robot foundation model" OR '
                'all:"embodied agent" OR all:"multimodal reasoning")',
                categories=["cs.RO", "cs.CV", "cs.AI", "cs.LG"],
            ),
        ],
    },
    {
        "group": {
            "name": "AI Infra & Open Models Radar",
            "description": (
                "Inference engines, quantization, distillation, serving stacks, "
                "open-weight model releases, frontier lab product updates, and developer tooling."
            ),
        },
        "sources": [
            x_account(
                "vLLM",
                "vllm_project",
                keywords="serving OR inference OR engine OR kv cache OR speculative OR throughput",
            ),
            x_account(
                "Hugging Face",
                "huggingface",
                keywords="model release OR open-source OR dataset OR inference OR agent",
            ),
            x_account(
                "AI at Meta",
                "AIatMeta",
                keywords="release OR model OR open-source OR reasoning OR tool-use OR API",
            ),
            x_account(
                "xAI",
                "xai",
                keywords="release OR model OR Grok OR API OR open-source OR agent",
            ),
            x_account(
                "swyx",
                "swyx",
                keywords="agent OR developer tools OR inference OR open-source OR framework",
            ),
            x_search(
                "Frontier Lab Updates Search",
                '("OpenAI" OR Anthropic OR "Google DeepMind" OR "AI at Meta" OR xAI) '
                '(release OR launches OR introduces OR API OR model OR "open-source") '
                "-is:retweet -is:reply lang:en",
                max_total=50,
            ),
            x_search(
                "LLM Infra Search",
                '("speculative decoding" OR quantization OR distillation OR '
                '"KV cache" OR "LLM serving" OR "inference engine") '
                "-is:retweet -is:reply lang:en",
            ),
            x_search(
                "Open Models Search",
                '("open model" OR "open weights" OR "model release" OR vLLM OR SGLang OR '
                '"llama.cpp") -is:retweet -is:reply lang:en',
                max_total=50,
            ),
            arxiv_query(
                "AI Infra & Open Models Papers",
                '(all:"speculative decoding" OR all:quantization OR all:distillation OR '
                'all:"KV cache" OR all:"LLM serving" OR all:"inference engine" OR '
                'all:"efficient inference")',
                categories=["cs.LG", "cs.DC", "cs.AI"],
            ),
        ],
    },
    {
        "group": {
            "name": "Applied AI Product Radar",
            "description": (
                "Applied AI workflows for internal tools and portfolio-company products: "
                "enterprise search, document intelligence, customer support, voice agents, "
                "browser automation, and production app patterns."
            ),
        },
        "sources": [
            x_account(
                "Vercel",
                "vercel",
                keywords="AI SDK OR v0 OR agent OR MCP OR workflow OR chat OR deployment",
            ),
            x_account(
                "Lee Robinson",
                "leeerob",
                keywords="AI SDK OR agent OR RAG OR evals OR workflow OR product",
            ),
            x_account(
                "LangChain",
                "LangChainAI",
                keywords="agent OR agents OR evals OR retrieval OR memory OR workflow OR MCP",
            ),
            x_account(
                "LlamaIndex",
                "llama_index",
                keywords="agent OR workflow OR RAG OR document OR extraction OR enterprise",
            ),
            x_account(
                "Perplexity",
                "perplexity_ai",
                keywords="search OR answer engine OR deep research OR voice OR assistant OR agent",
            ),
            x_search(
                "Workflow Automation Search",
                '("workflow automation" OR "back-office automation" OR "browser automation" OR '
                '"computer use" OR "operations copilot" OR "AI workflow") '
                "-is:retweet -is:reply lang:en",
                max_total=50,
            ),
            x_search(
                "Voice & Support Agents Search",
                '("voice agent" OR "phone agent" OR "call center AI" OR "support agent" OR '
                '"customer support copilot" OR "AI receptionist") '
                "-is:retweet -is:reply lang:en",
                max_total=50,
            ),
            x_search(
                "Enterprise Search & Document AI Search",
                '("enterprise search" OR "knowledge agent" OR "document AI" OR '
                '"document extraction" OR "meeting copilot" OR "RAG pipeline") '
                "-is:retweet -is:reply lang:en",
                max_total=50,
            ),
            x_search(
                "Vertical AI Workflow Search",
                '("sales copilot" OR "SDR agent" OR "finance copilot" OR "legal AI" OR '
                '"recruiting agent" OR "customer success AI") '
                "-is:retweet -is:reply lang:en",
                max_total=50,
            ),
        ],
    },
]


async def _get_or_create_group(session, group_data: dict) -> SourceGroup:
    result = await session.execute(
        select(SourceGroup).where(SourceGroup.name == group_data["name"])
    )
    group = result.scalar_one_or_none()

    if group:
        group.description = group_data.get("description")
        group.is_active = True
        print(f"  Updated group: {group.name}")
        return group

    group = SourceGroup(**group_data)
    session.add(group)
    await session.flush()
    print(f"  Created group: {group.name}")
    return group


async def _upsert_source(session, group: SourceGroup, source_data: dict) -> Source:
    result = await session.execute(
        select(Source).where(
            Source.source_group_id == group.id,
            Source.name == source_data["name"],
        )
    )
    source = result.scalar_one_or_none()

    if source:
        source.source_type = source_data["source_type"]
        source.config = source_data["config"]
        source.is_active = True
        print(f"    Updated source: {source.name}")
        return source

    source = Source(source_group_id=group.id, **source_data)
    session.add(source)
    print(f"    Added source: {source_data['name']}")
    return source


async def _upsert_agent(session, group: SourceGroup) -> Agent:
    result = await session.execute(
        select(Agent).where(Agent.source_group_id == group.id)
    )
    agent = result.scalar_one_or_none()

    desired_name = f"{group.name} Agent"
    if agent:
        agent.name = desired_name
        agent.status = "idle"
        print(f"    Updated agent: {agent.name}")
        return agent

    agent = Agent(
        source_group_id=group.id,
        name=desired_name,
        status="idle",
        config={},
    )
    session.add(agent)
    print(f"    Created agent: {agent.name}")
    return agent


async def seed():
    async with async_session() as session:
        for entry in SEED_DATA:
            group = await _get_or_create_group(session, entry["group"])

            for src_data in entry["sources"]:
                await _upsert_source(session, group, src_data)

            await _upsert_agent(session, group)

        await session.commit()
        print("\nSeed complete.")


if __name__ == "__main__":
    asyncio.run(seed())
