import os
import json
import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import asynccontextmanager
from pathlib import Path

import pymupdf4llm
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
db = sqlite3.connect(Path(__file__).with_name("ffu.db"), check_same_thread=False)
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
data_dir = Path("data")
extract = lambda path: pymupdf4llm.to_markdown(str(path), ignore_images=True, ignore_graphics=True)


@asynccontextmanager
async def lifespan(app):
    db.execute("CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY, filename TEXT, content TEXT)")
    db.commit()
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.post("/process")
def process():
    logger.info("Processing documents...")
    db.execute("DELETE FROM documents"); db.commit()
    paths = sorted(data_dir.rglob("*.pdf"))
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {pool.submit(extract, path): path for path in paths}
        for future in as_completed(futures):
            path = futures[future]
            db.execute("INSERT INTO documents(filename, content) VALUES(?, ?)", (path.name, future.result())); db.commit()
            logger.info(f"Processed {path.name}")
    return {"status": "ok", "count": len(paths)}


@app.post("/chat")
def chat(body: dict):
    docs = db.execute("SELECT id, filename FROM documents ORDER BY id").fetchall()

    system = {
        "role": "system",
        "content": (
            "You are an FFU document analyst for Swedish construction tender documents.\n"
            "Always cite your sources by mentioning the document filename when answering.\n\n"
            "Available documents:\n" +
            "\n".join(f"{doc_id}: {name}" for doc_id, name in docs)
        )
    }

    messages = [
        system,
        *body.get("history", []),
        {"role": "user", "content": body.get("message", "")}
    ]

    tools = [{
        "type": "function",
        "function": {
            "name": "read_document",
            "description": "Read one FFU document by database id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "document_id": {"type": "integer"},
                    "query": {"type": "string"}
                },
                "required": ["document_id"],
            },
        },
    }]

    try:
        used_sources = []

        for _ in range(10):
            resp = client.chat.completions.create(
                model="gpt-5.4",
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )

            msg = resp.choices[0].message

            if not msg.tool_calls:
                return {
                    "response": msg.content or "",
                    "sources": list(set(used_sources))
                }

            messages.append(msg.model_dump(exclude_none=True))

            for call in msg.tool_calls:
                args = json.loads(call.function.arguments)
                doc_id = args["document_id"]

                row = db.execute(
                    "SELECT filename, content FROM documents WHERE id = ?",
                    (doc_id,)
                ).fetchone()

                if row:
                    filename, content = row

                    # Better fetching
                    query = args.get("query", "").lower()
                    if query:
                        chunks = content.split("\n\n")
                        relevant = [c for c in chunks if query in c.lower()]
                        content = "\n\n".join(relevant[:5]) or content[:2000]
                    else:
                        content = content[:2000]  # limit size

                    used_sources.append(filename)
                else:
                    content = "Document not found."

                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": content,
                })

        return {
            "response": "Stopped after 10 tool iterations.",
            "sources": list(set(used_sources))
        }

    except Exception as e:
        return {"response": f"Error: {e}"}